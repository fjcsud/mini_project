"""스캔 화면 진입점과 가중치 도착 전 UI 테스트 화면."""
import streamlit as st

from dex_store import make_item
from dex_view import save_button
from scan.live_page import render_live
import ui

SAMPLES = {
    "배달 플라스틱 용기 (자세히)": {
        "name": "배달 플라스틱 용기",
        "material": "플라스틱",
        "verdict": "check",
        "rule_id": "delivery_plastic",
        "contamination": "잔여물 있음",
        "state": "빨간 양념이 조금 남아 있음",
        "mode": "자세히",
        "guide": "헹궈서 깨끗해지면 플라스틱, 안 지워지면 종량제",
        "source": "서울시 분리배출 가이드(2025.8)",
    },
    "영수증 (자세히)": {
        "name": "영수증(감열지)",
        "material": "종이",
        "verdict": "no",
        "rule_id": "receipt",
        "mode": "자세히",
        "guide": "종량제봉투(일반쓰레기). 감열지는 종이로 재활용 안 돼요.",
        "source": "서울시 분리배출 가이드(2025.8)",
    },
    "페트병 (간단)": {
        "name": "투명 페트병",
        "material": "플라스틱",
        "verdict": "ok",
        "mode": "간단",
        "confidence": 0.94,
        "guide": "라벨 떼고 찌그러뜨려 투명 페트병 칸으로",
    },
}


def render_scan() -> None:
    ui.title("무엇을 버릴까요?", "사진 촬영 또는 LIVE 중 원하는 스캔 방식을 선택해요.")
    mode = st.segmented_control(
        "스캔 방식",
        ["사진", "LIVE"],
        default="사진",
        required=True,
        label_visibility="collapsed",
        width="stretch",
        key="scan_mode",
    )
    if mode == "LIVE":
        render_live()
        return

    _render_photo_scan()


def _render_photo_scan() -> None:
    st.info("테스트 모드: 선택한 예시 결과를 보여줍니다. 사진을 실제로 분석하지는 않습니다.")

    photo = st.camera_input("테스트 사진 촬영 (선택)", key="scan_demo_camera")
    uploaded = st.file_uploader(
        "또는 사진 파일 선택",
        type=["jpg", "jpeg", "png"],
        key="scan_demo_upload",
    )
    if uploaded is not None:
        photo = uploaded

    selected = st.selectbox("테스트할 예시", list(SAMPLES), key="scan_demo_sample")
    if st.button("테스트 스캔 실행", type="primary", key="scan_demo_run"):
        st.session_state["scan_demo_result"] = selected

    result_name = st.session_state.get("scan_demo_result")
    if result_name not in SAMPLES:
        ui.hint("사진 판정 흐름을 시험해 보세요", "예시를 선택하고 ‘테스트 스캔 실행’을 누르세요.",
                key="scan_demo_hint")
        return

    result = SAMPLES[result_name]
    with st.container(border=True):
        if photo is not None:
            st.image(photo, caption="테스트 사진", width=240)
        ui.verdict(result["verdict"])
        st.subheader(result["name"])
        st.write(result["guide"])
        if result.get("state"):
            st.caption(f"예시 상태: {result['state']}")
        if result.get("source"):
            st.caption(f"참고: {result['source']}")
        if result.get("confidence") is not None:
            st.caption(f"예시 신뢰도: {result['confidence']:.0%}")

    st.caption("이 결과는 미리 지정한 테스트 예시이며 AI 판정 결과가 아닙니다.")
    save_button(make_item(**result, image=photo), key="scan_demo_save")
