"""실시간 카메라 화면과 Ultralytics YOLO 프레임 추론."""
from pathlib import Path
from threading import Lock

import streamlit as st

import ui

MODEL_DIR = Path(__file__).resolve().parents[1] / "models"
INFERENCE_LOCK = Lock()


@st.cache_resource(show_spinner="YOLO 가중치를 불러오는 중...")
def _load_model(weights_path: str):
    from ultralytics import YOLO

    return YOLO(weights_path)


def render_live() -> None:
    ui.title("LIVE", "카메라 화면에서 실시간으로 물체를 탐지해요.")

    try:
        import av
        from streamlit_webrtc import VideoProcessorBase, WebRtcMode, webrtc_streamer
    except ModuleNotFoundError as exc:
        st.error(f"실시간 영상 패키지를 찾을 수 없습니다: {exc}. requirements-scan.txt를 설치해 주세요.")
        return

    weights = sorted(MODEL_DIR.glob("*.pt"))
    model = None
    if weights:
        selected_weight = st.selectbox(
            "YOLO 가중치",
            weights,
            format_func=lambda path: path.name,
            key="live_weights",
        )
        try:
            model = _load_model(str(selected_weight))
        except ModuleNotFoundError as exc:
            st.error(f"YOLO 추론 패키지가 없습니다: {exc}. requirements-model.txt를 설치해 주세요.")
            return
        st.caption(f"실시간 탐지 모델: {selected_weight.name}")
    else:
        st.warning("가중치 파일이 없어 현재는 카메라 미리보기만 가능합니다. .pt 파일을 yeoncheol/models/에 넣으면 탐지가 활성화됩니다.")

    class LiveVideoProcessor(VideoProcessorBase):
        def recv(self, frame):
            image = frame.to_ndarray(format="bgr24")
            if model is not None:
                with INFERENCE_LOCK:
                    prediction = model.predict(image, imgsz=640, verbose=False)[0]
                image = prediction.plot()
            return av.VideoFrame.from_ndarray(image, format="bgr24")

    st.caption("브라우저에서 카메라 사용을 허용한 뒤 LIVE를 시작하세요.")
    webrtc_streamer(
        key="cleanb-live-camera",
        mode=WebRtcMode.SENDRECV,
        video_processor_factory=LiveVideoProcessor,
        media_stream_constraints={"video": True, "audio": False},
        async_processing=True,
    )
