"""지역·배출 기준 데이터 (읽기 전용)
- 아파트: region_data/apartments.json (시연용 가상 25개 단지, tools/build_region_json.py가 엑셀에서 만듦)
- 빌라·주택: 관악구청 공식 안내(자료1)를 코드에 그대로 옮긴 HOUSE
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

DAYS = ["월", "화", "수", "목", "금", "토", "일"]
CATEGORIES = {"recycle": "분리수거", "general": "종량제(일반쓰레기)", "food": "음식물쓰레기"}

# 재활용 품목 (분리수거를 품목별로 나눌 때 쓰는 7가지)
ITEMS = ["종이", "스티로폼", "플라스틱", "캔", "유리병", "비닐", "투명 페트병"]
ITEM_SHORT = {"투명 페트병": "투명페트병"}   # 한 줄 요약에서 쓰는 짧은 이름 (없으면 그대로)
LEGACY_ITEM = {"종이": "종이·스티로폼", "스티로폼": "종이·스티로폼", "플라스틱": "플라스틱·캔·유리병",
               "캔": "플라스틱·캔·유리병", "유리병": "플라스틱·캔·유리병"}   # 4품목 시절 저장 파일 호환


def short(item: str) -> str:
    return ITEM_SHORT.get(item, item)


def sched(days, always=False, start="18:00", end="24:00", next_day=False) -> dict:
    """배출 일정 하나: 요일들 + 시작~끝 시간 (next_day=True면 끝이 다음 날) 또는 24시간 상시."""
    return {"days": list(days), "always": always, "start": start, "end": end, "next_day": next_day}


# 관악구청 재활용품 분리배출 안내 (자료1). 일반 재활용은 일~금, 투명 페트병·폐비닐은 목요일만. 음식물은 자료에 없어서 비워 둬요.
_NO_SAT = ["월", "화", "수", "목", "금", "일"]
HOUSE = {
    "recycle": {"split": True, "all": sched(_NO_SAT),
                "items": {"종이": sched(_NO_SAT), "스티로폼": sched(_NO_SAT), "플라스틱": sched(_NO_SAT),
                          "캔": sched(_NO_SAT), "유리병": sched(_NO_SAT),
                          "비닐": sched(["목"]), "투명 페트병": sched(["목"])}},
    "general": sched(_NO_SAT),
    "food": sched([]),
}
HOUSE_NOTES = [
    "일반 재활용품(종이·캔·유리병·플라스틱 등)은 일~금요일 18:00~24:00에 내놓아요.",
    "투명 페트병과 폐비닐은 목요일 18:00~24:00에, 각각 따로 분리해서 내놓아요.",
    "토요일에는 모든 재활용품과 일반쓰레기를 내놓을 수 없어요.",
    "배출 장소는 내 집(점포) 앞이에요.",
]
HOUSE_FOOD_NOTE = "음식물쓰레기는 구청 자료에 요일이 없어서 직접 정해 주세요."


@lru_cache(maxsize=1)
def apartments() -> list[dict]:
    p = Path(__file__).parent / "region_data" / "apartments.json"
    return json.loads(p.read_text(encoding="utf-8"))


def gus() -> list[str]:
    seen = []
    for a in apartments():
        if a["gu"] not in seen:
            seen.append(a["gu"])
    return seen


def dongs(gu: str) -> list[str]:
    return sorted({a["dong"] for a in apartments() if a["gu"] == gu})


def apts(gu: str, dong: str | None = None) -> list[dict]:
    return [a for a in apartments() if a["gu"] == gu and (dong is None or a["dong"] == dong)]


def get_apt(apt_id: str | None) -> dict | None:
    return next((a for a in apartments() if a["id"] == apt_id), None)
