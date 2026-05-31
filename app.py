"""만세력 오행 × 주식 종가 분석 UI."""
from __future__ import annotations

import calendar
from datetime import date, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import manse
import stock

st.set_page_config(page_title="만세력 오행 주식 분석", page_icon="📈", layout="wide")
st.title("📈 만세력 오행 주식 분석기")
st.caption("선택한 오행 기운이 일주에 포함된 거래일의 종가를 확인합니다.")


# ─────────────────────────── 사이드바 ───────────────────────────
with st.sidebar:
    st.header("⚙️ 설정")

    # 종목 선택 — 인기 / 이름 검색 / 즐겨찾기 / 코드 입력
    mode = st.radio(
        "종목 선택 방식",
        ["인기 종목", "이름 검색 🔍", "즐겨찾기 ⭐", "코드 직접 입력"],
        horizontal=True,
    )

    code = name = None
    if mode == "인기 종목":
        options = [f"{c} · {n}" for c, n in stock.POPULAR_STOCKS.items()]
        default_idx = next(
            (i for i, o in enumerate(options) if o.startswith('005930')), 0
        )
        pick = st.selectbox("종목", options=options, index=default_idx)
        code, name = pick.split(' · ', 1)
    elif mode == "이름 검색 🔍":
        keyword = st.text_input("종목명 검색", placeholder="예: 삼성, 카카오, 005930")
        if not keyword.strip():
            st.info("종목명 또는 코드 일부를 입력하세요.")
            st.stop()
        results = stock.search_stocks(keyword)
        if not results:
            st.warning(f"'{keyword}' 검색 결과가 없습니다.")
            st.stop()
        options = [f"{c} · {n}  ({m})" for c, n, m in results]
        pick = st.selectbox(f"검색 결과 ({len(results)}건)", options=options)
        code = pick.split(' · ', 1)[0]
        name = pick.split(' · ', 1)[1].rsplit('  (', 1)[0]
    elif mode == "즐겨찾기 ⭐":
        favs = stock.load_favorites()
        if not favs:
            st.info("아직 즐겨찾기에 등록된 종목이 없습니다. "
                    "다른 모드에서 종목을 선택한 뒤 아래 ⭐ 추가 버튼을 누르세요.")
            st.stop()
        options = [f"{c} · {n}" for c, n in favs.items()]
        pick = st.selectbox("즐겨찾기 종목", options=options)
        code, name = pick.split(' · ', 1)
    else:
        code = st.text_input("종목 코드 (6자리)", value="005930", max_chars=6).strip().zfill(6)
        name = stock.get_ticker_name(code) if code.isdigit() and len(code) == 6 else None
        if not name:
            st.error(f"종목 코드 '{code}'를 찾을 수 없습니다. 6자리 KRX 코드를 입력하세요.")
            st.stop()
        st.caption(f"종목명: **{name}**")

    # 즐겨찾기 토글 (확인 단계 포함)
    favs_now = stock.load_favorites()
    is_fav = code in favs_now
    fav_label = ("⭐ 즐겨찾기에서 제거" if is_fav else "☆ 즐겨찾기에 추가") + f" — {name}"
    confirm_key = f'fav_confirm_{code}'

    if st.session_state.get(confirm_key):
        action = "제거" if is_fav else "추가"
        st.warning(f"**{name}** ({code})를 즐겨찾기에서 {action}하시겠습니까?")
        cy, cn = st.columns(2)
        if cy.button("✅ Yes", key=f'fav_yes_{code}', use_container_width=True):
            if is_fav:
                stock.remove_favorite(code)
            else:
                stock.add_favorite(code, name)
            st.session_state[confirm_key] = False
            st.rerun()
        if cn.button("❌ No", key=f'fav_no_{code}', use_container_width=True):
            st.session_state[confirm_key] = False
            st.rerun()
    else:
        if st.button(fav_label, use_container_width=True, key=f'fav_btn_{code}'):
            st.session_state[confirm_key] = True
            st.rerun()

    # 날짜 범위 — 기본값: 이번달 1일 ~ 오늘
    today = date.today()
    default_start = today.replace(day=1)
    c1, c2 = st.columns(2)
    with c1:
        start = st.date_input("시작일", default_start, max_value=today)
    with c2:
        end = st.date_input("종료일", today, max_value=today, min_value=start)

    # 오행 선택
    st.subheader("🌀 오행 선택")
    cols = st.columns(5)
    labels = {'목': '🟢 목', '화': '🔴 화', '토': '🟡 토', '금': '⚪ 금', '수': '⚫ 수'}
    selected = []
    for col, oh in zip(cols, manse.OHENG):
        if col.checkbox(labels[oh], value=True, key=f'oh_{oh}'):
            selected.append(oh)

    match_mode = st.radio(
        "매칭 기준",
        ["일간 OR 일지 (하나라도 포함)", "일간만", "일지만", "일간 AND 일지 (둘 다)"],
        index=0,
        help="일주(日柱)의 천간과 지지 중 어느 쪽을 볼지 결정합니다.",
    )

    show_only_matched = st.checkbox("매칭일만 차트에 표시", value=False)


