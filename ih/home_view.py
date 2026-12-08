"""로그인 화면 + 홈 화면 (홈은 시안 B: 카드 전체가 버튼)
- 로그인: 지금은 이름만 받는 가짜 로그인 (진짜 로그인·DB는 후순위)
- 홈: 주소(지역) 카드 + 기능 4개(검색·스캔·도감·퀴즈) 바로가기
화면 이동은 session_state["view"]로 해요.
    view = None   → 홈
    view = "탭"   → 하단 탭 화면(검색·스캔·도감·퀴즈)
    view = "설정" → 내 지역 설정 (설정의 '돌아가기'는 view=None이라 홈으로 와요)
"""
from __future__ import annotations

import base64
import html
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st

import ui
from dex_store import load_dex
from region_data import DAYS
from settings_store import get_schedule

FEATURES = [  # (탭 이름, 키, 아이콘, 한 줄 설명)  키는 영어로 (위젯 key에 한글을 쓰면 CSS 클래스가 깨져요)
    ("검색", "search", ":material/search:", "이름으로 찾기"),
    ("스캔", "scan", ":material/photo_camera:", "사진으로 확인"),
    ("도감", "dex", ":material/menu_book:", "저장한 물건"),
    ("퀴즈", "quiz", ":material/quiz:", "오늘의 O/X"),
]


# 인사하는 도트 마스코트 (PixelLab v4). "loop" = 손만 계속 흔들기, "raise" = 손 들고 3번 흔든 뒤 내리기
MASCOT = "raise"
ASSETS = Path(__file__).parent / "assets"


def mascot(width: int = 168, align: str = "center", file: str | None = None):
    """84px 원본이라 84·168·252처럼 정수배로만 키워요 (도트가 번지지 않게). file="idle"이면 서 있는 버전."""
    data = base64.b64encode((ASSETS / f"mascot_{file or MASCOT}.gif").read_bytes()).decode()
    st.markdown(f'<div style="text-align:{align}"><img src="data:image/gif;base64,{data}" alt="손 흔드는 마스코트" '
                f'style="width:{width}px;height:{width}px;image-rendering:pixelated;object-fit:fill"></div>', unsafe_allow_html=True)


def greet(text: str, width: int = 84):
    """인사 글자 + 캐릭터를 한 줄에 딱 붙여서 (제목 옆 링크 아이콘도 안 생겨요)."""
    data = base64.b64encode((ASSETS / f"mascot_{MASCOT}.gif").read_bytes()).decode()
    st.markdown(
        f'<div style="display:flex;align-items:center;flex-wrap:wrap;gap:4px">'
        f'<span style="font-size:2.25rem;font-weight:700;line-height:1.2">{html.escape(text)}</span>'
        f'<img src="data:image/gif;base64,{data}" alt="손 흔드는 마스코트" '
        f'style="width:{width}px;height:{width}px;image-rendering:pixelated;object-fit:fill"></div>', unsafe_allow_html=True)


def open_tab(name: str):
    """홈 바로가기 → 그 탭 화면으로."""
    st.session_state["view"] = "탭"
    ui.go_tab(name)


def go_home():
    st.session_state["view"] = None


def _login(name: str):
    st.session_state["user"] = name.strip()          # 빈 문자열 = 둘러보기
    st.session_state["view"] = None   # 로그인하면 항상 홈 (주소가 없으면 홈 카드에서 '주소 설정하러 가기')


def logout():
    for k in ("user", "view", ui.TAB_KEY):
        st.session_state.pop(k, None)


# ───────── 로그인 ─────────
def render_login():
    st.space("large")
    with st.container(horizontal_alignment="center", gap="small"):
        # 로그인: 가만히 서 있는 캐릭터를 CleanB 글자 바로 위에 붙여서
        data = base64.b64encode((ASSETS / "mascot_idle.gif").read_bytes()).decode()
        st.markdown(
            f'<div style="text-align:center;line-height:1">'
            f'<img src="data:image/gif;base64,{data}" alt="CleanB 캐릭터" '
            f'style="width:168px;height:168px;image-rendering:pixelated;object-fit:fill;display:block;margin:0 auto -20px">'
            f'<span style="font-size:2.25rem;font-weight:700">CleanB</span></div>', unsafe_allow_html=True)
        st.caption("헷갈리는 분리수거, 사진 한 장이면 알려드려요.", text_alignment="center")
    st.space("medium")
    with st.container(border=True):
        name = st.text_input("이름", placeholder="이름을 입력해 주세요", key="login_name")
        st.button("시작하기", type="primary", width="stretch", on_click=_login, args=(name,), key="login_go")
        st.button("로그인 없이 둘러보기", type="tertiary", width="stretch", on_click=_login, args=("",),
                  key="login_guest")
    st.caption("테스트용 로그인이에요. 이름만 저장하고 비밀번호는 받지 않아요.", text_alignment="center")


