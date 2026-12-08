"""내 지역·배출 일정 설정 저장소 (담당: 인혜)
지금은 data/settings.json 파일 하나에 저장해요. DB로 바꿀 땐 _read() / _write() 두 함수만 고치면 돼요.

일정(sched) 하나 = {"days": ["수"], "always": False, "start": "08:00", "end": "09:00", "next_day": True}
  · always=True  → 24시간 상시 (요일·시간 무시)
  · next_day=True → 끝나는 시간이 '다음 날'이에요. 위 예시는 "수 08:00 ~ 목 09:00"
  · 분리수거(recycle)는 {"split": bool, "all": 일정, "items": {품목: 일정}}
    split=False면 all을 모든 품목에 쓰고, True면 품목마다 따로예요 (region_data.ITEMS 4가지).

──────────────── 팀원용 사용법 (요일표 화면 등) ────────────────
    from settings_store import get_schedule, region_label
    sch = get_schedule()         # 설정이 없으면 None
    sch["region"]                # "관악구 신림동 · 신림그린파크 1단지"
    sch["week"]["수"]            # {"recycle": "08:00~", "general": "상시", "food": None,
                                 #  "recycle_items": {"종이·스티로폼": "08:00~", ...}}  (없는 날은 None)
    sch["notes"]                 # 화면 아래에 보여 줄 안내 문장들
    region_label()               # 상단 지역 칩에 쓸 글자 ("관악구 신림동")
다음 날까지 이어지는 배출은 시작한 요일에 "08:00~", 끝나는 요일에 "~09:00(마감)"으로 나와요.
─────────────────────────────────────────────────────────────
"""
from __future__ import annotations

import json
from pathlib import Path

import region_data as rd

DATA_DIR = Path(__file__).parent / "data"
SETTINGS_FILE = DATA_DIR / "settings.json"


# ───────── 저장 방식 (DB로 바꿀 땐 여기 두 함수만) ─────────
def _read() -> dict:
    if not SETTINGS_FILE.exists():
        return {}
    try:
        return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def _write(data: dict) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    tmp = SETTINGS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(SETTINGS_FILE)


# ───────── 정리(예전 저장 형식도 읽어요) ─────────
def clean_sched(c: dict) -> dict:
    start, end = c.get("start", "18:00"), c.get("end", "24:00")
    # 예전 형식엔 next_day가 없어서, 끝이 시작보다 빠르면 다음 날로 봐요
    nxt = c["next_day"] if "next_day" in c else (end <= start and end != "24:00")
    if end == "24:00":
        nxt = False
    return {"days": [d for d in rd.DAYS if d in c.get("days", [])], "always": bool(c.get("always")),
            "start": start, "end": end, "next_day": bool(nxt)}


def clean_recycle(r: dict) -> dict:
    if "items" not in r:                      # 예전 형식: 일정 하나
        one = clean_sched(r)
        return {"split": False, "all": one, "items": {i: dict(one) for i in rd.ITEMS}}
    allv = clean_sched(r.get("all", {}))
    return {"split": bool(r.get("split")), "all": allv,
            "items": {i: clean_sched(r["items"].get(i) or r["items"].get(rd.LEGACY_ITEM.get(i, "")) or allv)
                      for i in rd.ITEMS}}


def clean_custom(c: dict) -> dict:
    return {"recycle": clean_recycle(c.get("recycle", {})),
            "general": clean_sched(c.get("general", {})), "food": clean_sched(c.get("food", {}))}


# ───────── 쓰는 함수 ─────────
def load_settings() -> dict:
    """저장된 설정. 아직 없으면 빈 dict."""
    s = _read()
    if s.get("custom"):
        s["custom"] = clean_custom(s["custom"])
    return s


def save_settings(gu: str, dong: str, home: str, apt_id: str | None, custom: dict) -> dict:
    data = {"gu": gu, "dong": dong, "home": home, "apt_id": apt_id if home == "아파트" else None,
            "custom": clean_custom(custom)}
    _write(data)
    return data


def clear_settings() -> None:
    SETTINGS_FILE.unlink(missing_ok=True)


def is_set() -> bool:
    return bool(_read().get("dong"))


def region_label() -> str:
    s = _read()
    return f"{s['gu']} {s['dong']}" if s.get("dong") else "지역 설정"


def default_for(home: str, apt_id: str | None) -> dict:
    """집 형태에 맞는 기본 일정 (아파트=단지 데이터, 빌라·주택=구청 안내)."""
    apt = rd.get_apt(apt_id) if home == "아파트" else None
    return clean_custom(apt if apt else rd.HOUSE)