# ─────────────────────────── 검증 ───────────────────────────
if not selected:
    st.warning("최소 하나 이상의 오행을 선택하세요.")
    st.stop()

# ─────────────────────────── 데이터 ───────────────────────────
with st.spinner(f"{name} ({code}) 가격 데이터를 불러오는 중..."):
    prices = stock.get_prices(code, start, end)

if prices.empty:
    st.error("해당 기간의 가격 데이터가 없습니다.")
    st.stop()

prices = prices.reset_index().rename(columns={'index': 'Date'})
prices['Date'] = pd.to_datetime(prices['Date']).dt.date

pillars = prices['Date'].apply(lambda d: pd.Series(manse.day_pillar(d), index=['일간', '일지']))
prices = pd.concat([prices, pillars], axis=1)
prices['일간오행'] = prices['일간'].map(manse.CHEONGAN_OHENG)
prices['일지오행'] = prices['일지'].map(manse.JIJI_OHENG)


def _match(row):
    sel = set(selected)
    s, b = row['일간오행'], row['일지오행']
    if match_mode.startswith("일간 OR"):
        return s in sel or b in sel
    if match_mode == "일간만":
        return s in sel
    if match_mode == "일지만":
        return b in sel
    return s in sel and b in sel  # 일간 AND 일지


prices['매칭'] = prices.apply(_match, axis=1)
matched = prices[prices['매칭']].copy()


# ─────────────────────────── 요약 ───────────────────────────
m1, m2, m3, m4 = st.columns(4)
match_ratio = len(matched) / max(len(prices), 1) * 100
m1.metric("전체 거래일", f"{len(prices):,}일")
m2.metric("매칭 거래일", f"{len(matched):,}일")
m2.caption(f"매칭 비율 {match_ratio:.1f}%")
if len(matched) > 0:
    diff = matched['Close'].mean() - prices['Close'].mean()
    m3.metric("매칭일 평균 종가", f"{matched['Close'].mean():,.0f}원")
    m3.caption(f"전체 평균 대비 {diff:+,.0f}원")
    m4.metric("전체 평균 종가", f"{prices['Close'].mean():,.0f}원")
else:
    m3.metric("매칭일 평균 종가", "-")
    m4.metric("전체 평균 종가", f"{prices['Close'].mean():,.0f}원")


# ─────────────────────────── 차트 ───────────────────────────
fig = go.Figure()

if not show_only_matched:
    fig.add_trace(go.Scatter(
        x=prices['Date'], y=prices['Close'],
        mode='lines', name='종가',
        line=dict(color='lightgray', width=1.5),
        hovertemplate='%{x|%Y-%m-%d}<br>종가: %{y:,.0f}원<extra></extra>',
    ))

