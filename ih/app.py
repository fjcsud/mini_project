"""UI 시안 2 실행 파일: 로그인 → 홈 → (검색·스캔·도감·퀴즈 / 주소 설정)
실행: streamlit run app.py
기존 시안(dic_mini의 app.py)과 다른 점은 이 파일 + home_view.py 두 개뿐이에요.
도감·설정 화면 코드(dex_*, settings_*, region_data, ui.py)는 그대로 복사해서 써요.
"""
import streamlit as st

import ui
from dex_store import make_item
from dex_view import render_dex, save_button
from home_view import header_with_home, render_home, render_login
from settings_store import region_label
from settings_view import render_settings

ui.setup()

# 1) 로그인 전 → 로그인 화면
if "user" not in st.session_state:
    render_login()
    st.stop()

view = st.session_state.get("view")

# 2) 홈 (view=None)
if view is None:
    render_home()
    st.stop()

# 3) 주소 설정 ('돌아가기'를 누르면 홈으로)
if view == "설정":
    render_settings()
    st.stop()

# 4) 탭 화면: 상단바에 홈 버튼 + 하단 탭 4개
header_with_home(region_label())
tab = ui.tabbar()

# 스캔 팀원이 만들 결과를 흉내 낸 예시 (기존 테스트 앱과 같음)
SAMPLES = {
    "배달 플라스틱 용기 (자세히)": dict(
        name="배달 플라스틱 용기", material="플라스틱", verdict="check", rule_id="delivery_plastic",
        contamination="잔여물 있음", state="빨간 양념이 조금 남아 있음", mode="자세히",
        guide="헹궈서 깨끗해지면 플라스틱, 안 지워지면 종량제",
        source="서울시 분리배출 가이드(2025.8)"),
    "영수증 (자세히)": dict(
        name="영수증(감열지)", material="종이", verdict="no", rule_id="receipt", mode="자세히",
        guide="종량제봉투(일반쓰레기). 감열지는 종이로 재활용 안 돼요.",
        source="서울시 분리배출 가이드(2025.8)"),
    "페트병 (간단)": dict(
        name="투명 페트병", material="플라스틱", verdict="ok", mode="간단", confidence=0.94,
        guide="라벨 떼고 찌그러뜨려 투명 페트병 칸으로"),
}

if tab == "스캔":
    ui.title("무엇을 버릴까요?", "테스트용: 예시 결과를 골라서 저장해 봐요")
    pick = st.selectbox("예시 결과", list(SAMPLES), key="sample")
    photo = st.file_uploader("사진 (선택, 썸네일 테스트)", type=["jpg", "jpeg", "png"], key="photo")
    s = SAMPLES[pick]
    with st.container(border=True):
        ui.verdict(s["verdict"])
        st.markdown(f"### {s['name']}")
        st.write(s["guide"])
    save_button(make_item(**s, image=photo))
elif tab == "도감":
    render_dex()
else:
    ui.title(tab, "다른 팀원 담당 화면이에요")
