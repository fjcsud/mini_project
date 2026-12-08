import streamlit as st
from datetime import timedelta,date
import calendar
from quiz_logic import retry, reviewed, ranking, longest, BY_ID
from quiz_logic import DATA,today,question,records,balance,streak,make_record,submit,can_recover,wallet_balance


def _render_today_question(user_id, demo, rows, day, current):
    q=next((x for x in DATA if current and x['id']==current['quiz_id']),question(day))
    st.progress(1.0 if current else 0.0,text='오늘의 퀴즈 완료' if current else '오늘의 퀴즈 0/1')
    with st.container(border=True):
        st.caption(f'{day.isoformat()} · {q["category"]} · {q["id"]}/{len(DATA)}')
        st.subheader(q['question'])
        a,b=st.columns(2)
        for col,ans in [(a,'O'),(b,'X')]:
            if col.button(f'{ans} · '+('맞아요' if ans=='O' else '아니에요'),key='ox_answer_'+ans,disabled=current is not None,use_container_width=True,type='primary' if ans=='O' else 'secondary'):
                if demo: rows.append(make_record(rows,day,ans))
                else: submit(str(user_id),day,ans)
                st.rerun()
        if current:
            if current['correct']: st.success('정답이에요!')
            else: st.error(f'아쉬워요! 정답은 {q["answer"]}예요.')
            st.markdown('**정답 해설**'); st.write(q['explanation'])
            st.info(f'포인트 {current["delta"]:+d}P'+(f' · 연속 정답 보너스 +{current["bonus"]}P' if current['bonus'] else '')+(' · 보유 포인트가 없어 차감되지 않았어요.' if not current['correct'] and current['delta']==0 else ''))
            if demo and st.button('다음 날 체험 →'): st.session_state.ox_demo_day=day+timedelta(days=1); st.rerun()
            if not demo: st.caption('내일 자정(한국 시간) 이후 새 문제를 풀 수 있어요.')