if len(matched) > 0:
    color_seq = matched['일간오행'].map(manse.OHENG_COLOR)
    has_change = 'Change' in matched.columns
    hover_text = matched.apply(
        lambda r: (
            (f"등락률: {r['Change']:+.2f}%<br>" if has_change else '')
            + f"{r['일간']}{r['일지']}일 · 일간 {r['일간오행']} / 일지 {r['일지오행']}"
        ),
        axis=1,
    )
    fig.add_trace(go.Scatter(
        x=matched['Date'], y=matched['Close'],
        mode='markers+lines' if show_only_matched else 'markers',
        name=f"매칭일 ({'·'.join(selected)})",
        marker=dict(size=9, color=color_seq, line=dict(width=1, color='#333')),
        line=dict(color='#888', width=1, dash='dot') if show_only_matched else None,
        text=hover_text,
        hovertemplate='%{x|%Y-%m-%d}<br>종가: %{y:,.0f}원<br>%{text}<extra></extra>',
    ))

fig.update_layout(
    title=f"{name} ({code}) — 종가 추이",
    xaxis_title="날짜",
    yaxis_title="종가 (원)",
    hovermode='x unified',
    height=520,
    margin=dict(l=10, r=10, t=50, b=10),
    legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1),
)
fig.update_xaxes(rangeslider=dict(visible=True))
st.plotly_chart(fig, use_container_width=True)


# ─────────────────────────── 매칭일 상세 ───────────────────────────
st.subheader("📋 매칭 거래일 상세")
if len(matched) > 0:
    cols = ['Date', '일간', '일지', '일간오행', '일지오행',
            'Open', 'High', 'Low', 'Close', 'Change', 'Volume']
    cols = [c for c in cols if c in matched.columns]
    detail = matched[cols].copy()
    detail.insert(1, '일주', detail['일간'] + detail['일지'])
    detail = detail.drop(columns=['일간', '일지']).rename(columns={
        'Date': '날짜', 'Open': '시가', 'High': '고가', 'Low': '저가',
        'Close': '종가', 'Change': '등락률', 'Volume': '거래량',
    })

    sortable = [c for c in ['날짜', '시가', '고가', '저가', '종가', '등락률', '거래량', '일주', '일간오행', '일지오행']
                if c in detail.columns]
    sc1, sc2 = st.columns([3, 1])
    with sc1:
        sort_col = st.selectbox("정렬 기준", sortable, index=0, key="sort_col")
    with sc2:
        sort_dir = st.radio("정렬", ["내림차순", "오름차순"], horizontal=True, key="sort_dir",
                            label_visibility="collapsed")
    detail = detail.sort_values(sort_col, ascending=(sort_dir == "오름차순"))

    # CSV는 원본 숫자로 다운로드
    csv = detail.to_csv(index=False).encode('utf-8-sig')

    # 화면 표시는 천단위/퍼센트 포맷된 문자열로 변환
    display = detail.copy()
    for c in ('시가', '고가', '저가', '종가', '거래량'):
        if c in display.columns:
            display[c] = display[c].apply(lambda x: f"{int(x):,}")
    if '등락률' in display.columns:
        display['등락률'] = display['등락률'].apply(lambda x: f"{x:+.2f}%")

    # 등락률 음영: +5% 이상은 연노랑, -5% 이하는 연파랑
    if '등락률' in detail.columns:
        up_mask = detail['등락률'] >= 5.0
        down_mask = detail['등락률'] <= -5.0

        def _row_style(row):
            if up_mask.loc[row.name]:
                return ['background-color: #fff4cc'] * len(row)  # 연노랑 (급등)
            if down_mask.loc[row.name]:
                return ['background-color: #d6e4ff'] * len(row)  # 연파랑 (급락)
            return [''] * len(row)

        styled = display.style.apply(_row_style, axis=1)
        st.dataframe(styled, use_container_width=True, hide_index=True)
    else:
        st.dataframe(display, use_container_width=True, hide_index=True)

    st.download_button(
        "CSV 다운로드",
        data=csv,
        file_name=f"{code}_{name}_{'_'.join(selected)}_{start}_{end}.csv",
        mime='text/csv',
    )
