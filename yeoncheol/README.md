# CleanB 통합 실행 및 스캔 테스트

## 실행

`C:\workspace\cleanB` 폴더에서 아래 명령을 실행합니다.

```powershell
python -m pip install -r .\yeoncheol\requirements-scan.txt
python -m streamlit run scan_app.py
```

루트의 `scan_app.py`가 `inhae`의 UI·홈·도감·설정 화면, `seunga`의 퀴즈 화면·문항 데이터, `yeoncheol`의 스캔 화면을 각 폴더에서 불러옵니다. 하단 메뉴는 기존처럼 `검색`·`스캔`·`도감`·`퀴즈` 네 개이고, `스캔` 화면 안에서 `사진` 또는 `LIVE` 방식을 선택합니다. 팀별 화면과 데이터 파일은 복사하지 않습니다. 로그인한 이름은 퀴즈 기록 ID로 사용되고, 둘러보기 사용자는 퀴즈 화면의 테스트 ID 입력을 사용할 수 있습니다. 루트 `.streamlit/config.toml`은 인혜 공통 UI 테마를 적용합니다.

## 가중치 전 테스트 스캔

스캔 탭에서 사진을 촬영하거나 파일을 선택한 뒤 예시를 고르고 **테스트 스캔 실행**을 누르면 결과 화면과 도감 저장 흐름을 시험할 수 있습니다. 지금은 예시 결과를 표시하는 시뮬레이션이며, 사진을 분석하지 않습니다.

## 학습 모델 연결

스캔 안의 `LIVE` 방식은 `yeoncheol/scan/live_page.py`에서 WebRTC 카메라 프레임을 처리합니다. Ultralytics YOLO `.pt` 가중치가 `yeoncheol/models/`에 있으면 프레임마다 추론하고 탐지 상자를 표시합니다. 가중치가 없을 때는 라이브 미리보기만 동작합니다. YOLO 추론 패키지는 용량이 커서 가중치를 받을 때 별도로 설치합니다.

```powershell
python -m pip install -r .\yeoncheol\requirements-model.txt
```

현재 LIVE 추론은 Ultralytics 호환 YOLO `.pt` 가중치를 전제로 합니다. 다른 모델 형식이라면 전달받은 모델 아키텍처와 추론 코드에 맞춰 프레임 콜백을 조정해야 합니다. 사진 입력과 LIVE는 각각 `yeoncheol/scan/page.py`, `yeoncheol/scan/live_page.py`에서 관리합니다.
