import csv
import json
from pathlib import Path

import streamlit as st
import ui


SEARCH_DATA_DIR = Path(__file__).resolve().parent / "search_data"

# JSON 객체에서 이 키 중 하나가 목록이면 그 목록을 검색 레코드로 사용합니다.
LIST_KEYS = ("items", "data", "records", "products", "results")

# 검색 결과 제목으로 사용할 만한 필드명입니다.
TITLE_KEYS = ("name", "item", "title", "품목명", "이름", "제품명")


def _json_records(value):
    """JSON 데이터를 검색 가능한 레코드 목록으로 바꿉니다."""
    if isinstance(value, list):
        return value

    if isinstance(value, dict):
        for key in LIST_KEYS:
            if isinstance(value.get(key), list):
                return value[key]

        # 한 개의 품목 레코드처럼 보이면 그대로 사용합니다.
        if any(key in value for key in TITLE_KEYS):
            return [value]

        # {"플라스틱": {...}, "종이": {...}} 같은 구조를 레코드 목록으로 바꿉니다.
        return [
            {"name": key, "details": item}
            for key, item in value.items()
        ]

    return [value]


def _load_records():
    """search_data 폴더의 JSON, CSV, TXT 파일을 읽습니다."""
    records = []
    errors = []

    if not SEARCH_DATA_DIR.exists():
        return records, errors

    for path in sorted(SEARCH_DATA_DIR.iterdir()):
        if not path.is_file():
            continue

        try:
            if path.suffix.lower() == ".json":
                data = json.loads(path.read_text(encoding="utf-8-sig"))
                for item in _json_records(data):
                    records.append((path.name, item))

            elif path.suffix.lower() == ".csv":
                with path.open("r", encoding="utf-8-sig", newline="") as file:
                    for row in csv.DictReader(file):
                        records.append((path.name, row))

            elif path.suffix.lower() == ".txt":
                for line in path.read_text(encoding="utf-8-sig").splitlines():
                    line = line.strip()
                    if line:
                        records.append((path.name, line))

        except (OSError, UnicodeError, json.JSONDecodeError, csv.Error) as exc:
            errors.append(f"{path.name}: {exc}")

    return records, errors


def _record_text(record):
    if isinstance(record, str):
        return record

    return json.dumps(record, ensure_ascii=False, indent=2)


def _record_title(record):
    if isinstance(record, dict):
        for key in TITLE_KEYS:
            value = record.get(key)
            if value:
                return str(value)

    if isinstance(record, str):
        return record[:80]

    return "검색 결과"


def render_search():
    ui.title("검색", "품목명이나 설명을 입력해 추가된 데이터에서 찾아보세요.")

    query = st.text_input(
        "검색어",
        placeholder="예: 페트병, 종이, 음식물",
        key="search_query",
    ).strip()

    records, errors = _load_records()

    if errors:
        with st.expander("읽지 못한 데이터 파일"):
            for error in errors:
                st.write(error)

    if not SEARCH_DATA_DIR.exists():
        st.info("프로젝트 루트에 search_data 폴더를 만들고 JSON, CSV 또는 TXT 파일을 추가해 주세요.")
    elif not records:
        st.info("검색할 데이터가 없습니다. search_data 폴더에 JSON, CSV 또는 TXT 파일을 추가해 주세요.")
    elif query:
        # 여러 단어를 입력하면 모든 단어가 들어 있는 레코드만 표시합니다.
        terms = [term.casefold() for term in query.split()]

        matches = []
        for source, record in records:
            text = _record_text(record)
            searchable_text = " ".join(text.casefold().split())

            if all(term in searchable_text for term in terms):
                matches.append((source, record))

        if matches:
            st.success(f"검색 결과 {len(matches)}개")

            for source, record in matches[:30]:
                title = _record_title(record)
                with st.expander(f"{title} · {source}"):
                    st.code(_record_text(record), language="text")

            if len(matches) > 30:
                st.caption("처음 30개 결과만 표시했습니다.")
        else:
            st.info("일치하는 데이터가 없습니다.")
    else:
        st.caption(f"검색 가능한 데이터 {len(records)}개")

    st.button(
        "스캔하러 가기",
        on_click=ui.go_tab,
        args=("스캔",),
        use_container_width=True,
        key="search_go_scan",
    )