else:
    st.info("선택한 오행과 매칭되는 거래일이 없습니다.")


# ─────────────────────────── 종목별 메모 ───────────────────────────
_prefs = stock.load_prefs()
_notes_all = _prefs.get('notes', {}) if isinstance(_prefs.get('notes'), dict) else {}
note_key = f'note_{code}'
if note_key not in st.session_state:
    st.session_state[note_key] = _notes_all.get(code, '')


def _save_note():
    prefs = stock.load_prefs()
    notes = prefs.get('notes', {})
    if not isinstance(notes, dict):
        notes = {}
    notes[code] = st.session_state[note_key]
    prefs['notes'] = notes
    stock.save_prefs(prefs)


with st.expander(f"📝 메모 — {name} ({code})", expanded=bool(st.session_state[note_key])):
    st.text_area(
        "메모", key=note_key, height=120,
        placeholder=f"{name} 관련 메모를 입력하세요.",
        label_visibility='collapsed',
    )
    nc1, nc2 = st.columns([1, 5])
    with nc1:
        if st.button("💾 저장", key=f'save_{code}', use_container_width=True):
            _save_note()
            st.success("저장되었습니다.")
    with nc2:
        st.caption("종목별로 저장됩니다. (~/.manse-stock/prefs.json)")


# ─────────────────────────── 만세력 달력 ───────────────────────────
st.subheader("🗓️ 만세력 달력")

today_ = date.today()
if 'cal_year' not in st.session_state:
    st.session_state.cal_year = today_.year
    st.session_state.cal_month = today_.month


def _shift_month(delta: int) -> None:
    y, m = st.session_state.cal_year, st.session_state.cal_month + delta
    while m < 1:
        m += 12
        y -= 1
    while m > 12:
        m -= 12
        y += 1
    st.session_state.cal_year, st.session_state.cal_month = y, m


nav_prev, nav_title, nav_next, nav_today = st.columns([1, 4, 1, 1])
with nav_prev:
    st.button("◀ 이전달", on_click=_shift_month, args=(-1,), use_container_width=True)
with nav_next:
    st.button("다음달 ▶", on_click=_shift_month, args=(1,), use_container_width=True)
with nav_today:
    if st.button("오늘", use_container_width=True):
        st.session_state.cal_year = today_.year
        st.session_state.cal_month = today_.month
cal_year = st.session_state.cal_year
cal_month = st.session_state.cal_month

# 해당 달의 대표일(15일) 기준 연주·월주 — 절기/입춘 영향 평균화
_ref = date(cal_year, cal_month, min(15, calendar.monthrange(cal_year, cal_month)[1]))
year_pillar, month_pillar, _ = manse.all_pillars(_ref)
y_se, y_be = manse.pillar_elements(year_pillar)
m_se, m_be = manse.pillar_elements(month_pillar)


def _pillar_badge(label: str, pillar: str, s_oh: str, b_oh: str) -> str:
    stem_bg = manse.OHENG_COLOR[s_oh] + '55'
    branch_bg = manse.OHENG_COLOR[b_oh] + '55'
    return (
        f"<span style='display:inline-block; padding:2px 8px; margin:0 4px;"
        f" border:1px solid #ccc; border-radius:10px; font-size:12px;'>"
        f"<b>{label}</b> "
        f"<span style='background:{stem_bg}; padding:1px 4px; border-radius:3px;'>{pillar[0]}</span>"
        f"<span style='background:{branch_bg}; padding:1px 4px; border-radius:3px;'>{pillar[1]}</span>"
        f" <span style='color:#666;'>({s_oh}·{b_oh})</span>"
        f"</span>"
    )


