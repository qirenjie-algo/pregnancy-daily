"""备孕日历的移动端页面。"""

from __future__ import annotations

import datetime as dt
import html
from pathlib import Path
from typing import Dict, List, Optional

from .content import DailyCard
from .preconception import Preconception, friendly_date
from .visuals import MEAL_ICONS

APP_NAME = "备孕日历"
ASSET_DIR = Path(__file__).resolve().parent.parent / "web" / "assets"

CSS = """
:root{
  --bg:#f7faf4; --card:#ffffff; --ink:#2f3a30; --muted:#7d8a7d;
  --accent:#5f9e6e; --accent2:#e8a05a; --line:#e6efe2;
}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;padding:0}
body{
  background:var(--bg); color:var(--ink);
  font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
  font-size:16px; line-height:1.65; padding-bottom:78px;
}
.wrap{max-width:520px;margin:0 auto;padding:18px 16px 8px}
.banner{display:block;width:100%;height:auto;border-radius:20px;margin-bottom:14px;
  box-shadow:0 8px 22px rgba(90,130,90,.14);background:#eef6ea}
.hero{
  background:linear-gradient(135deg,#e4f2dc 0%,#cfe8c6 45%,#b6d9ad 100%);
  border-radius:24px;padding:22px 20px 18px;color:#2f3a30;
  box-shadow:0 10px 24px rgba(95,158,110,.18);position:relative;overflow:hidden;
}
.hero:after{content:"";position:absolute;right:-40px;top:-50px;width:150px;height:150px;
  background:rgba(255,255,255,.3);border-radius:50%}
.hero .date{font-size:13px;opacity:.8;letter-spacing:.5px}
.hero h1{margin:6px 0 2px;font-size:30px;letter-spacing:1px;font-weight:700}
.hero .sub{font-size:14px;opacity:.85}
.hero .meta{display:flex;justify-content:space-between;font-size:12px;margin-top:12px;opacity:.85}
.card{background:var(--card);border-radius:18px;padding:16px 18px;margin-top:14px;
  box-shadow:0 4px 16px rgba(80,110,80,.06);border:1px solid var(--line)}
.card h2{margin:0 0 10px;font-size:15px;letter-spacing:.5px;display:flex;align-items:center;gap:8px;color:#33452f}
.card h2 .ico{font-size:18px}
.card p{margin:0 0 8px}
.muted{color:var(--muted);font-size:13px}
.pill{display:inline-block;padding:2px 10px;border-radius:99px;font-size:12px;
  background:#eef7ea;color:#4a7a52;margin:2px 6px 2px 0;border:1px solid #d5e8cf}
.meals{list-style:none;padding:0;margin:0}
.meals li{display:flex;gap:10px;padding:9px 0;border-bottom:1px dashed var(--line)}
.meals li:last-child{border:none;padding-bottom:0}
.meals b{flex:0 0 82px;color:#4a7a52;font-weight:600;font-size:13.5px}
.meals span{flex:1;font-size:14.5px}
.checklist{list-style:none;padding:0;margin:0}
.checklist li{display:flex;gap:10px;padding:8px 0;font-size:14.5px;border-bottom:1px dashed var(--line)}
.checklist li:last-child{border:none}
.checklist .box{flex:0 0 16px;height:16px;margin-top:5px;border:2px solid #b9d3b1;border-radius:4px}
.checklist .when{color:var(--muted);font-size:12.5px;margin-left:6px}
.lesson .hook{color:var(--muted);font-size:14px;margin:0 0 10px}
.lesson .lesson-title{font-size:17px;font-weight:700;margin:2px 0 6px;line-height:1.5}
.lesson .sec{font-size:14.5px;margin-bottom:10px;line-height:1.7}
.lesson .sec b{color:#4a7a52}
.note{background:#f8f5ea;border:1px dashed #e3d3a8;border-radius:12px;padding:10px 12px;font-size:13.5px;color:#7a6640;margin-top:12px}
.tip{display:flex;gap:8px;font-size:14px;margin-bottom:8px}
.tip:before{content:"•";color:var(--accent);flex:0 0 auto}
.safety{background:#fdf7f2;border-color:#f0d9c8}
.safety p{font-size:14.5px;margin:0}
.safety b{color:#b5703f}
.dad{background:linear-gradient(135deg,#eef7ea,#e2f0da);border:none}
.dad p{font-size:15px}
.quote{font-size:14px;color:#7f8f7a;font-style:italic;text-align:center;padding:4px 0}
footer{text-align:center;color:#a9b5a5;font-size:12px;padding:18px 10px 26px;line-height:1.7}
nav{position:fixed;left:0;right:0;bottom:0;background:rgba(255,255,255,.95);
  backdrop-filter:blur(10px);border-top:1px solid var(--line);display:flex;max-width:520px;margin:0 auto;z-index:9}
nav a{flex:1;text-align:center;padding:10px 0 12px;color:var(--muted);text-decoration:none;font-size:12px}
nav a .i{display:block;font-size:19px;margin-bottom:2px}
nav a.on{color:var(--accent);font-weight:600}
.pager{display:flex;align-items:center;justify-content:space-between;gap:8px;
  background:#fff;border:1px solid var(--line);border-radius:16px;padding:12px 14px;margin-top:14px;font-size:13.5px}
.pager a{color:var(--accent);text-decoration:none;white-space:nowrap}
.pager span{color:var(--muted);font-size:12.5px}
a.plain{color:inherit;text-decoration:none}
.top{display:flex;align-items:center;gap:8px;padding:6px 0 10px}
.top a{color:var(--accent);text-decoration:none;font-size:14px}
h1.page{font-size:22px;margin:6px 0 4px}
.hist{display:flex;gap:12px;align-items:center;background:#fff;border:1px solid var(--line);
  border-radius:14px;padding:10px 12px;margin-bottom:8px;text-decoration:none;color:inherit}
.hist .d{font-size:13px;color:var(--muted)}
.hist .t{font-size:14.5px;font-weight:600}
.hist.now{border-color:var(--accent);background:#f6fbf3}
.group{font-size:13px;color:var(--muted);margin:18px 4px 6px;letter-spacing:.5px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.stat{background:#f4faf1;border-radius:12px;padding:10px 12px}
.stat .k{font-size:12px;color:var(--muted)}
.stat .v{font-size:16px;font-weight:600;margin-top:2px}
.badge{display:inline-block;background:#2f3a30;color:#fff;border-radius:8px;padding:1px 8px;font-size:12px;margin-left:6px;font-weight:400}
"""