# ───────── 홈 ─────────
def _today_text(sch: dict) -> tuple[str, list[str]]:
    try:                                           # 윈도우에 tzdata가 없으면 컴퓨터 시간으로
        now = datetime.now(ZoneInfo("Asia/Seoul"))
    except Exception:
        now = datetime.now()
    today = DAYS[now.weekday()]
    day = sch["week"][today]
    lines = [f"{label} {day[key]}".replace("~", "\\~") for key, label in
             (("recycle", "분리수거"), ("general", "종량제"), ("food", "음식물")) if day[key]]
    return today, lines


# 홈 기능 카드: 카드처럼 보이는 큰 버튼 (key가 tile_로 시작하는 버튼에만 적용)
TILE_CSS = """<style>
[class*="st-key-tile_"] button{min-height:132px;border-radius:24px;background:#fffdfa}
[class*="st-key-tile_"] button p{font-size:16px;line-height:1.6}
[class*="st-key-tile_"] button strong{font-size:22px}
[class*="st-key-tile_"] button [data-testid="stIconMaterial"]{font-size:26px;vertical-align:-5px}
</style>"""


def _feature_desc(name: str, desc: str, saved: int) -> str:
    return f"저장 {saved}개" if name == "도감" else desc


def _tiles(saved: int):
    """기능 4개: 카드 전체가 버튼 (12/7 시안 B로 확정)"""
    st.html(TILE_CSS)
    for row in (FEATURES[:2], FEATURES[2:]):
        with st.container(horizontal=True, gap="small"):
            for name, key, icon, desc in row:
                with st.container(width="stretch"):          # 두 칸 너비를 똑같이
                    st.button(f"{icon} **{name}**  \n{_feature_desc(name, desc, saved)}",
                              key=f"tile_{key}", width="stretch", on_click=open_tab, args=(name,))


def _address_card():
    """주소 카드 (한 번 설정하면 잘 안 보니까 아래쪽에 작게)"""
    sch = get_schedule()
    with st.container(border=True, gap="xsmall"):
        if sch:
            with st.container(horizontal=True, vertical_alignment="center"):
                st.markdown(f":material/location_on: **{sch['region']}**")
                st.space("stretch")
                st.button("주소 설정", type="tertiary", icon=":material/edit_location:",
                          on_click=ui.go_view, args=("설정",), key="home_addr")
            today, lines = _today_text(sch)
            st.caption(f"오늘({today}) 배출: " + " · ".join(lines) if lines
                       else f"오늘({today})은 배출하는 날이 아니에요.")
        else:
            st.markdown("**주소를 설정해 주세요**")
            st.caption("사는 곳에 맞춰 배출 요일과 시간을 알려드려요.")
            st.button("주소 설정하러 가기", icon=":material/location_on:", width="stretch",
                      on_click=ui.go_view, args=("설정",), key="home_addr")


def render_home():
    with st.container(horizontal=True, vertical_alignment="center"):
        st.markdown(":material/eco: **CleanB**")
        st.space("stretch")
        st.button("로그아웃", type="tertiary", on_click=logout, key="home_logout")
    user = st.session_state.get("user")
    greet(f"안녕하세요, {user}님" if user else "안녕하세요!")     # 인사 글자 바로 옆에 캐릭터
    st.caption("오늘은 무엇을 버릴까요?")

    _tiles(len(load_dex()))                            # ① 기능 4개 (메인)
    st.space("small")
    _address_card()                                    # ② 주소 (아래)


def header_with_home(region: str):
    """탭 화면 상단바: 홈 버튼 + 앱 이름 + 지역 칩."""
    with st.container(horizontal=True, vertical_alignment="center"):
        st.button("홈", icon=":material/chevron_left:", type="secondary", on_click=go_home, key="hdr_home")  # 테두리 있는 '< 홈' 버튼
        st.markdown("**CleanB**")
        st.space("stretch")
        st.button(region, key="ui_region", on_click=ui.go_view, args=("설정",))
