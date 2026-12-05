"""把「日期 + 备孕天数」合成为一张每日卡片。"""

from __future__ import annotations

import datetime as dt
import json
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from .preconception import Preconception, friendly_date

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

MEAL_ORDER = [
    ("breakfast", "早餐"),
    ("morning_snack", "上午加餐"),
    ("lunch", "午餐"),
    ("afternoon_snack", "下午加餐"),
    ("dinner", "晚餐"),
    ("evening_snack", "睡前加餐"),
]

DAD_TASKS = [
    "今晚主动做一次饭，让她少站一会儿。",
    "陪她一起去孕前检查，抽血时递水、拿包。",
    "把家里的烟和酒收起来，你也一起戒。",
    "约一次「不谈备孕」的散步，只聊开心的事。",
    "睡前帮她按揉小腿 5 分钟，顺便聊聊天。",
    "主动查一下最近的一次体检什么时候过期。",
    "把猫砂盆的活接过来，别让她碰。",
    "周末做一顿少油少盐的饭，绿叶菜多一点。",
    "提醒她吃叶酸，然后自己也吃一颗。",
    "把「这个月必须中」换成「我们慢慢来」。",
    "一起看一集轻松的剧，手机调静音。",
    "帮她预约一次洗牙，备孕前把牙处理好。",
]

QUOTES = [
    "备孕不是任务，是两个人一起准备一件好事。",
    "慢一点没关系，身体有它自己的节奏。",
    "今天做对一件小事，就已经在向前走。",
    "不必和别人比进度，你们有自己的时间表。",
    "放松不是放弃，是给身体一点空间。",
    "好好吃饭、好好睡觉，就是最好的准备。",
]


