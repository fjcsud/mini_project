"""도감 화면 (담당: 인혜)
- render_dex()        : 도감 탭 화면 전체 (app.py에서 도감 탭일 때 호출)
- save_button(item)   : 스캔(간단/자세히) 결과 화면 맨 아래 "도감에 저장" 버튼 (팀원이 호출)
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import streamlit as st

import dex_store as store
import ui

HERE = Path(__file__).parent

VERDICT = ui.VERDICT   # 판정 색·아이콘·말은 ui.py 한 곳에서 관리


def _date(iso: str) -> str:
    d = datetime.fromisoformat(iso)
    return f"{d.month}월 {d.day}일"


def _save(item: dict):
    status, _ = store.save_to_dex(item)
    st.toast("도감에 저장했어요" if status == "new" else "도감 내용을 새 결과로 바꿨어요",
             icon=":material/bookmark_added:")


def _delete(item_id: str):
    store.delete_from_dex(item_id)
    st.session_state.pop(f"dex_del_ask_{item_id}", None)
    st.toast("도감에서 지웠어요", icon=":material/delete:")


def _fav(item_id: str, value: bool):
    store.set_favorite(item_id, value)
    st.toast("즐겨찾기에 올렸어요" if value else "즐겨찾기를 풀었어요", icon=":material/star:")


def _start_rename(item_id: str, name: str):
    st.session_state[f"dex_edit_{item_id}"] = True
    st.session_state[f"dex_name_{item_id}"] = name


def _finish_rename(item_id: str, save: bool):
    if save and not store.rename_item(item_id, st.session_state.get(f"dex_name_{item_id}", "")):
        st.toast("이름을 입력해 주세요", icon=":material/error:")
        return
    st.session_state.pop(f"dex_edit_{item_id}", None)
    if save:
        st.toast("이름을 바꿨어요", icon=":material/edit:")


def _set(k, v):
    st.session_state[k] = v


# ───────── 팀원용: 저장 버튼 ─────────
def save_button(item: dict, key: str = "dex_save"):
    """결과 화면 맨 아래에 두면 돼요. 이미 저장된 항목이면 '다시 저장'으로 보여요."""
    saved = store.is_saved(item)
    label = "도감에 다시 저장" if saved else "도감에 저장"
    st.button(label, type="primary", width="stretch", icon=":material/bookmark_add:", key=key,
              on_click=_save, args=(item,))
    if saved:
        st.caption("이미 도감에 있는 물건이에요. 다시 저장하면 새 결과로 바뀌어요.")


# ───────── 도감 탭 화면 ─────────
def render_dex():
    ui.title("나의 도감", "헷갈렸던 물건을 모아 두면, 다음엔 사진 없이 바로 찾아볼 수 있어요.")

    items = store.load_dex()
    if not items:
        ui.hint("아직 저장한 물건이 없어요", "스캔 결과 화면에서 '도감에 저장'을 누르면 여기에 모여요.",
                button="스캔하러 가기", on_click=ui.go_tab, args=("스캔",), key="dex_empty")
        return

    q = st.text_input("도감 검색", placeholder="저장한 물건 이름으로 찾기",
                      icon=":material/search:", label_visibility="collapsed", key="dex_q")
    sort = st.segmented_control("정렬", ["최신순", "오래된순", "이름순"], default="최신순",
                                required=True, label_visibility="collapsed", width="stretch",
                                key="dex_sort")
    verdict_names = {v[2]: k for k, v in VERDICT.items()}
    pick_v = st.pills("판정", list(verdict_names), selection_mode="multi", key="dex_f_ver",
                      label_visibility="collapsed")
    only_fav = st.toggle("즐겨찾기만 보기", key="dex_f_fav")

    items = store.load_dex(sort)
    if q:
        items = [x for x in items if q.replace(" ", "") in x["name"].replace(" ", "")]  # 이름에 있을 때만
    if pick_v:
        items = [x for x in items if x.get("verdict") in {verdict_names[v] for v in pick_v}]
    if only_fav:
        items = [x for x in items if x.get("favorite")]
    total = len(store.load_dex())
    st.caption(f"저장한 물건 **{total}개**" + (f" · 지금 {len(items)}개 보는 중" if len(items) != total else ""))

    if not items:
        st.caption("조건에 맞는 물건이 없어요. 필터를 풀어 보세요.")
    for it in items:
        _card(it)


def _card(it: dict):
    vcolor, _, vtext = VERDICT.get(it.get("verdict"), VERDICT["ask"])
    initial = it["name"][0]
    # 접힌 줄에는 이름 + 판정(분류 기준)만. 재질·날짜는 펼치면 나와요
    star = " :material/star:" if it.get("favorite") else ""      # 즐겨찾기는 이름 옆 별
    label = (f":{vcolor}-background[**{initial}**]  **{it['name']}**{star}  \n"
             f":{vcolor}[**{vtext}**]")
    with st.expander(label, key=f"dex_exp_{it['id']}"):
        with st.container(horizontal=True, vertical_alignment="top", gap="medium"):
            thumb = it.get("thumb")
            if thumb and (HERE / thumb).exists():
                st.image(str(HERE / thumb), width=88)
            with st.container(gap="small"):
                with st.container(horizontal=True, gap="small"):
                    ui.verdict(it.get("verdict", "ask"))
                    if it.get("contamination"):
                        st.badge(it["contamination"], color="gray")
                if it.get("guide"):
                    st.markdown(f"**{it['guide'].replace('~', chr(92) + '~')}**")
        if it.get("state"):
            st.caption(f"AI가 본 상태: {it['state']}")
        if it.get("note"):
            st.caption(it["note"])
        meta = [f"{_date(it['saved_at'])} · {it.get('mode', '')} 모드로 저장"]
        if it.get("material"):
            meta.insert(0, f"재질 {it['material']}")
        if it.get("confidence") is not None:
            meta.append(f"정확도 {it['confidence']:.0%}")
        if it.get("source"):
            meta.append(f"근거: {it['source']}")
        st.caption(" · ".join(meta))
        _action_row(it)


def _action_row(it: dict):
    iid = it["id"]
    if st.session_state.get(f"dex_edit_{iid}"):          # 이름 수정 중
        st.text_input("이름", key=f"dex_name_{iid}", max_chars=30, label_visibility="collapsed")
        with st.container(horizontal=True):
            st.button("이름 저장", type="primary", width="stretch", key=f"dex_ren_ok_{iid}",
                      on_click=_finish_rename, args=(iid, True))
            st.button("취소", width="stretch", key=f"dex_ren_no_{iid}",
                      on_click=_finish_rename, args=(iid, False))
        return
    with st.container(horizontal=True, gap="small"):
        fav = bool(it.get("favorite"))
        st.button("즐겨찾기 해제" if fav else "즐겨찾기", icon=":material/star:", key=f"dex_fav_{iid}",
                  type="primary" if fav else "secondary", on_click=_fav, args=(iid, not fav))
        st.button("이름 수정", icon=":material/edit:", key=f"dex_ren_{iid}",
                  on_click=_start_rename, args=(iid, it["name"]))
    _delete_button(it)


def _delete_button(it: dict):
    ask = f"dex_del_ask_{it['id']}"
    if not st.session_state.get(ask):
        st.button("도감에서 지우기", type="tertiary", icon=":material/delete:",
                  key=f"dex_del_{it['id']}", on_click=_set, args=(ask, True))
        return
    st.caption("정말 지울까요?")
    with st.container(horizontal=True):
        st.button("지우기", type="primary", width="stretch", key=f"dex_del_yes_{it['id']}",
                  on_click=_delete, args=(it["id"],))
        st.button("취소", width="stretch", key=f"dex_del_no_{it['id']}",
                  on_click=_set, args=(ask, False))