with nav_title:
    st.markdown(
        f"<div style='text-align:center;'>"
        f"<h3 style='margin:0;'>{cal_year}년 {cal_month}월</h3>"
        f"<div style='margin-top:4px;'>"
        f"{_pillar_badge('연주', year_pillar, y_se, y_be)}"
        f"{_pillar_badge('월주', month_pillar, m_se, m_be)}"
        f"</div></div>",
        unsafe_allow_html=True,
    )
cal_obj = calendar.Calendar(firstweekday=6)  # 일요일 시작
weeks = cal_obj.monthdatescalendar(cal_year, cal_month)

OH_ICON = {'목': '🟢', '화': '🔴', '토': '🟡', '금': '⚪', '수': '⚫'}

html = ["""
<style>
.manse-cal { width:100%; border-collapse:collapse; table-layout:fixed; margin-top:8px; font-family:'Apple SD Gothic Neo','Noto Sans KR',sans-serif; }
.manse-cal th { background:#f5f5f5; padding:6px 4px; border:1px solid #ddd; font-size:13px; }
.manse-cal th.sun { color:#c0392b; }
.manse-cal th.sat { color:#2980b9; }
.manse-cal td { border:1px solid #ddd; padding:6px 4px; vertical-align:top; height:78px; text-align:left; }
.manse-cal td.other { background:#fafafa; color:#bbb; }
.manse-cal td.today { box-shadow: inset 0 0 0 2px #333; }
.manse-cal .day { font-weight:600; font-size:13px; }
.manse-cal .day.sun { color:#c0392b; }
.manse-cal .day.sat { color:#2980b9; }
.manse-cal .pillar { font-size:14px; font-weight:600; margin-top:2px; color:#222; }
.manse-cal .oh { font-size:11px; margin-top:2px; color:#444; }
.manse-cal td.other .pillar, .manse-cal td.other .oh { color:#bbb; }
.manse-legend { margin-top:10px; font-size:12px; }
.manse-legend .sw { display:inline-block; width:14px; height:14px; border:1px solid #ccc; margin-right:4px; vertical-align:middle; }
</style>
<table class="manse-cal"><thead><tr>
"""]
for i, wd in enumerate(['일', '월', '화', '수', '목', '금', '토']):
    cls = ' class="sun"' if i == 0 else (' class="sat"' if i == 6 else '')
    html.append(f'<th{cls}>{wd}</th>')
html.append('</tr></thead><tbody>')

for week in weeks:
    html.append('<tr>')
    for day in week:
        in_month = day.month == cal_month
        stem, branch = manse.day_pillar(day)
        s_oh, b_oh = manse.day_elements(day)
        # 셀 배경: 일간 오행색을 옅게
        bg = (manse.OHENG_COLOR[s_oh] + '33') if in_month else '#fafafa'
        td_classes = []
        if not in_month:
            td_classes.append('other')
        if day == today_:
            td_classes.append('today')
        td_cls = f' class="{" ".join(td_classes)}"' if td_classes else ''
        html.append(f'<td{td_cls} style="background:{bg}">')
        wd_idx = day.weekday()  # 월=0..일=6
        day_cls = 'sun' if wd_idx == 6 else ('sat' if wd_idx == 5 else '')
        html.append(f'<div class="day {day_cls}">{day.day}</div>')
        html.append(f'<div class="pillar">{stem}{branch}</div>')
        html.append(f'<div class="oh">{OH_ICON[s_oh]}{s_oh}·{OH_ICON[b_oh]}{b_oh}</div>')
        html.append('</td>')
    html.append('</tr>')
html.append('</tbody></table>')

# 범례
html.append('<div class="manse-legend">셀 배경은 <b>일간 오행</b> 기준: ')
for oh in manse.OHENG:
    html.append(
        f'<span class="sw" style="background:{manse.OHENG_COLOR[oh]}33"></span>{oh} &nbsp;'
    )
html.append('</div>')

st.markdown(''.join(html), unsafe_allow_html=True)

