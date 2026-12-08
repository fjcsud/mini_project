"""거주지·배출 일정 설정 화면 (담당: 인혜)
- render_settings() : 설정 화면 전체. 상단 지역 칩을 누르면 이 화면으로 와요 (ui.go_view("설정"))
저장/불러오기는 settings_store.py, 단지·구청 데이터는 region_data.py

배출 일정 하나(sched)는 요일 + 시작 시간 + 끝 시간으로 정해요. 끝이 다음 날이면 "다음 날" 칸을 켜요.
  예) 수요일 08:00부터 목요일 09:00까지 → 요일 "수", 시작 08:00, 끝 09:00, 끝나는 날 "다음 날"
"""
from __future__ import annotations

import streamlit as st

import region_data as rd
import settings_store as ss
import ui

TIMES = [f"{h:02d}:{m}" for h in range(24) for m in ("00", "30")] + ["24:00"]
HOMES = ["아파트", "빌라·주택"]
HOME_CAPTIONS = ["예시 단지 데이터로 안내해요", "관악구청 공식 안내로 안내해요"]
SAME, NEXT = "당일", "다음 날"
CATS = {"general": "종량제(일반쓰레기)", "food": "음식물쓰레기"}


def _md(text: str) -> str:
    """마크다운에서 ~가 두 개면 취소선이 되어서, 물결표는 앞에 \\를 붙여 그대로 보여요."""
    return text.replace("~", "\\~")


def _init(key, value):
    if key not in st.session_state:
        st.session_state[key] = value


# ───────── 일정 하나의 입력칸 상태 (요일·시간·상시·다음 날) ─────────
def _put(p: str, c: dict):
    st.session_state[f"{p}_all"] = bool(c["always"])
    st.session_state[f"{p}_days"] = list(c["days"])
    st.session_state[f"{p}_start"] = c["start"]
    st.session_state[f"{p}_end"] = c["end"]
    st.session_state[f"{p}_nd"] = NEXT if c["next_day"] else SAME


def _get(p: str) -> dict:
    ss_ = st.session_state
    return ss.clean_sched({"days": ss_.get(f"{p}_days", []), "always": bool(ss_.get(f"{p}_all")),
                           "start": ss_.get(f"{p}_start", "18:00"), "end": ss_.get(f"{p}_end", "24:00"),
                           "next_day": ss_.get(f"{p}_nd") == NEXT})


def _bad(p: str) -> bool:
    """끝나는 날이 '다음 날'인데 끝 시간이 24:00이면 잘못된 선택."""
    return (st.session_state.get(f"{p}_nd") == NEXT and st.session_state.get(f"{p}_end") == "24:00"
            and not st.session_state.get(f"{p}_all"))


def _editor(p: str, show_always: bool = True):
    """일정 하나를 고르는 입력칸 묶음."""
    always = st.toggle("24시간 상시 배출", key=f"{p}_all") if show_always else False
    st.pills("요일", rd.DAYS, selection_mode="multi", key=f"{p}_days", label_visibility="collapsed",
             disabled=always)
    with st.container(horizontal=True, vertical_alignment="bottom"):
        st.selectbox("시작 시간", TIMES[:-1], key=f"{p}_start", disabled=always, width=130)
        st.selectbox("끝나는 시간", TIMES, key=f"{p}_end", disabled=always, width=130)
    st.segmented_control("끝나는 날", [SAME, NEXT], key=f"{p}_nd", required=True, disabled=always,
                         label_visibility="collapsed", width="stretch")
    if not always and _bad(p):                      # '다음 날 24:00'은 없는 시간이라 안내만 해요
        st.error("다음날이 아닌, 당일로 변경해주세요", icon=":material/error:")
    st.caption(_md(ss.describe(_get(p))))


# ───────── 콜백 ─────────
def _reset(ctx: str, default: dict):
    st.session_state[f"set_{ctx}_use_default"] = True      # 화면에 안 보이는 칸도 기본값으로 다시 채우게
    st.session_state[f"set_{ctx}_split"] = default["recycle"]["split"]
    _put(f"set_{ctx}_rall", default["recycle"]["all"])
    for i, c in default["recycle"]["items"].items():
        _put(f"set_{ctx}_ri_{rd.ITEMS.index(i)}", c)
    for cat in CATS:
        _put(f"set_{ctx}_{cat}", default[cat])
    st.toast("기본값으로 되돌렸어요", icon=":material/restart_alt:")


