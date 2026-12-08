# CleanB: 로그인 → 홈 → 기능 4개 (팀 공유용)

분리수거 도우미 CleanB의 공통 화면 틀이에요. 각자 만든 기능(검색·스캔·퀴즈)을 이 틀에 붙이면 돼요.
도감·주소 설정은 이미 들어 있어요.

## 실행
    conda activate mini
    pip install -r requirements.txt
    streamlit run app.py

## 흐름
1. 로그인: 이름만 입력하는 테스트용 로그인 (진짜 로그인·DB는 후순위). '로그인 없이 둘러보기'도 있어요.
2. 홈 (시안 B 확정): 인사 + 캐릭터, 기능 카드 4개(검색·스캔·도감·퀴즈, 카드 전체가 버튼), 아래에 주소 카드(오늘 배출 요일·시간, '주소 설정')
3. 기능 화면: 하단 탭 4개(검색·스캔·도감·퀴즈), 왼쪽 위 '< 홈' 버튼으로 홈 복귀, 오른쪽 위 지역 칩 → 주소 설정

## 파일
- `app.py`: 화면 이동(로그인 → 홈 → 탭/설정)
- `home_view.py`: 로그인, 홈, 탭 화면 상단바
- `ui.py`: 공통 부품 (하단 탭바, 제목, 판정 배지 ok/check/no/food/ask, 안내 문구, go_tab/go_view)
- `dex_store.py`, `dex_view.py`: 도감 (저장은 data/dex.json + data/thumbs/)
- `settings_store.py`, `settings_view.py`, `region_data.py`, `region_data/apartments.json`: 주소·배출 요일 설정
- `assets/mascot_*.gif`: 인사하는 캐릭터
- `.streamlit/config.toml`: 공통 테마(색·글꼴)

## 내 기능 붙이는 법
- `app.py`의 탭 분기에서 내 탭 이름(검색/스캔/퀴즈)일 때 내 화면 함수를 부르면 돼요.
- 다른 탭으로 보내기: `ui.go_tab("도감")`, 설정으로 보내기: `ui.go_view("설정")`, 홈으로: `ui.go_view(None)`
- 스캔 결과 도감 저장: `from dex_view import save_button` → `save_button(make_item(...))` (검색 결과는 도감에 저장 안 함)
- 화면 이동은 `st.session_state["view"]`: None=홈, "탭"=하단 탭 화면, "설정"=주소 설정

## 주의
- 위젯 key에 한글을 쓰면 CSS 클래스(st-key-…)가 깨져요. key는 영어로.
- 다른 파일만 고쳤을 때 F5로 안 바뀌면 Ctrl+C로 끄고 다시 `streamlit run app.py`.
- data/dex.json 하나를 모든 사용자가 같이 써요 (배포할 때 사용자별로 나눠야 함).