def _esc(value) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def _page(title: str, body: str, active: str = "today", nav: bool = True) -> str:
    tabs = [
        ("today", "/", "🍀", "今日"),
        ("history", "/history", "🗂️", "往期"),
        ("checklist", "/checklist", "✅", "清单"),
        ("about", "/about", "💡", "说明"),
    ]
    nav_html = ""
    if nav:
        items = "".join(
            '<a class="%s" href="%s"><span class="i">%s</span>%s</a>'
            % ("on" if key == active else "", href, icon, label)
            for key, href, icon, label in tabs
        )
        nav_html = "<nav>%s</nav>" % items
    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#e4f2dc">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<title>%s</title>
<link rel="manifest" href="/manifest.json">
<link rel="apple-touch-icon" href="/icon.svg">
<style>%s</style>
</head>
<body>
<div class="wrap">%s</div>
%s
<script>if('serviceWorker' in navigator){navigator.serviceWorker.register('/sw.js').catch(function(){})}</script>
</body>
</html>""" % (_esc(title), CSS, body, nav_html)


def _banner(day: Preconception) -> str:
    index = day.today.isoweekday()
    name = "day-%d.webp" % index
    if not (ASSET_DIR / name).exists():
        return ""
    return (
        '<img class="banner" src="/assets/%s" alt="备孕日历" width="720" height="405" '
        'loading="eager" decoding="async">' % name
    )


def _hero(card: DailyCard) -> str:
    day = card.day
    return """
<div class="hero">
  <div class="date">%s</div>
  <h1>%s</h1>
  <div class="sub">从 %s 开始记录</div>
  <div class="meta"><span>%s</span><span>慢慢来，比较快</span></div>
