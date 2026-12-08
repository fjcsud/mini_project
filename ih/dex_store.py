"""도감 저장소 (담당: 인혜)
화면 코드 없이 '저장/불러오기/삭제'만 하는 파일이에요.
지금은 로컬 JSON 파일(data/dex.json)에 저장하고, 나중에 DB로 바꿀 땐
아래 _read_all() / _write_all() 두 함수만 고치면 돼요. 나머지 코드는 그대로.

──────────────── 팀원용 사용법 (스캔 화면 전용: 간단/자세히 결과에서만 호출. 검색 결과는 저장 안 함) ────────────────
    from dex_store import make_item
    from dex_view import save_button

    item = make_item(
        name="배달 플라스틱 용기",          # 필수: 화면에 보일 이름
        material="플라스틱",               # 재질 (플라스틱/종이/비닐/유리/캔/스티로폼/기타)
        verdict="check",                   # ok=재활용, check=조건부, no=종량제, food=음식물쓰레기, ask=구청 확인
        guide="헹궈서 플라스틱으로 배출",   # 배출 가이드 한두 문장
        contamination="잔여물 있음",        # 깨끗함/착색만/잔여물 있음/판단 어려움 (없으면 생략)
        state="양념이 조금 남아 있음",       # AI가 본 상태 한 문장 (선택)
        rule_id="delivery_plastic",        # rules.json의 id (있으면 중복 판단이 정확해져요)
        mode="자세히",                      # 간단 / 자세히 (둘 중 하나)
        confidence=0.94,                   # 0~1 (간단 모드 정확도, 선택)
        image=photo,                       # st.camera_input/st.file_uploader 결과 또는 bytes (선택)
    )
    save_button(item)    # "도감에 저장" 버튼 + 저장되면 토스트. 이거 한 줄이면 끝!

    # 버튼 없이 바로 저장하고 싶으면:
    from dex_store import save_to_dex
    status, saved = save_to_dex(item)   # status = "new"(새로 저장) / "updated"(이미 있어서 덮어씀)
─────────────────────────────────────────────────────────────
"""
from __future__ import annotations

import io
import json
import uuid
from datetime import datetime
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
DEX_FILE = DATA_DIR / "dex.json"
THUMB_DIR = DATA_DIR / "thumbs"
THUMB_SIZE = 240  # 썸네일 긴 변(px)

VERDICTS = ("ok", "check", "no", "food", "ask")  # food = 음식물쓰레기
MODES = ("간단", "자세히")  # 도감 저장은 스캔에서만 (검색은 저장 안 함, 12/7 결정)
CONTAMINATIONS = ("깨끗함", "착색만", "잔여물 있음", "판단 어려움")