def _read(ctx: str) -> dict:
    split = bool(st.session_state.get(f"set_{ctx}_split"))
    if split:                                   # 품목별: 화면에 보이는 품목 칸을 읽어요
        items = {i: _get(f"set_{ctx}_ri_{n}") for n, i in enumerate(rd.ITEMS)}
        allv = dict(items["플라스틱"])
    else:                                       # 한꺼번에: 같은 일정을 모든 품목에
        allv = _get(f"set_{ctx}_rall")
        items = {i: dict(allv) for i in rd.ITEMS}
    return {"recycle": {"split": split, "all": allv, "items": items},
            "general": _get(f"set_{ctx}_general"), "food": _get(f"set_{ctx}_food")}


def _copy(ctx: str, src: int, dsts: list[int]):
    """src 품목의 요일·시간을 dsts 품목들에 그대로 복사."""
    c = _get(f"set_{ctx}_ri_{src}")
    for d in dsts:
        _put(f"set_{ctx}_ri_{d}", c)
    st.toast("복사했어요", icon=":material/content_copy:")


def _save(gu, dong, home, apt_id, ctx):
    ss.save_settings(gu, dong, home, apt_id, _read(ctx))
    st.toast("저장했어요. 이 기준으로 안내할게요", icon=":material/check_circle:")