</div>""" % (
        _esc(friendly_date(day.today)),
        _esc(day.label),
        _esc(day.start.strftime("%Y年%m月%d日")),
        _esc(day.cycle_hint or "备孕期"),
    )


def _list(items: List[str]) -> str:
    return "".join('<div class="tip">%s</div>' % _esc(i) for i in items if i)


def _pager(day: Preconception, date: dt.date) -> str:
    prev_date = date - dt.timedelta(days=1)
    next_date = date + dt.timedelta(days=1)
    left = (
        '<a href="/day/%s">‹ %s</a>' % (prev_date.isoformat(), _esc(prev_date.strftime("%m月%d日")))
        if prev_date >= day.start else "<span>已是最早一期</span>"
    )
    right = (
        '<a href="/day/%s">%s ›</a>' % (next_date.isoformat(), _esc(next_date.strftime("%m月%d日")))
        if next_date <= day.today else "<span>已是最新一期</span>"
    )
    return '<div class="pager">%s<a href="/history">全部往期</a>%s</div>' % (left, right)


def render_pager(day: Preconception, date: dt.date) -> str:
    return _pager(day, date)


def render_day(card: DailyCard, config: dict, pager: str = "") -> str:
    day = card.day
    lesson = card.lesson
    diet = card.diet

    lesson_html = ""
    if lesson:
        sections = "".join(
            '<div class="sec"><b>%s</b>：%s</div>' % (_esc(sec.get("h", "")), _esc(sec.get("p", "")))
            for sec in lesson.get("sections", [])
        )
        tip_block = '<div class="note">💡 %s</div>' % _esc(lesson["tip"]) if lesson.get("tip") else ""
        lesson_html = (
            '<div class="card lesson"><h2><span class="ico">📚</span>今日科普'
            '<span class="badge">%s</span></h2>'
            '<div class="lesson-title">%s</div><p class="hook">%s</p>%s%s</div>'
            % (_esc(lesson.get("tag", "备孕须知")), _esc(lesson.get("title", "")),
               _esc(lesson.get("hook", "")), sections, tip_block)
        )

    meals = "".join(
        '<li><b>%s %s</b><span>%s</span></li>'
        % (_esc(MEAL_ICONS.get(label, "")), _esc(label), _esc(text))
        for label, text in (diet.meals if diet else [])
    )
    highlights = "".join('<span class="pill">%s</span>' % _esc(h) for h in (diet.highlights if diet else []))
    avoid = "".join('<span class="pill">%s</span>' % _esc(a) for a in (diet.avoid if diet else []))
    supplements = "".join('<div class="tip">%s</div>' % _esc(s) for s in (diet.supplements if diet else []))

    checks = "".join(
        '<li><span class="box"></span><div>%s<span class="when">%s</span></div></li>'
        % (_esc(item.get("name", "")), _esc(item.get("when", "")))
        for item in card.checklist
    )
    todos = "".join(
        '<li><span class="box"></span><div>%s</div></li>' % _esc(item) for item in card.todos
    )
    todo_html = ""
    if checks or todos:
        todo_html = (
            '<div class="card"><h2><span class="ico">✅</span>备孕清单</h2>'
            '<ul class="checklist">%s%s</ul>'
            '<p class="muted" style="margin-top:10px"><a class="plain" href="/checklist" style="color:#5f9e6e">查看完整清单 ›</a></p></div>'
            % (checks, todos)
        )

    safety_html = ""
    if card.safety:
        safety_html = (
            '<div class="card safety"><h2><span class="ico">🛡️</span>安全提醒</h2>'
            "<p><b>%s</b>：%s</p></div>"
            % (_esc(card.safety.get("title", "")), _esc(card.safety.get("detail", "")))
        )

    hacks_html = ""
    if card.hacks:
        hacks_html = (
            '<div class="card"><h2><span class="ico">💡</span>今日小技巧</h2>%s</div>'
            % _list(["%s：%s" % (h.get("title", ""), h.get("detail", "")) for h in card.hacks])
        )

    body = """
%s
%s
%s
<div class="card">
  <h2><span class="ico">🥗</span>今日饮食</h2>
  <ul class="meals">%s</ul>
  <div style="margin-top:12px">%s</div>
  <div class="muted" style="margin-top:6px">饮水约 %sml · 盐 &lt;%sg</div>
  <div class="muted" style="margin-top:6px">%s</div>
  %s
</div>

<div class="card">
  <h2><span class="ico">🚫</span>备孕忌口</h2>
  <div>%s</div>
  <p class="muted" style="margin:12px 0 6px">补剂参考</p>
  %s
</div>

%s
%s
%s

<div class="card dad">
  <h2><span class="ico">💗</span>给爸爸的小任务</h2>
  <p>%s</p>
</div>

<div class="card">
  <h2><span class="ico">⚖️</span>体重与心情</h2>
  <div class="note" style="margin-top:0">%s</div>
  <p class="quote" style="margin-top:12px">“%s”</p>
</div>

%s

<footer>
  备孕日历 · 每天 %s 推送<br>
  内容仅供健康科普参考，不构成医疗建议，具体请遵医嘱。
