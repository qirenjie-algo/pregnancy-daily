#!/usr/bin/env python3
"""备孕日历 —— 服务入口。

用法：
    python app.py init                 生成 config.json
    python app.py today                在终端打印今天的推送内容
    python app.py serve                启动手机端网页（默认 8787 端口）
    python app.py push --dry-run       模拟推送，不真正发送
    python app.py push                 向已配置的通道推送今天的内容
    python app.py daemon               每天到点自动推送
    python app.py preview              导出静态 HTML / Markdown 预览
    python app.py assets               生成 7 张动态配图
    python app.py export --out site    导出整站（可部署 Pages）
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import socket
import sys
import time
import traceback
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from pregnancy.content import (
    build_card,
    history_days,
    is_public_url,
    load_checklist,
    load_classroom,
    markdown,
    plain_text,
)
from pregnancy.preconception import Preconception, parse_date
from pregnancy.push import build_message, dispatch, preview_payload
from pregnancy.render import (
    APP_NAME,
    render_about,
    render_checklist,
    render_day,
    render_error,
    render_history,
    render_pager,
)
from pregnancy.store import DEFAULT_CONFIG, channel_label, load_config, save_config

ROOT = Path(__file__).resolve().parent
WEB_DIR = ROOT / "web"
ASSET_DIR = WEB_DIR / "assets"
OUT_DIR = ROOT / "out"
ASSET_RE = re.compile(r"^day-[1-7]\.(webp|png)$")


def make_day(config: dict, date: dt.date = None) -> Preconception:
    start = parse_date(config.get("start_date") or dt.date.today().isoformat())
    last = parse_date(config["last_period"]) if config.get("last_period") else None
    today = date or dt.date.today()
    if date is None and config.get("_today"):
        today = parse_date(config["_today"])
    return Preconception(start, today, last, int(config.get("cycle_length") or 28))


def today_url(config: dict) -> str:
    base = (config.get("base_url") or "").strip()
    if not base:
        base = "http://127.0.0.1:%s" % config.get("port", 8787)
    return base.rstrip("/") + "/"


class Handler(BaseHTTPRequestHandler):
    server_version = "PreconceptionDaily/2.0"
    config = None

    def log_message(self, fmt, *args):
        sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), fmt % args))

    def _send(self, body: bytes, status: HTTPStatus = HTTPStatus.OK,
              content_type="text/html; charset=utf-8", cache="no-cache"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _html(self, text: str, status: HTTPStatus = HTTPStatus.OK):
        self._send(text.encode("utf-8"), status)

    def _json(self, data, status: HTTPStatus = HTTPStatus.OK):
        self._send(json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"),
                   status, "application/json; charset=utf-8")

    def do_GET(self):
        try:
            self._route()
        except Exception:
            traceback.print_exc()
            self._html(render_error("服务器开了个小差，请刷新重试", 500), HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_HEAD(self):
        self.do_GET()

    def _route(self):
        path = self.path.split("?", 1)[0].rstrip("/") or "/"
        config = self.config
        day = make_day(config)

        if path == "/health":
            self._json({"ok": True, "app": APP_NAME, "version": "2.0.0", "today": day.today.isoformat()})
            return
        if path == "/manifest.json":
            self._send((WEB_DIR / "manifest.json").read_bytes(), content_type="application/json; charset=utf-8")
            return
        if path == "/sw.js":
            self._send((WEB_DIR / "sw.js").read_bytes(), content_type="application/javascript; charset=utf-8")
            return
        if path == "/icon.svg":
            self._send((WEB_DIR / "icon.svg").read_bytes(), content_type="image/svg+xml")
            return
        if path.startswith("/assets/"):
            name = path.rsplit("/", 1)[-1]
            file_path = ASSET_DIR / name
            if not ASSET_RE.match(name) or not file_path.exists():
                self._html(render_error("素材不存在", 404), HTTPStatus.NOT_FOUND)
                return
            ctype = "image/webp" if name.endswith(".webp") else "image/png"
            self._send(file_path.read_bytes(), content_type=ctype, cache="public, max-age=86400")
            return

        if path == "/api/today":
            self._json(build_card(day, config).to_dict())
            return
        if path == "/api/history":
            self._json(history_days(day, load_classroom()))
            return

        if path == "/history":
            self._html(render_history(day, history_days(day, load_classroom())))
            return
        if path == "/checklist":
            self._html(render_checklist(load_checklist(), config))
            return
        if path == "/about":
            self._html(render_about(day, dict(config, channel_label=channel_label(config))))
            return
        if path.startswith("/day/"):
            raw = path.rsplit("/", 1)[-1]
            try:
                target = dt.date.fromisoformat(raw)
            except ValueError:
                self._html(render_error("日期格式不对，应形如 2026-12-06", 404), HTTPStatus.NOT_FOUND)
                return
            if target < day.start or target > day.today:
                self._html(render_error("这一期还不存在哦", 404), HTTPStatus.NOT_FOUND)
                return
            card = build_card(Preconception(day.start, target, day.last_period, day.cycle_length), config)
            self._html(render_day(card, config, pager=render_pager(day, target)))
            return

        card = build_card(day, config)
        self._html(render_day(card, config, pager=render_pager(day, day.today)))

    def do_POST(self):
        self._json({"ok": False, "error": "暂不支持 POST"}, HTTPStatus.METHOD_NOT_ALLOWED)


def lan_ip() -> str:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        sock.close()
        return ip
    except Exception:
        return "127.0.0.1"


def serve(config: dict, port: int = None):
    port = int(port or config.get("port", 8787))
    Handler.config = config
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print("=" * 56)
    print("  备孕日历已启动 · %s" % APP_NAME)
    print("  电脑访问：http://127.0.0.1:%d" % port)
    print("  手机访问：http://%s:%d  （需同一 Wi-Fi）" % (lan_ip(), port))
    print("  正在推送：%s" % channel_label(config))
    print("  备孕开始：%s" % make_day(config).start)
    if not any(ASSET_DIR.glob("day-*.webp")):
        print("  提示：还没有动态配图，运行 `python app.py assets` 生成（需 Pillow）")
    print("  Ctrl+C 停止")
    print("=" * 56)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")
    finally:
        server.server_close()


def cmd_init(config: dict) -> int:
    from pregnancy.store import CONFIG_PATH

    if CONFIG_PATH.exists():
        print("config.json 已存在，未覆盖：%s" % CONFIG_PATH)
        return 0
    save_config(dict(DEFAULT_CONFIG, channels=[]))
    print("已生成 %s" % CONFIG_PATH)
    return 0


def cmd_today(config: dict, date: dt.date = None) -> int:
    card = build_card(make_day(config, date), config)
    print(markdown(card, today_url(config), config))
    return 0


def cmd_push(config: dict, dry_run: bool = False, force: bool = False, date: dt.date = None) -> int:
    day = make_day(config, date)
    card = build_card(day, config)
    url = today_url(config)
    if not is_public_url(url):
        url = ""
    msg = build_message(card, config, url)
    if not config.get("channels"):
        print("还没有配置推送通道。先看效果：python app.py today")
        if dry_run:
            print(json.dumps(preview_payload(config, msg), ensure_ascii=False, indent=2)[:4000])
        return 1 if not dry_run else 0
    if dry_run:
        print(json.dumps(preview_payload(config, msg), ensure_ascii=False, indent=2))
        print("\n（dry-run：以上内容未真正发送）")
        return 0
    results = dispatch(config, msg, dry_run=False, force=force, date=day.today)
    failed = [r for r in results if not r["ok"]]
    for r in results:
        print("%s  %-18s %s" % ("✅" if r["ok"] else "❌", r["channel"], r["detail"]))
    return 0 if not failed else 2


def cmd_preview(config: dict, date: dt.date = None, out_dir: Path = OUT_DIR) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    day = make_day(config, date)
    card = build_card(day, config)
    (out_dir / "today.html").write_text(render_day(card, config, pager=render_pager(day, day.today)), encoding="utf-8")
    (out_dir / "history.html").write_text(render_history(day, history_days(day, load_classroom())), encoding="utf-8")
    (out_dir / "checklist.html").write_text(render_checklist(load_checklist(), config), encoding="utf-8")
    (out_dir / "push.md").write_text(markdown(card, "", config), encoding="utf-8")
    (out_dir / "push.txt").write_text(plain_text(card, ""), encoding="utf-8")
    print("已导出：%s" % out_dir)
    return 0


def cmd_assets(force: bool = False) -> int:
    from pregnancy.assets import generate_days

    stats = generate_days(ASSET_DIR, force=force)
    print("素材完成：新增 %d 张，跳过 %d 张 -> %s" % (stats["made"], stats["skipped"], ASSET_DIR))
    return 0


def cmd_export(config: dict, out: str = "site", date: dt.date = None) -> int:
    from pregnancy.site import export_site

    target = Path(out)
    if not target.is_absolute():
        target = ROOT / target
    stats = export_site(config, target, today=date)
    size_mb = sum(f.stat().st_size for f in target.rglob("*") if f.is_file()) / 1024 / 1024
    print("静态站点已导出：%s" % target)
    print("  页面 %d 个，素材 %d 个，共 %.1f MB" % (stats["pages"], stats.get("assets", 0), size_mb))
    return 0


def cmd_daemon(config: dict, force: bool = False) -> int:
    hh, mm = (config.get("push_time") or "07:30").split(":")
    push_at = dt.time(int(hh), int(mm))
    print("定时推送已启动，每天 %s 推送。Ctrl+C 停止。" % push_at.strftime("%H:%M"))
    while True:
        now = dt.datetime.now()
        target = now.replace(hour=push_at.hour, minute=push_at.minute, second=0, microsecond=0)
        if target <= now:
            target += dt.timedelta(days=1)
        wait = (target - now).total_seconds()
        print("下次推送：%s（%.1f 小时后）" % (target.strftime("%Y-%m-%d %H:%M"), wait / 3600))
        try:
            time.sleep(max(1, min(wait, 3600)))
        except KeyboardInterrupt:
            print("\n已停止。")
            return 0
        if dt.datetime.now() >= target:
            try:
                cmd_push(config, force=force, date=target.date())
            except Exception:
                traceback.print_exc()
            time.sleep(90)


def cmd_check(config: dict, date: dt.date = None) -> int:
    day = make_day(config, date)
    card = build_card(day, config)
    print("备孕开始：%s" % day.start)
    print("今天：%s（%s）" % (day.today, day.label))
    if day.cycle_hint:
        print("周期：%s" % day.cycle_hint)
    print("今日科普：%s" % card.lesson.get("title", ""))
    print("今日饮食：%s" % (card.diet.meals[0][1] if card.diet else ""))
    print("推送通道：%s" % channel_label(config))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="app.py", description="备孕日历")
    parser.add_argument("--config", default=None)
    parser.add_argument("--date", default=None, help="模拟某一天 YYYY-MM-DD")
    sub = parser.add_subparsers(dest="command")
    p_serve = sub.add_parser("serve", help="启动手机端网页")
    p_serve.add_argument("--port", type=int, default=None)
    sub.add_parser("init")
    sub.add_parser("today")
    sub.add_parser("check")
    sub.add_parser("daemon")
    sub.add_parser("preview")
    p_push = sub.add_parser("push")
    p_push.add_argument("--dry-run", action="store_true")
    p_push.add_argument("--force", action="store_true")
    p_assets = sub.add_parser("assets")
    p_assets.add_argument("--force", action="store_true")
    p_export = sub.add_parser("export")
    p_export.add_argument("--out", default="site")
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    config = load_config(Path(args.config) if args.config else None)
    date = parse_date(args.date) if args.date else None
    command = args.command or "today"
    if command == "init":
        return cmd_init(config)
    if command == "serve":
        serve(config, args.port)
        return 0
    if command == "today":
        return cmd_today(config, date)
    if command == "check":
        return cmd_check(config, date)
    if command == "push":
        return cmd_push(config, dry_run=args.dry_run, force=args.force, date=date)
    if command == "preview":
        return cmd_preview(config, date)
    if command == "assets":
        return cmd_assets(force=args.force)
    if command == "export":
        return cmd_export(config, args.out, date)
    if command == "daemon":
        return cmd_daemon(config)
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