# ───────── 화면 ─────────
def render_settings():
    st.button("돌아가기", icon=":material/arrow_back:", type="tertiary", on_click=ui.go_view, args=(None,),
              key="set_back")
    ui.title("내 지역 설정", "사는 지역과 분리배출 시간을 입력해 주세요.")
    saved = ss.load_settings()

    # ── 나의 분리배출 기준 (저장한 설정을 한눈에)
    if saved.get("dong") and saved.get("custom"):
        with st.container(border=True):
            st.markdown("**나의 분리배출 기준**")
            st.caption(f":material/location_on: {ss.place_label(saved)}")
            for name, text in ss.summary_lines(saved["custom"]):
                with st.container(gap=None):
                    st.caption(name)
                    st.markdown(_md(f"**{text}**"))

    # ── 거주 지역
    _init("set_gu", saved.get("gu", "관악구"))
    with st.container(border=True):
        st.markdown("**거주 지역**")
        gu = st.selectbox("자치구", rd.gus(), key="set_gu", label_visibility="collapsed")
        st.caption("서울특별시 · 베타 버전은 관악구 위주예요. 금천구·동작구는 예시 단지만 있어요.")
        dongs = rd.dongs(gu)
        if st.session_state.get("set_dong") not in dongs:
            st.session_state.pop("set_dong", None)
            if saved.get("gu") == gu and saved.get("dong") in dongs:
                st.session_state["set_dong"] = saved["dong"]
        dong = st.pills("동", dongs, selection_mode="single", key="set_dong", label_visibility="collapsed")
    if not dong:
        st.caption("동을 골라 주세요.")
        return

    # ── 집 형태
    _init("set_home", saved.get("home", HOMES[0]))
    with st.container(border=True):
        st.markdown("**집 형태**")
        home = st.radio("집 형태", HOMES, captions=HOME_CAPTIONS, key="set_home", label_visibility="collapsed")

    apt_id = None
    if home == "아파트":
        cands = rd.apts(gu, dong) or rd.apts(gu)
        ids = [a["id"] for a in cands]
        if st.session_state.get("set_apt") not in ids:
            st.session_state.pop("set_apt", None)
            if saved.get("apt_id") in ids:
                st.session_state["set_apt"] = saved["apt_id"]
        with st.container(border=True):
            st.markdown("**우리 아파트**")
            if not rd.apts(gu, dong):
                st.caption("이 동에는 예시 단지가 없어서 같은 구의 단지를 보여 드려요.")
            apt_id = st.selectbox("단지", ids, key="set_apt", label_visibility="collapsed",
                                  format_func=lambda i: f"{rd.get_apt(i)['name']} ({rd.get_apt(i)['dong']})")
            apt = rd.get_apt(apt_id)
            st.info(_md(apt["note"]), icon=":material/info:")
            st.caption(_md(f"배출 가능 시간 원문: {apt['detail']}  \n음식물 수거 방식: {apt['food_method']}"))
    else:
        st.info(_md("  \n".join(f"· {t}" for t in rd.HOUSE_NOTES)), icon=":material/info:")

    # ── 우리 집 배출 일정 (안내된 기본값을 고쳐서 쓰기)
    ctx = apt_id or "house"
    default = ss.default_for(home, apt_id)
    same = (saved.get("home") == home and saved.get("apt_id") == apt_id and saved.get("custom"))
    base = saved["custom"] if same else default
    if st.session_state.get(f"set_{ctx}_use_default"):
        base = default
    _init(f"set_{ctx}_split", base["recycle"]["split"])

    st.markdown("### 우리 집 배출 일정")
    st.caption("안내된 기본값에서 우리 집에 맞게 요일과 시간을 바꿔요.  \n"
               "자정을 넘기는 배출(예: 수 08:00 → 목 09:00)은 '끝나는 날'을 '다음 날'로 골라요.")

    with st.container(border=True):
        st.markdown("**분리수거**")
        split = st.toggle("품목마다 요일이 달라요", key=f"set_{ctx}_split",
                          help="종이, 스티로폼, 플라스틱, 캔, 유리병, 비닐, 투명 페트병을 하나씩 따로 정해요.")
        if not split:
            _ensure(f"set_{ctx}_rall", base["recycle"]["all"])
            _editor(f"set_{ctx}_rall")
        else:
            st.caption("품목 안의 '위 품목 복사하기'를 누르면 바로 위 품목의 요일·시간이 들어가요.")
            for n, item in enumerate(rd.ITEMS):
                p = f"set_{ctx}_ri_{n}"
                _ensure(p, base["recycle"]["items"][item])
                with st.expander(_md(f"{item} · {ss.describe(_get(p))}"), key=f"set_{ctx}_ex_{n}"):
                    _editor(p)
                    if item == "비닐" and apt_id and str(rd.get_apt(apt_id)["raw"].get("비닐", "")).startswith("("):
                        st.caption("단지 자료에 비닐 요일이 따로 없어서 플라스틱과 같게 넣었어요. 다르면 바꿔 주세요.")
                    with st.container(horizontal=True):
                        if n > 0:
                            st.button(f"위 품목({rd.ITEMS[n - 1]}) 복사하기", icon=":material/content_copy:",
                                      key=f"{p}_cp_up", on_click=_copy, args=(ctx, n - 1, [n]))
    for cat, label in CATS.items():
        _ensure(f"set_{ctx}_{cat}", base[cat])
        with st.container(border=True):
            st.markdown(f"**{label}**")
            _editor(f"set_{ctx}_{cat}")
            if home == "빌라·주택" and cat == "food" and not _get(f"set_{ctx}_food")["days"] \
                    and not st.session_state.get(f"set_{ctx}_food_all"):
                st.caption(rd.HOUSE_FOOD_NOTE)
    st.button("단지 기본값으로 되돌리기" if home == "아파트" else "구청 안내 기본값으로 되돌리기",
              type="tertiary", icon=":material/restart_alt:", on_click=_reset, args=(ctx, default),
              key=f"set_reset_{ctx}")

    # ── 요약 + 저장
    cur = _read(ctx)
    with st.container(border=True):
        st.markdown("**지금 고른 일정**")
        rec = cur["recycle"]
        if rec["split"]:
            for i in rd.ITEMS:
                st.markdown(_md(f"· 분리수거 · {i} · {ss.describe(rec['items'][i])}"))
        else:
            st.markdown(_md(f"· 분리수거 · {ss.describe(rec['all'])}"))
        for cat, label in CATS.items():
            st.markdown(_md(f"· {label} · {ss.describe(cur[cat])}"))
    is_saved = (saved.get("dong") == dong and saved.get("gu") == gu and saved.get("home") == home
                and saved.get("apt_id") == apt_id and saved.get("custom") == ss.clean_custom(cur))
    prefixes = ([f"set_{ctx}_ri_{n}" for n in range(len(rd.ITEMS))] if cur["recycle"]["split"]
                else [f"set_{ctx}_rall"]) + [f"set_{ctx}_general", f"set_{ctx}_food"]
    has_bad = any(_bad(p) for p in prefixes)
    st.button("변경하고 저장", type="primary", width="stretch", on_click=_save, disabled=has_bad,
              args=(gu, dong, home, apt_id, ctx), key="set_save")
    if has_bad:
        st.error("다음날이 아닌, 당일로 변경해주세요", icon=":material/error:")
    st.caption("지금 저장된 기준으로 안내하고 있어요." if is_saved else "아직 저장하지 않은 변경이 있어요.")


def _ensure(p: str, fallback: dict):
    """입력칸 상태가 없으면(처음이거나 화면에서 사라졌다 돌아왔을 때) 기본값으로 채워요."""
    if f"{p}_all" not in st.session_state:
        _put(p, fallback)