# ───────── 저장 방식 (DB로 바꿀 땐 여기 두 함수만) ─────────
def _read_all() -> list[dict]:
    if not DEX_FILE.exists():
        return []
    try:
        return json.loads(DEX_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []  # 파일이 깨졌으면 빈 도감으로 시작


def _write_all(items: list[dict]) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    tmp = DEX_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(DEX_FILE)  # 쓰다가 꺼져도 파일이 안 깨지게


# ───────── 팀원이 쓰는 함수 ─────────
def make_item(name: str, material: str = "기타", verdict: str = "ask", guide: str = "",
              contamination: str | None = None, state: str = "", rule_id: str | None = None,
              mode: str = "자세히", confidence: float | None = None, note: str = "",
              source: str = "", image=None) -> dict:
    """스캔 결과를 도감 항목(dict) 모양으로 맞춰 줘요. 저장은 아직 안 해요."""
    if not name:
        raise ValueError("name(물건 이름)은 꼭 있어야 해요")
    if verdict not in VERDICTS:
        raise ValueError(f"verdict는 {VERDICTS} 중 하나예요")
    if mode not in MODES:
        raise ValueError(f"mode는 {MODES} 중 하나예요 (검색 결과는 도감에 저장 안 해요)")
    if contamination and contamination not in CONTAMINATIONS:
        raise ValueError(f"contamination은 {CONTAMINATIONS} 중 하나예요")
    return {
        "name": name.strip(),
        "material": material or "기타",
        "verdict": verdict,
        "guide": guide.strip(),
        "contamination": contamination,
        "state": state.strip(),
        "rule_id": rule_id,
        "mode": mode,
        "confidence": confidence,
        "note": note.strip(),
        "source": source.strip(),
        "_image": _to_bytes(image),  # 저장할 때 썸네일 파일로 바뀌고 dict에선 빠져요
    }


def item_key(item: dict) -> str:
    """중복 판단 기준: 같은 물건(rule_id 또는 이름) + 같은 오염 상태면 같은 항목."""
    base = item.get("rule_id") or item["name"].replace(" ", "")
    return f"{base}|{item.get('contamination') or '-'}"


def save_to_dex(item: dict) -> tuple[str, dict]:
    """도감에 저장. 이미 같은 항목이 있으면 새 결과로 덮어쓰고 맨 위로 올려요.
    반환: ("new" 또는 "updated", 저장된 항목)"""
    item = dict(item)
    image = item.pop("_image", None)
    items = _read_all()
    key = item_key(item)
    old = next((x for x in items if x.get("key") == key), None)

    item["key"] = key
    item["id"] = old["id"] if old else uuid.uuid4().hex[:12]
    item["favorite"] = bool((old or {}).get("favorite"))       # 즐겨찾기는 다시 저장해도 유지
    if old and old.get("renamed"):                              # 직접 고친 이름도 유지
        item["name"], item["renamed"] = old["name"], True
    item["saved_at"] = datetime.now().isoformat(timespec="seconds")
    item["thumb"] = (_save_thumb(item["id"], image) if image
                     else (old or {}).get("thumb"))  # 새 사진 없으면 예전 사진 유지

    items = [x for x in items if x.get("key") != key]
    items.insert(0, item)  # 최신이 맨 위
    _write_all(items)
    return ("updated" if old else "new"), item


def load_dex(sort: str = "최신순") -> list[dict]:
    """저장한 항목 전부. 즐겨찾기가 항상 맨 위.
    sort: "최신순"(기본) / "오래된순" / "이름순" """
    items = _read_all()
    if sort == "이름순":
        items.sort(key=lambda x: x["name"])
    else:
        items.sort(key=lambda x: x.get("saved_at", ""), reverse=(sort != "오래된순"))
    items.sort(key=lambda x: not x.get("favorite"))   # 정렬 유지한 채 즐겨찾기만 위로
    return items


def rename_item(item_id: str, new_name: str) -> bool:
    """도감에서 이름 바꾸기. 비어 있으면 안 바꿔요. 다시 저장해도 바꾼 이름이 유지돼요."""
    new_name = (new_name or "").strip()[:30]
    if not new_name:
        return False
    return _update(item_id, name=new_name, renamed=True)


def set_favorite(item_id: str, value: bool) -> bool:
    """즐겨찾기 켜기/끄기. 즐겨찾기는 목록 맨 위에 고정돼요."""
    return _update(item_id, favorite=bool(value))


def _update(item_id: str, **fields) -> bool:
    items = _read_all()
    for x in items:
        if x["id"] == item_id:
            x.update(fields)
            _write_all(items)
            return True
    return False


def get_item(item_id: str) -> dict | None:
    return next((x for x in _read_all() if x["id"] == item_id), None)


def is_saved(item: dict) -> bool:
    """이미 도감에 있는지 (저장 버튼을 '저장됨'으로 바꿀 때)."""
    key = item_key(item)
    return any(x.get("key") == key for x in _read_all())


def delete_from_dex(item_id: str) -> bool:
    items = _read_all()
    left = [x for x in items if x["id"] != item_id]
    if len(left) == len(items):
        return False
    _write_all(left)
    (THUMB_DIR / f"{item_id}.jpg").unlink(missing_ok=True)
    return True


def clear_dex() -> None:
    _write_all([])
    for f in THUMB_DIR.glob("*.jpg"):
        f.unlink()


# ───────── 내부 도우미 ─────────
def _to_bytes(image) -> bytes | None:
    if image is None:
        return None
    if isinstance(image, (bytes, bytearray)):
        return bytes(image)
    if hasattr(image, "getvalue"):          # st.camera_input / st.file_uploader 결과
        return image.getvalue()
    if isinstance(image, (str, Path)):      # 파일 경로
        return Path(image).read_bytes()
    if hasattr(image, "save"):              # PIL 이미지
        buf = io.BytesIO()
        image.convert("RGB").save(buf, "JPEG")
        return buf.getvalue()
    raise TypeError("image는 bytes, 파일 경로, PIL 이미지, 업로드 파일 중 하나여야 해요")


def _save_thumb(item_id: str, data: bytes) -> str | None:
    try:
        from PIL import Image, ImageOps
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
        img.thumbnail((THUMB_SIZE, THUMB_SIZE))
        THUMB_DIR.mkdir(parents=True, exist_ok=True)
        path = THUMB_DIR / f"{item_id}.jpg"
        img.save(path, "JPEG", quality=85)
        return str(path.relative_to(Path(__file__).parent)).replace("\\", "/")
    except Exception:
        return None  # 사진이 이상해도 저장 자체는 되게