</footer>
""" % (
        _banner(day),
        _hero(card),
        lesson_html,
        meals,
        highlights,
        diet.water_ml if diet else 0,
        diet.salt_g if diet else 0,
        diet.focus if diet else "",
        ('<div class="note">%s</div>' % _esc(diet.note)) if diet and diet.note else "",
        avoid,
        supplements,
        todo_html,
        safety_html,
        hacks_html,
        _esc(card.dad_task),
        _esc(card.weight_text),
        _esc(card.quote),
        pager,
        _esc(config.get("push_time", "07:30")),
    )
    return _page("%s · %s" % (day.label, APP_NAME), body, "today")


def render_history(day: Preconception, rows: List[dict]) -> str:
    items = []
    for row in reversed(rows):
        items.append(
            '<a class="hist%s" href="/day/%s"><div><div class="d">%s 周%s · 第 %d 天</div>'
            '<div class="t">%s</div></div></a>'
            % (" now" if row["is_today"] else "", row["date"], _esc(row["date_cn"]), _esc(row["weekday"]),
               row["day"], _esc(row["title"]))
        )
    body = """
<div class="top"><a href="/">‹ 今日</a></div>
<h1 class="page">往期回顾</h1>
<p class="muted">共 %d 期 · %s 至 %s</p>
%s
<footer>每一天都在这里，点开即可回看当天的科普与饮食。</footer>""" % (
        len(rows), _esc(rows[0]["date"]), _esc(rows[-1]["date"]), "".join(items)
    )
    return _page("往期 · %s" % APP_NAME, body, "history")


def render_checklist(checklist: dict, config: dict) -> str:
    groups: Dict[str, List[dict]] = {}
    for item in checklist.get("items", []):
        groups.setdefault(item.get("group", "其他"), []).append(item)
    blocks = []
    for group in ("女方", "男方", "双方"):
        if group not in groups:
            continue
        blocks.append('<div class="group">%s</div>' % group)
        for item in groups[group]:
            blocks.append(
                '<div class="hist"><div><div class="t">%s</div>'
                '<div class="d">%s · %s</div></div></div>'
                % (_esc(item.get("name", "")), _esc(item.get("when", "")), _esc(item.get("note", "")))
            )
    todos = "".join('<li><span class="box"></span><div>%s</div></li>' % _esc(t) for t in checklist.get("todo", []))
    body = """
<div class="top"><a href="/">‹ 今日</a></div>
<h1 class="page">备孕清单</h1>
<p class="muted">孕前检查建议在备孕前 3 个月完成，发现问题还有时间调整。</p>
<div class="card"><h2><span class="ico">🩺</span>检查项目</h2>%s</div>
<div class="card"><h2><span class="ico">✅</span>备孕待办</h2><ul class="checklist">%s</ul></div>
<footer>清单仅供提醒，具体项目以医生建议为准。</footer>""" % ("".join(blocks), todos)
    return _page("清单 · %s" % APP_NAME, body, "checklist")


def render_about(day: Preconception, config: dict) -> str:
    body = """
<div class="top"><a href="/">‹ 今日</a></div>
<h1 class="page">关于这个小应用</h1>
<div class="card">
  <h2><span class="ico">🍀</span>备孕档案</h2>
  <div class="grid2">
    <div class="stat"><div class="k">开始备孕</div><div class="v">%s</div></div>
    <div class="stat"><div class="k">已经</div><div class="v">%d 天</div></div>
    <div class="stat"><div class="k">周期长度</div><div class="v">%d 天</div></div>
    <div class="stat"><div class="k">上次月经</div><div class="v">%s</div></div>
  </div>
  <p class="muted" style="margin-top:10px">在 config.json 里填 last_period 和 cycle_length，就能看到易孕期提示。</p>
</div>
<div class="card">
  <h2><span class="ico">⏰</span>推送</h2>
  <p>每天 <b>%s</b> 推送到「%s」。</p>
  <p class="muted">推送 = 备孕天数 + 今日科普 + 三餐三点 + 备孕清单 + 安全提醒 + 小技巧 + 给爸爸的任务。</p>
</div>
<div class="card">
  <h2><span class="ico">🛡️</span>说明</h2>
  <p>本应用只服务于备孕阶段，不含孕周、预产期和产检日程。</p>
  <p class="muted">所有内容仅供健康科普，不构成医疗建议；有具体问题请咨询医生。</p>
</div>
<footer>备孕日历 · 本地运行，数据不外传。</footer>""" % (
        _esc(day.start.isoformat()),
        day.days,
        int(config.get("cycle_length", 28)),
        _esc(config.get("last_period") or "未填写"),
        _esc(config.get("push_time", "07:30")),
        _esc(config.get("channel_label", "微信")),
    )
    return _page("说明 · %s" % APP_NAME, body, "about")


def render_error(message: str, status: int = 404) -> str:
    body = """
<div class="card" style="margin-top:40px;text-align:center">
  <h1 class="page">%d</h1>
  <p>%s</p>
  <p><a class="plain" href="/" style="color:#5f9e6e">回到今日</a></p>
</div>""" % (status, _esc(message))
    return _page("出错了 · %s" % APP_NAME, body, "today")
