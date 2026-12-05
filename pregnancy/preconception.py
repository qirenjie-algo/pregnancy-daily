"""备孕日历的核心时间模型。

不再有孕周、预产期的概念，只关心：
    - 备孕第几天（从 start_date 开始）
    - 可选：当前月经周期第几天、是否处于易孕期
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Optional, Tuple

DEFAULT_CYCLE = 28


@dataclass(frozen=True)
class Preconception:
    start: dt.date
    today: dt.date
    last_period: Optional[dt.date] = None
    cycle_length: int = DEFAULT_CYCLE

    @property
    def days(self) -> int:
        """备孕第几天，1 起算。"""
        return max((self.today - self.start).days + 1, 1)

    @property
    def label(self) -> str:
        return "备孕第 %d 天" % self.days

    @property
    def cycle_day(self) -> Optional[int]:
        if not self.last_period:
            return None
        diff = (self.today - self.last_period).days
        if diff < 0:
            return None
        return diff % max(self.cycle_length, 21) + 1

    @property
    def ovulation_day(self) -> int:
        return max(self.cycle_length - 14, 1)

    @property
    def fertile_range(self) -> Tuple[int, int]:
        return max(self.ovulation_day - 5, 1), self.ovulation_day + 1

    @property
    def phase(self) -> Optional[str]:
        day = self.cycle_day
        if day is None:
            return None
        low, high = self.fertile_range
        if day == self.ovulation_day:
            return "排卵日前后"
        if low <= day <= high:
            return "易孕期"
        if day <= 5:
            return "月经期"
        if day < low:
            return "卵泡期"
        return "黄体期"

    @property
    def cycle_hint(self) -> Optional[str]:
        day = self.cycle_day
        if day is None:
            return None
        low, high = self.fertile_range
        if self.phase == "排卵日前后":
            return "周期第 %d 天 · 今天大约排卵" % day
        if self.phase == "易孕期":
            return "周期第 %d 天 · 易孕期（第 %d~%d 天）" % (day, low, high)
        return "周期第 %d 天 · %s" % (day, self.phase)

    @property
    def next_period_days(self) -> Optional[int]:
        day = self.cycle_day
        if day is None:
            return None
        return max(self.cycle_length - day + 1, 0)

    def as_dict(self) -> dict:
        return {
            "start": self.start.isoformat(),
            "today": self.today.isoformat(),
            "days": self.days,
            "label": self.label,
            "cycle_day": self.cycle_day,
            "phase": self.phase,
            "cycle_hint": self.cycle_hint,
            "fertile_range": list(self.fertile_range),
            "ovulation_day": self.ovulation_day,
        }


def parse_date(value) -> dt.date:
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    if isinstance(value, str):
        return dt.date.fromisoformat(value.strip().replace("/", "-").replace(".", "-"))
    raise TypeError("无法识别的日期: %r" % (value,))


def friendly_date(date: dt.date) -> str:
    return "%d月%d日 周%s" % (date.month, date.day, "一二三四五六日"[date.weekday()])
