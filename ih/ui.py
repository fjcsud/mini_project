"""공통 UI 부품 (도감 담당 인혜가 먼저 만든 기준판)
모든 화면은 아래 함수만 불러서 쓰기. 화면 파일 안에서 색 코드·CSS를 새로 만들지 않기.
색·글꼴·둥글기는 .streamlit/config.toml 한 곳에서만 바꿔요.

──────────────── 사용법 ────────────────
    import ui
    ui.setup()                         # app.py 맨 위에서 한 번 (페이지 설정)
    tab = ui.tabbar()                  # 하단 탭 검색·스캔·도감·퀴즈. 반환값: 지금 탭 이름
    ui.title("무엇을 버릴까요?", "사진 한 장이면 자세히 알려드려요.")   # 화면 제목 + 회색 설명
    ui.verdict("no")                   # 판정 배지: ok 재활용 / check 조건부 / no 종량제 / food 음식물쓰레기 / ask 구청 확인
    ui.hint("아직 저장한 물건이 없어요", "설명 한 줄", button="스캔하러 가기", on_click=ui.go_tab, args=("스캔",))
    ui.go_tab("스캔")                  # 버튼의 on_click에 넣으면 그 탭으로 이동 (하단 탭 key는 "tab")
    ui.go_view("설정")                 # 탭이 아닌 화면(설정)으로 이동, ui.go_view(None)이면 돌아가기
───────────────────────────────────────
"""
from __future__ import annotations

import streamlit as st

# 하단 탭: 검색 · 스캔 · 도감 · 퀴즈 (순서 고정, 12/7 결정)
TABS = {"검색": ":material/search: 검색", "스캔": ":material/photo_camera: 스캔",
        "도감": ":material/menu_book: 도감", "퀴즈": ":material/quiz: 퀴즈"}
TAB_KEY = "tab"

# 판정 5단계: 색 + 기호 + 말 (항상 같이). 색은 config.toml의 판정 색을 써요.
VERDICT = {"ok": ("green", ":material/radio_button_unchecked:", "재활용"),
           "check": ("orange", ":material/change_history:", "조건부 재활용"),
           "no": ("red", ":material/delete:", "종량제"),        # X 대신 휴지통: X는 '안 된다'로 읽혀서
           "food": ("yellow", ":material/restaurant:", "음식물쓰레기"),
           "ask": ("violet", ":material/help:", "구청 확인 필요")}


def setup():
    st.set_page_config(page_title="CleanB", page_icon=":material/recycling:", layout="centered")


def tabbar(default: str = "스캔") -> str:
    with st.bottom:
        return st.segmented_control("메뉴", list(TABS), format_func=TABS.get, default=default,
                                    required=True, label_visibility="collapsed", width="stretch",
                                    key=TAB_KEY)


def go_tab(name: str):
    """버튼 on_click에 넣어서 다른 탭으로 이동."""
    st.session_state[TAB_KEY] = name


def title(text: str, sub: str = ""):
    st.markdown(f"## {text}")
    if sub:
        st.caption(sub)


def verdict(kind: str, label: str | None = None, width="content"):
    color, icon, text = VERDICT.get(kind, VERDICT["ask"])
    st.badge(label or text, icon=icon, color=color, width=width)


def hint(head: str, body: str = "", button: str | None = None, on_click=None, args=(), key: str = "hint"):
    """안내 카드(빈 화면, 도움말). button을 주면 아래에 큰 버튼도 붙어요."""
    with st.container(key=f"{key}_box", border=True):
        st.markdown(f"**{head}**")
        if body:
            st.caption(body)
        if button:
            st.button(button, on_click=on_click, args=args, width="stretch", key=f"{key}_btn")


def go_view(name: str | None):
    """탭이 아닌 화면(설정 등)으로 이동. None이면 원래 탭 화면으로 돌아가요."""
    st.session_state["view"] = name


def header(region: str, on_region=None, args=()):
    """상단바: 앱 이름 + 지역 칩. 지역 칩을 누르면 on_region이 불려요 (예: ui.go_view, args=("설정",))."""
    with st.container(horizontal=True, vertical_alignment="center"):
        st.markdown(":material/eco: **CleanB**")
        st.space("stretch")
        st.button(region, key="ui_region", on_click=on_region, args=args)
