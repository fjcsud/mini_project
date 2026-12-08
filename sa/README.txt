OX QUIZ FINAL — Streamlit 1.68.0
Python 3.11 이상 권장. 압축 해제 후 해당 폴더의 터미널에서:
python -m pip install -r requirements.txt
python -m streamlit run app.py
테스트: python -m unittest -v test_quiz

메뉴: 오늘의 퀴즈 / 지난 퀴즈 내역(오답 재도전) / 학습 리포트 / 참여 달력 / 랭킹.
체험 모드에서는 다음 날로 이동할 수 있고 실제 SQLite 기록 및 랭킹과 분리됩니다.
실제 모드는 한국 시간 기준 하루 1회, 2026-12-07 기준 순서대로 출제하며 66일마다 순환합니다.
정답 +2, 오답 -1(최소 0), 연속 3일 +1, 7일 +3(각 연속 구간에서 해당 일수 도달 시 지급).
복습 정답 시 실제 차감된 1P만 문제 ID당 1회 복구. 최초 정답률은 변경하지 않습니다.

팀 통합: quiz_page.py, quiz_logic.py, quiz_data.json을 같은 폴더에 복사.
from quiz_page import render_quiz
render_quiz(user_id=authenticated_user_id)
테스트 ID 입력은 인증이 아닙니다. 실제 배포에서는 반드시 팀의 인증된 ID를 전달하세요.
공통 지갑 API (동일 서버/DB에 모든 모듈 연결):
from quiz_logic import wallet_balance, wallet_event
wallet_balance(user_id)  # 보유 포인트
wallet_event(user_id, 'scan:고유이벤트ID', 1)  # AI 보상
wallet_event(user_id, 'shop:고유주문ID', -20)  # 상품 교환
반환 True=적용/동일 이벤트 재호출, False=잔액 부족 또는 이벤트 충돌. 이벤트 ID는 서버에서 생성.
QUIZ_DB_PATH 환경변수로 공통 SQLite 파일 위치 지정 가능. 기본 quiz_history.db 자동 생성.
팀의 기존 DB/포인트샵/인증 코드를 받지 못해 실제 연결은 미완료. 위 API를 그대로 쓸지 팀 DB로 옮길지 합의 필요.
랭킹은 퀴즈 순증감 기준이며 AI 보상 및 상품 교환을 제외. 다른 사용자 ID는 해시 별칭으로 표시. 실제 공개 랭킹은 동의 및 인증 필요.

데이터: 기존 66개 원본 문항 유지(O 35/X 31), 출처·난이도·검토상태 필드 추가.
관악구 공식 참고 링크는 문항별 검증 완료 표시가 아닙니다. 특히 깨진 유리/도자기 특수규격봉투, 비닐 배출, 폐의약품 장소, 국물 처리 기준은 개별 확인 후 배포하세요. 난이도 미분류.
실행 환경에 Streamlit 미설치: Python 문법과 로직 테스트만 수행, UI 실제 구동 검증 필요.