def _load_json(name: str):
    with open(DATA_DIR / name, "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_classroom() -> List[dict]:
    return _load_json("classroom.json")


def load_meals() -> dict:
    return _load_json("meals.json")


def load_checklist() -> dict:
    return _load_json("checklist.json")


def load_tips() -> dict:
    return _load_json("tips.json")


@dataclass
class DietPlan:
    focus: str
    meals: List[tuple]
    highlights: List[str]
    note: str
    water_ml: int
    salt_g: float
    avoid: List[str]
    supplements: List[str]
    tips: List[str]


@dataclass
class DailyCard:
    day: Preconception
    lesson: Dict = field(default_factory=dict)
    diet: Optional[DietPlan] = None
    checklist: List[Dict] = field(default_factory=list)
    todos: List[str] = field(default_factory=list)
    safety: Dict = field(default_factory=dict)
    hacks: List[Dict] = field(default_factory=list)
    dad_task: str = ""
    quote: str = ""
    weight_text: str = ""

    @property
    def subject(self) -> str:
        title = self.lesson.get("title", "备孕日常")
        return "%s｜%s" % (self.day.label, title)

    def to_dict(self) -> dict:
        return {
            "day": self.day.as_dict(),
            "lesson": self.lesson,
            "diet": {
                "focus": self.diet.focus if self.diet else "",
                "meals": [{"label": l, "text": t} for l, t in (self.diet.meals if self.diet else [])],
                "highlights": self.diet.highlights if self.diet else [],
                "note": self.diet.note if self.diet else "",
                "water_ml": self.diet.water_ml if self.diet else 0,
                "salt_g": self.diet.salt_g if self.diet else 0,
                "avoid": self.diet.avoid if self.diet else [],
                "supplements": self.diet.supplements if self.diet else [],
                "tips": self.diet.tips if self.diet else [],
            },
            "checklist": self.checklist,
            "todos": self.todos,
            "safety": self.safety,
            "hacks": self.hacks,
            "dad_task": self.dad_task,
            "quote": self.quote,
            "weight_text": self.weight_text,
            "subject": self.subject,
        }


def pick_lesson(day: Preconception, lessons: List[dict]) -> Dict:
    """备孕课为主，每 4 天插一节怀孕知识。"""
    if not lessons:
        return {}
    idx = day.today.toordinal()
    pregnancy = [item for item in lessons if item.get("tag") != "备孕须知"]
    prep = [item for item in lessons if item.get("tag") == "备孕须知"]
    if idx % 4 == 3 and pregnancy:
        return pregnancy[idx % len(pregnancy)]
    pool = prep or lessons
    return pool[idx % len(pool)]


def build_diet(day: Preconception, meals: dict) -> DietPlan:
    notes = meals["notes"]
    pool = meals["menus"]
    chosen = pool[day.today.toordinal() % len(pool)]
    items = [(label, chosen.get(key, "")) for key, label in MEAL_ORDER if chosen.get(key)]
    return DietPlan(
        focus=notes["focus"],
        meals=items,
        highlights=list(chosen.get("highlights", [])),
        note=chosen.get("note", ""),
        water_ml=meals["meta"]["water_ml"],
        salt_g=meals["meta"]["salt_g"],
        avoid=list(notes["avoid"]),
        supplements=list(notes["supplements"]),
        tips=list(notes["tips"]),
    )


def pick_safety(day: Preconception, tips: dict) -> Dict:
    pool = tips.get("safety", [])
    return pool[day.today.toordinal() % len(pool)] if pool else {}


def pick_hacks(day: Preconception, tips: dict, count: int = 2) -> List[Dict]:
    pool = tips.get("hacks", [])
    if not pool:
        return []
    start = day.today.toordinal() * 3
    return [pool[(start + i * 7) % len(pool)] for i in range(min(count, len(pool)))]


def pick_checklist(day: Preconception, checklist: dict, count: int = 3) -> List[Dict]:
    pool = checklist.get("items", [])
    if not pool:
        return []
    start = day.today.toordinal() * 2
    return [pool[(start + i) % len(pool)] for i in range(min(count, len(pool)))]


def pick_todos(day: Preconception, checklist: dict, count: int = 2) -> List[str]:
    pool = checklist.get("todo", [])
    if not pool:
        return []
    start = day.today.toordinal() * 3
    return [pool[(start + i * 4) % len(pool)] for i in range(min(count, len(pool)))]


def weight_advice(height_cm: Optional[float], weight_kg: Optional[float]) -> str:
    if not height_cm or not weight_kg:
        return "备孕理想 BMI 是 18.5~23.9；偏胖先减 5%~10%，偏瘦适当增重，都会让排卵更规律。"
    bmi = weight_kg / ((height_cm / 100.0) ** 2)
    if bmi < 18.5:
        return "孕前 BMI %.1f（偏瘦）：适当增重 2~3kg，保证主食和优质脂肪，别过度节食。" % bmi
    if bmi < 24:
        return "孕前 BMI %.1f（正常）：保持就好，每周 150 分钟中等强度运动。" % bmi
    if bmi < 28:
        return "孕前 BMI %.1f（偏胖）：减重 5%~10%% 就能明显改善排卵，每周减 0.5~1kg。" % bmi
    return "孕前 BMI %.1f（肥胖）：建议先减重 5%~10%%，同时筛查血糖、血压和甲功。" % bmi


def build_card(
    day: Preconception,
    config: Optional[dict] = None,
    classroom: Optional[List[dict]] = None,
    meals: Optional[dict] = None,
    checklist: Optional[dict] = None,
    tips: Optional[dict] = None,
) -> DailyCard:
    config = config or {}
    classroom = classroom if classroom is not None else load_classroom()
    meals = meals if meals is not None else load_meals()
    checklist = checklist if checklist is not None else load_checklist()
    tips = tips if tips is not None else load_tips()

    seed = day.today.toordinal()
    return DailyCard(
        day=day,
        lesson=pick_lesson(day, classroom),
        diet=build_diet(day, meals),
        checklist=pick_checklist(day, checklist),
        todos=pick_todos(day, checklist),
        safety=pick_safety(day, tips),
        hacks=pick_hacks(day, tips),
        dad_task=DAD_TASKS[seed % len(DAD_TASKS)],
        quote=QUOTES[(seed // 3) % len(QUOTES)],
        weight_text=weight_advice(config.get("height_cm"), config.get("pre_weight_kg")),
    )


def history_days(day: Preconception, classroom: List[dict]) -> List[dict]:
    rows = []
    current = day.start
    while current <= day.today:
        item = Preconception(day.start, current, day.last_period, day.cycle_length)
        lesson = pick_lesson(item, classroom)
        rows.append(
            {
                "date": current.isoformat(),
                "date_cn": "%d月%d日" % (current.month, current.day),
                "weekday": "一二三四五六日"[current.weekday()],
                "day": item.days,
                "label": item.label,
                "title": lesson.get("title", ""),
                "tag": lesson.get("tag", ""),
                "is_today": current == day.today,
            }
        )
        current += dt.timedelta(days=1)
    return rows


def _cycle_line(day: Preconception) -> str:
    return day.cycle_hint or ""


def markdown(card: DailyCard, url: str = "", config: Optional[dict] = None) -> str:
    config = config or {}
    day = card.day
    lines = ["## %s" % card.subject, ""]
    if url and is_public_url(url) and config.get("push_image", True):
        lines.append("![今日配图](%sassets/day-%d.webp)" % (url.rstrip("/") + "/", day.today.isoweekday()))
        lines.append("")
    lines.append("%s ｜ 备孕第 %d 天" % (friendly_date(day.today), day.days))
    if day.cycle_hint:
        lines.append(day.cycle_hint)
    lines.append("")

    lesson = card.lesson
    if lesson:
        lines.append("### 今日科普 · %s" % lesson.get("title", ""))
        lines.append("> %s" % lesson.get("hook", ""))
        for sec in lesson.get("sections", [])[:3]:
            lines.append("- **%s**：%s" % (sec.get("h", ""), sec.get("p", "")))
        if lesson.get("tip"):
            lines.append("- **小贴士**：%s" % lesson["tip"])
        lines.append("")

    if card.diet:
        lines.append("### 今日饮食")
        for label, text in card.diet.meals:
            lines.append("- **%s**：%s" % (label, text))
        lines.append("")
        lines.append("> 重点：%s｜饮水 %sml｜盐 <%sg" % ("、".join(card.diet.highlights) or "均衡饮食", card.diet.water_ml, card.diet.salt_g))
        if card.diet.note:
            lines.append("> %s" % card.diet.note)
        lines.append("")

    if card.checklist or card.todos:
        lines.append("### 备孕清单")
        for item in card.checklist:
            lines.append("- [ ] %s（%s）" % (item.get("name", ""), item.get("when", "")))
        for todo in card.todos:
            lines.append("- [ ] %s" % todo)
        lines.append("")

    if card.safety:
        lines.append("### 安全提醒")
        lines.append("- **%s**：%s" % (card.safety.get("title", ""), card.safety.get("detail", "")))
        lines.append("")

    if card.hacks:
        lines.append("### 今日小技巧")
        for item in card.hacks:
            lines.append("- **%s**：%s" % (item.get("title", ""), item.get("detail", "")))
        lines.append("")

    lines.append("### 给爸爸的小任务")
    lines.append("- %s" % card.dad_task)
    lines.append("")

    if url:
        lines.append("[查看完整今日卡片](%s)" % url)
        lines.append("")
        yesterday = day.today - dt.timedelta(days=1)
        lines.append("### 往期")
        if yesterday >= day.start:
            lines.append("- [昨天的卡片](%sday/%s) ｜ [全部往期](%shistory)" % (url.rstrip("/") + "/", yesterday.isoformat(), url.rstrip("/") + "/"))
        else:
            lines.append("- [全部往期](%shistory)" % (url.rstrip("/") + "/"))
        lines.append("")

    lines.append("---")
    lines.append("内容仅供健康参考，具体请遵医嘱。")
    return "\n".join(lines)


def plain_text(card: DailyCard, url: str = "") -> str:
    day = card.day
    parts = ["【%s】" % card.subject, "%s，备孕第 %d 天。" % (friendly_date(day.today), day.days)]
    if day.cycle_hint:
        parts.append(day.cycle_hint)
    if card.lesson:
        parts += ["", "今日科普：%s" % card.lesson.get("title", "")]
        for sec in card.lesson.get("sections", [])[:2]:
            parts.append("· %s：%s" % (sec.get("h", ""), sec.get("p", "")))
    if card.diet:
        parts += ["", "今日饮食："]
        for label, text in card.diet.meals:
            parts.append("· %s：%s" % (label, text))
    if card.safety:
        parts += ["", "安全提醒：%s：%s" % (card.safety.get("title", ""), card.safety.get("detail", ""))]
    if card.todos:
        parts += ["", "今日待办："] + ["· %s" % t for t in card.todos]
    parts += ["", "给爸爸：%s" % card.dad_task]
    if url:
        parts.append("详情：%s" % url)
    parts.append("——内容仅供参考，请遵医嘱。")
    return "\n".join(parts)


def is_public_url(url: str) -> bool:
    if not url or not url.startswith("http"):
        return False
    host = url.split("//", 1)[-1].split("/", 1)[0]
    return not (
        host.startswith("127.0.0.1")
        or host.startswith("localhost")
        or host.startswith("192.168.")
        or host.startswith("10.")
        or host.startswith("172.16.")
    )