def window_text(c: dict) -> str:
    """'18:00~24:00', '상시', '08:00~다음 날 09:00' 같은 짧은 글자."""
    if c.get("always"):
        return "상시"
    return f"{c['start']}~다음 날 {c['end']}" if c.get("next_day") else f"{c['start']}~{c['end']}"


def describe(c: dict) -> str:
    """'수 08:00 → 목 09:00', '월·목 18:00~24:00', '24시간 상시' 처럼 사람이 읽는 글자."""
    if c.get("always"):
        return "24시간 상시"
    days = c.get("days", [])
    if not days:
        return "요일을 정해 주세요"
    if c.get("next_day"):
        parts = [f"{d} {c['start']} → {rd.DAYS[(rd.DAYS.index(d) + 1) % 7]} {c['end']}" for d in days]
        return ", ".join(parts)
    return f"{'·'.join(days)} {c['start']}~{c['end']}"


def summary_lines(custom: dict) -> list[tuple[str, str]]:
    """'나의 분리배출 기준' 카드에 쓸 (이름, 내용) 목록. 같은 일정인 분리수거 품목은 한 줄로 묶어요."""
    rec = custom["recycle"]
    lines: list[tuple[str, str]] = []
    if rec["split"]:
        groups: dict[str, list[str]] = {}
        for i in rd.ITEMS:
            groups.setdefault(describe(rec["items"][i]), []).append(rd.short(i))
        for text, names in groups.items():
            lines.append((f"분리수거 · {'·'.join(names)}", text))
    else:
        lines.append(("분리수거", describe(rec["all"])))
    lines.append(("종량제", describe(custom["general"])))
    lines.append(("음식물", describe(custom["food"])))
    return lines


def place_label(s: dict) -> str:
    """'관악구 낙성대동 · 낙성대별빛파크' 또는 '관악구 봉천동 · 빌라·주택'."""
    apt = rd.get_apt(s.get("apt_id"))
    return f"{s['gu']} {s['dong']} · {apt['name'] if apt else '빌라·주택'}"


def _put(week: dict, day: str, key: str, text: str):
    week[day][key] = text if not week[day][key] else f"{week[day][key]} · {text}"


def _apply(week: dict, key: str, c: dict) -> None:
    if c["always"]:
        for d in rd.DAYS:
            week[d][key] = "상시"
        return
    for d in c["days"]:
        _put(week, d, key, f"{c['start']}~" if c["next_day"] else f"{c['start']}~{c['end']}")
        if c["next_day"]:
            _put(week, rd.DAYS[(rd.DAYS.index(d) + 1) % 7], key, f"~{c['end']}(마감)")


def get_schedule() -> dict | None:
    """요일표용 일정. 설정이 없으면 None."""
    s = load_settings()
    if not s.get("dong"):
        return None
    custom = s.get("custom") or default_for(s.get("home", "빌라·주택"), s.get("apt_id"))
    week = {d: {"recycle": None, "general": None, "food": None, "recycle_items": {}} for d in rd.DAYS}
    _apply(week, "general", custom["general"])
    _apply(week, "food", custom["food"])
    rec = custom["recycle"]
    items = rec["items"] if rec["split"] else {i: rec["all"] for i in rd.ITEMS}
    per_item = {i: {d: {"x": None} for d in rd.DAYS} for i in rd.ITEMS}
    for i, c in items.items():
        tmp = {d: {"x": None} for d in rd.DAYS}
        _apply(tmp, "x", c)
        for d in rd.DAYS:
            week[d]["recycle_items"][i] = tmp[d]["x"]
            per_item[i][d] = tmp[d]["x"]
    for d in rd.DAYS:                             # 같은 시간인 품목끼리 묶어서 한 줄로
        groups: dict[str, list[str]] = {}
        for i in rd.ITEMS:
            t = week[d]["recycle_items"][i]
            if t:
                groups.setdefault(t, []).append(rd.short(i))
        covers_all = len(groups) == 1 and sum(len(v) for v in groups.values()) == len(rd.ITEMS)
        if not groups:
            week[d]["recycle"] = None
        elif covers_all or not rec["split"]:
            week[d]["recycle"] = next(iter(groups))
        else:
            week[d]["recycle"] = " / ".join(f"{'·'.join(v)} {t}" for t, v in groups.items())
    apt = rd.get_apt(s.get("apt_id"))
    place = apt["name"] if apt else "빌라·주택"
    notes = [apt["note"]] if apt and apt.get("note") else (rd.HOUSE_NOTES if not apt else [])
    return {"region": f"{s['gu']} {s['dong']} · {place}", "home": s.get("home"), "week": week, "notes": notes}
