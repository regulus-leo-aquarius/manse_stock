"""pykrx 기반 KRX 가격/종목명 조회. 전종목 리스트 API는 현재 불안정해
   인기 종목 정적 매핑 + 코드 직접 조회 방식을 쓴다."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd
import requests
import streamlit as st
from pykrx import stock as krx

FAV_PATH = Path.home() / '.manse-stock' / 'favorites.json'
PREFS_PATH = Path.home() / '.manse-stock' / 'prefs.json'

# 자주 쓰는 KRX 종목 — UI 기본 선택지.
# (KRX의 전종목 listing API가 자주 바뀌어서 정적 매핑이 가장 안정적.)
POPULAR_STOCKS = {
    # KOSPI 대형주
    '005930': '삼성전자',
    '000660': 'SK하이닉스',
    '373220': 'LG에너지솔루션',
    '207940': '삼성바이오로직스',
    '005380': '현대차',
    '000270': '기아',
    '005490': 'POSCO홀딩스',
    '035420': 'NAVER',
    '035720': '카카오',
    '051910': 'LG화학',
    '006400': '삼성SDI',
    '003670': '포스코퓨처엠',
    '068270': '셀트리온',
    '028260': '삼성물산',
    '012330': '현대모비스',
    '066570': 'LG전자',
    '105560': 'KB금융',
    '055550': '신한지주',
    '086790': '하나금융지주',
    '316140': '우리금융지주',
    '015760': '한국전력',
    '034730': 'SK',
    '017670': 'SK텔레콤',
    '030200': 'KT',
    '032830': '삼성생명',
    '003550': 'LG',
    '009150': '삼성전기',
    '010130': '고려아연',
    '011200': 'HMM',
    '018260': '삼성에스디에스',
    '000810': '삼성화재',
    '086280': '현대글로비스',
    '010950': 'S-Oil',
    '096770': 'SK이노베이션',
    '011170': '롯데케미칼',
    '024110': '기업은행',
    '009540': 'HD한국조선해양',
    '267260': 'HD현대일렉트릭',
    '329180': 'HD현대중공업',
    '042660': '한화오션',
    # KOSDAQ
    '091990': '셀트리온헬스케어',
    '247540': '에코프로비엠',
    '086520': '에코프로',
    '196170': '알테오젠',
    '263750': '펄어비스',
    '357780': '솔브레인',
    '042700': '한미반도체',
    '293490': '카카오게임즈',
    '058470': '리노공업',
    '067310': '하나마이크론',
}


@st.cache_data(ttl=60 * 30, show_spinner=False)
def search_stocks(keyword: str, limit: int = 20) -> List[Tuple[str, str, str]]:
    """이름/코드로 KRX 종목 검색. (code, name, market) 리스트 반환.
    Naver Finance 자동완성 API를 사용한다."""
    keyword = (keyword or '').strip()
    if not keyword:
        return []
    try:
        r = requests.get(
            'https://ac.stock.naver.com/ac',
            params={'q': keyword, 'target': 'stock'},
            headers={'User-Agent': 'Mozilla/5.0', 'Referer': 'https://m.stock.naver.com/'},
            timeout=5,
        )
        r.raise_for_status()
        items = r.json().get('items', [])
    except Exception:
        return []
    result = []
    for it in items[:limit]:
        market = it.get('typeName') or it.get('typeCode') or ''
        # KOSPI/KOSDAQ만 (해외/지수 제외)
        if it.get('nationCode') != 'KOR' or it.get('category') != 'stock':
            continue
        if market not in ('코스피', '코스닥', 'KOSPI', 'KOSDAQ'):
            continue
        code = str(it.get('code', '')).zfill(6)
        name = it.get('name', '')
        if code and name:
            result.append((code, name, market))
    return result


@st.cache_data(ttl=60 * 60 * 24, show_spinner=False)
def get_ticker_name(code: str) -> Optional[str]:
    """주어진 종목 코드의 이름을 반환. 없으면 None."""
    code = str(code).zfill(6)
    if code in POPULAR_STOCKS:
        return POPULAR_STOCKS[code]
    try:
        name = krx.get_market_ticker_name(code)
        if name and isinstance(name, str) and name.strip():
            return name.strip()
    except Exception:
        return None
    return None


@st.cache_data(ttl=60 * 60, show_spinner=False)
def get_prices(code: str, start: date, end: date) -> pd.DataFrame:
    """일별 OHLCV. 인덱스는 DatetimeIndex, 영문 컬럼명(Open/High/Low/Close/Volume) 사용."""
    code = str(code).zfill(6)
    s = start.strftime('%Y%m%d')
    e = end.strftime('%Y%m%d')
    df = krx.get_market_ohlcv(s, e, code)
    if df is None or df.empty:
        return pd.DataFrame()
    df = df.rename(columns={
        '시가': 'Open', '고가': 'High', '저가': 'Low',
        '종가': 'Close', '거래량': 'Volume', '등락률': 'Change',
    })
    df.index = pd.to_datetime(df.index)
    df.index.name = 'Date'
    return df


def load_favorites() -> Dict[str, str]:
    """{code: name} 형식의 즐겨찾기를 디스크에서 로드."""
    if not FAV_PATH.exists():
        return {}
    try:
        data = json.loads(FAV_PATH.read_text(encoding='utf-8'))
        if isinstance(data, dict):
            return {str(k).zfill(6): str(v) for k, v in data.items()}
    except Exception:
        pass
    return {}


def save_favorites(favs: Dict[str, str]) -> None:
    FAV_PATH.parent.mkdir(parents=True, exist_ok=True)
    FAV_PATH.write_text(
        json.dumps(favs, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )


def add_favorite(code: str, name: str) -> Dict[str, str]:
    favs = load_favorites()
    favs[str(code).zfill(6)] = name
    save_favorites(favs)
    return favs


def remove_favorite(code: str) -> Dict[str, str]:
    favs = load_favorites()
    favs.pop(str(code).zfill(6), None)
    save_favorites(favs)
    return favs


def load_prefs() -> dict:
    """사용자 환경설정(필터 등)을 디스크에서 로드."""
    if not PREFS_PATH.exists():
        return {}
    try:
        data = json.loads(PREFS_PATH.read_text(encoding='utf-8'))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_prefs(prefs: dict) -> None:
    PREFS_PATH.parent.mkdir(parents=True, exist_ok=True)
    PREFS_PATH.write_text(
        json.dumps(prefs, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )
