"""把整站导出为静态文件，方便部署到 GitHub Pages / 任意静态托管。"""

from __future__ import annotations

import datetime as dt
import re
import shutil
from pathlib import Path
from typing import Dict, Optional

from .content import build_card, history_days, load_checklist, load_classroom
from .preconception import Preconception, parse_date
from .render import render_about, render_checklist, render_day, render_history, render_pager

WEB_DIR = Path(__file__).resolve().parent.parent / "web"

LINK_RE_DAY = re.compile(r'href="/(day)/([0-9-]+)"')
LINK_RE_PAGE = re.compile(r'href="/(history|checklist|about)"')


def rebase(html: str, depth: int) -> str:
    prefix = "../" * depth
    out = LINK_RE_DAY.sub(lambda m: 'href="%sday/%s.html"' % (prefix, m.group(2)), html)
    out = LINK_RE_PAGE.sub(lambda m: 'href="%s%s.html"' % (prefix, m.group(1)), out)
    out = out.replace('href="/"', 'href="%sindex.html"' % prefix)
    out = out.replace('href="/', 'href="%s' % prefix)
    out = out.replace('src="/', 'src="%s' % prefix)
    out = out.replace("register('/sw.js')", "register('%ssw.js')" % prefix)
    out = out.replace('href="/manifest.json"', 'href="%smanifest.json"' % prefix)
    return out


def _write(path: Path, html: str, depth: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(rebase(html, depth), encoding="utf-8")


def export_site(config: dict, out_dir: Path, today: Optional[dt.date] = None) -> Dict[str, int]:
    out_dir = Path(out_dir)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    start = parse_date(config.get("start_date") or dt.date.today().isoformat())
    last = parse_date(config["last_period"]) if config.get("last_period") else None
    cycle = int(config.get("cycle_length") or 28)
    today = today or dt.date.today()
    day = Preconception(start, today, last, cycle)
    classroom = load_classroom()
    checklist = load_checklist()

    def day_at(date: dt.date) -> Preconception:
        return Preconception(start, date, last, cycle)

    stats = {"pages": 0}
    _write(out_dir / "index.html", render_day(build_card(day, config), config, pager=render_pager(day, today)), 0)
    stats["pages"] += 1

    for item in history_days(day, classroom):
        date = dt.date.fromisoformat(item["date"])
        html = render_day(build_card(day_at(date), config), config, pager=render_pager(day, date))
        _write(out_dir / "day" / ("%s.html" % item["date"]), html, 1)
        _write(out_dir / "day" / item["date"] / "index.html", html, 2)
        stats["pages"] += 2

    history_html = render_history(day, history_days(day, classroom))
    _write(out_dir / "history.html", history_html, 0)
    _write(out_dir / "history" / "index.html", history_html, 1)

    checklist_html = render_checklist(checklist, config)
    _write(out_dir / "checklist.html", checklist_html, 0)
    _write(out_dir / "checklist" / "index.html", checklist_html, 1)

    about_html = render_about(day, config)
    _write(out_dir / "about.html", about_html, 0)
    stats["pages"] += 4

    shutil.copytree(WEB_DIR / "assets", out_dir / "assets", dirs_exist_ok=True)
    for name in ("manifest.json", "sw.js", "icon.svg"):
        shutil.copyfile(WEB_DIR / name, out_dir / name)
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")

    stats["assets"] = len(list((out_dir / "assets").glob("*")))
    return stats
