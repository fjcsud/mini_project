"""CleanB 통합 앱 실행 진입점.

설치: 프로젝트 루트에서 python -m pip install -r requirements.txt
실행: 프로젝트 루트에서 python -m streamlit run scan_app.py
"""
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
IH_ROOT = ROOT / "ih"
QUIZ_ROOT = ROOT / "sa"
SCAN_ROOT = ROOT / "yc"

# 팀별 구현 파일을 복사하지 않고 각 폴더에서 직접 불러옵니다.
for project_root in (SCAN_ROOT, QUIZ_ROOT, IH_ROOT, ROOT):
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))

import ui
from dex_view import render_dex
from home_view import header_with_home, render_home, render_login
from quiz_page import render_quiz
from scan.page import render_scan
from settings_store import region_label
from settings_view import render_settings

ui.setup()

if "user" not in st.session_state:
    render_login()
    st.stop()

view = st.session_state.get("view")

if view is None:
    render_home()
    st.stop()

if view == "설정":
    render_settings()
    st.stop()

header_with_home(region_label())
tab = ui.tabbar()

if tab == "스캔":
    render_scan()
elif tab == "도감":
    render_dex()
elif tab == "퀴즈":
    user_id = st.session_state.get("user") or None
    render_quiz(user_id=user_id, guest=user_id is None)
else:
    ui.title("검색", "검색 기능은 아직 연결되지 않았어요.")
    ui.hint("이름 검색은 준비 중이에요", "현재는 스캔 탭에서 기능 연결 상태를 확인할 수 있어요.",
            button="스캔하러 가기", on_click=ui.go_tab, args=("스캔",), key="search_todo")