def render_quiz(user_id=None):
    st.title('♻️ 오늘의 OX 퀴즈')
    st.caption('하루 한 문제, 지구를 위한 작은 실천')
    if user_id is None:
        user_id=st.text_input('팀원 테스트 ID',key='ox_user').strip()
        st.caption('시연용 ID입니다. 실제 로그인 인증 기능은 아닙니다.')
        if not user_id: st.info('기록을 저장할 ID를 입력하세요.'); return
    demo=st.session_state.get('ox_demo',False)
    if demo:
        if 'ox_demo_rows' not in st.session_state: st.session_state.ox_demo_rows=[]; st.session_state.ox_demo_day=today()
        rows=st.session_state.ox_demo_rows; day=st.session_state.ox_demo_day
    else: rows=records(str(user_id)); day=today()
    current=next((r for r in rows if r['day']==day.isoformat()),None)
    _render_today_question(str(user_id),demo,rows,day,current)
    demo=st.toggle('포인트 기능 체험하기',key='ox_demo')
    if demo:
        st.info('체험 모드: 실제 기록과 분리됩니다.')
        if st.button('체험 초기화'): st.session_state.ox_demo_rows=[]; st.session_state.ox_demo_day=today(); st.session_state.ox_demo_review=set(); st.rerun()
    st.markdown("""
    <style>
    @media (max-width: 640px) {
      div.st-key-quiz_stats [data-testid="stHorizontalBlock"] {
        flex-wrap: nowrap !important;
        gap: 0.125rem !important;
      }
      div.st-key-quiz_stats [data-testid="column"] {
        flex: 1 1 0% !important;
        min-width: 0 !important;
        padding: 0 !important;
      }
      div.st-key-quiz_stats [data-testid="stMetric"] {
        min-width: 0 !important;
        padding: 0 !important;
      }
      div.st-key-quiz_stats [data-testid="stMetricLabel"] {
        font-size: 0.65rem !important;
        line-height: 1.1 !important;
        white-space: nowrap !important;
      }
      div.st-key-quiz_stats [data-testid="stMetricValue"] {
        font-size: 0.95rem !important;
        line-height: 1.2 !important;
        white-space: nowrap !important;
      }
    }
    </style>
    """, unsafe_allow_html=True)
    with st.container(key="quiz_stats"):
        cols=st.columns(3,gap='small')
        cols[0].metric('보유 포인트',f'{balance(rows) if demo else wallet_balance(str(user_id))} P')
        cols[1].metric('연속 정답',f'{streak(rows,day if current else day-timedelta(days=1))}일')
        cols[2].metric('정답률',f'{sum(r["correct"] for r in rows)/len(rows)*100:.0f}%' if rows else '0%')
    st.caption('정답 +2P · 오답 -1P (최소 0P) · 3일 연속 +1P · 7일 연속 +3P')
    tab=st.radio('퀴즈 메뉴',['오늘의 퀴즈','지난 퀴즈 내역','학습 리포트','참여 달력','랭킹'],horizontal=True,label_visibility='collapsed',key='ox_tab')
    if tab=='지난 퀴즈 내역':
        completed=st.session_state.setdefault('ox_demo_review',set()) if demo else reviewed(str(user_id))
        st.subheader('나의 퀴즈 기록'); st.caption(f'총 참여 {len(rows)}회')
        f=st.radio('기록 필터',['전체','정답','오답'],horizontal=True,key='ox_filter')
        selected=[r for r in rows if f=='전체' or bool(r['correct'])==(f=='정답')]
        if not selected: st.info('해당하는 기록이 없어요.')
        for r in sorted(selected,key=lambda r:r['day'],reverse=True):
            q=next(x for x in DATA if x['id']==r['quiz_id'])
            with st.container(border=True):
                st.caption(f'{r["day"]} · {q["category"]}'); st.markdown('**'+q['question']+'**')
                st.write(f'{"✅ 정답" if r["correct"] else "❌ 오답"} · 내 답 {r["answer"]} / 정답 {q["answer"]} · {r["delta"]:+d}P · 보너스 {r["bonus"]}P')
                with st.expander('해설 다시 보기',expanded=can_recover(rows,r)):
                    st.write(q['explanation'])
                if not r['correct']:
                    if r['day'] in completed or r['recovered']:
                        st.success('복습 완료' + (' · 1P 복구' if r['recovered'] else ''))
                    else:
                        st.caption('다시 풀어 보세요. '+('정답이면 1P 복구!' if can_recover(rows,r) else '이번 복습은 포인트 복구 대상이 아닙니다.'))
                        for col,ans in zip(st.columns(2),('O','X')):
                            if col.button(ans,key='retry_'+r['day']+ans):
                                if ans!=q['answer']: st.warning('다시 해설을 확인해 보세요.')
                                else:
                                    if demo:
                                        if can_recover(rows,r): r['recovered']=1
                                        completed.add(r['day'])
                                    else: retry(str(user_id),r['day'],ans)
                                    st.rerun()
    elif tab=='학습 리포트':
        st.subheader('나의 분리배출 학습 리포트')
        st.metric('최장 연속 정답',f'{longest(rows)}일')
        weak=[]
        for category in dict.fromkeys(q['category'] for q in DATA):
            group=[r for r in rows if BY_ID[r['quiz_id']]['category']==category]
            if group:
                rate=sum(r['correct'] for r in group)/len(group)
                st.progress(rate,text=f'{category} · {rate:.0%} ({len(group)}문제)')
                weak.append((rate,category))
            else: st.caption(category+' · 아직 학습 기록 없음')
        if weak: st.info('집중 복습 추천: '+', '.join(c for _,c in sorted(weak)[:2]))
    elif tab=='참여 달력':
        st.subheader('퀴즈 참여 달력')
        selected=st.date_input('조회할 월 선택',value=day,key='ox_calendar')
        lookup={r['day']:r for r in rows}
        st.caption('🟢 정답 · 🔴 오답 · ⚪ 미참여')
        st.write(f'{selected.year}년 {selected.month}월')
        def cell(n):
            if not n: return ''
            record=lookup.get(date(selected.year,selected.month,n).isoformat())
            return f'{n} '+('⚪' if record is None else '🟢' if record['correct'] else '🔴')
        st.table([dict(zip(['월','화','수','목','금','토','일'],map(cell,week))) for week in calendar.monthcalendar(selected.year,selected.month)])
    elif tab=='랭킹':
        st.subheader('퀴즈 포인트 랭킹')
        if demo: st.info('체험 기록은 랭킹에 포함되지 않습니다.')
        else:
            st.caption('동일 서버의 퀴즈 순증감 포인트 기준 (AI·상품 교환 제외) · 테스트 ID는 익명 표시')
            import hashlib
            st.table([{'순위':i+1,'사용자':'나' if r['user']==str(user_id) else '참가자 '+hashlib.sha256(r['user'].encode()).hexdigest()[:6],'포인트':r['points'],'정답 수':r['correct']} for i,r in enumerate(ranking())])
    if not demo: return
    with st.expander('전체 문제 미리보기 (포인트 미지급)'):
        i=st.selectbox('문제 선택',range(len(DATA)),format_func=lambda i:f'{DATA[i]["id"]}. {DATA[i]["category"]} · {DATA[i]["question"]}',key='ox_preview')
        st.write('정답: '+DATA[i]['answer']); st.write(DATA[i]['explanation']); st.caption(DATA[i]['review_status']); st.markdown('[관악구 참고 안내]('+DATA[i]['reference_url']+')')
