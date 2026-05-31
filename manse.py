"""만세력 사주(절기 기준) 연주/월주/일주 계산. lunar-python 사용."""
from __future__ import annotations

from datetime import date
from functools import lru_cache
from typing import Tuple

from lunar_python import Solar

CHEONGAN = ['갑', '을', '병', '정', '무', '기', '경', '신', '임', '계']
JIJI = ['자', '축', '인', '묘', '진', '사', '오', '미', '신', '유', '술', '해']

CHEONGAN_OHENG = {
    '갑': '목', '을': '목',
    '병': '화', '정': '화',
    '무': '토', '기': '토',
    '경': '금', '신': '금',
    '임': '수', '계': '수',
}

JIJI_OHENG = {
    '자': '수', '축': '토', '인': '목', '묘': '목',
    '진': '토', '사': '화', '오': '화', '미': '토',
    '신': '금', '유': '금', '술': '토', '해': '수',
}

OHENG = ['목', '화', '토', '금', '수']
OHENG_COLOR = {
    '목': '#2ecc71',
    '화': '#e74c3c',
    '토': '#f1c40f',
    '금': '#bdc3c7',
    '수': '#000000',
}

# 한자 → 한글 매핑 (lunar-python은 한자로 반환)
_HANJA_CHEONGAN = {
    '甲': '갑', '乙': '을', '丙': '병', '丁': '정', '戊': '무',
    '己': '기', '庚': '경', '辛': '신', '壬': '임', '癸': '계',
}
_HANJA_JIJI = {
    '子': '자', '丑': '축', '寅': '인', '卯': '묘', '辰': '진',
    '巳': '사', '午': '오', '未': '미', '申': '신', '酉': '유',
    '戌': '술', '亥': '해',
}


def _to_hangul(pillar_hanja: str) -> str:
    return _HANJA_CHEONGAN[pillar_hanja[0]] + _HANJA_JIJI[pillar_hanja[1]]


@lru_cache(maxsize=20000)
def all_pillars(d: date) -> Tuple[str, str, str]:
    """(연주, 월주, 일주)를 한글 2글자 문자열로 반환. 절기 기준.
    예: date(2026, 5, 15) → ('병오', '계사', '기축')."""
    sol = Solar.fromYmd(d.year, d.month, d.day)
    lun = sol.getLunar()
    year = _to_hangul(lun.getYearInGanZhiExact())
    month = _to_hangul(lun.getMonthInGanZhiExact())
    day = _to_hangul(lun.getDayInGanZhi())
    return year, month, day


def day_pillar(d: date) -> Tuple[str, str]:
    """일주의 (천간, 지지)를 반환. 예: ('병', '신')."""
    _, _, day = all_pillars(d)
    return day[0], day[1]


def day_elements(d: date) -> Tuple[str, str]:
    """일주의 (천간 오행, 지지 오행)을 반환. 예: ('화', '금')."""
    stem, branch = day_pillar(d)
    return CHEONGAN_OHENG[stem], JIJI_OHENG[branch]


def pillar_elements(pillar: str) -> Tuple[str, str]:
    """주(柱) 2글자를 받아 (천간 오행, 지지 오행) 반환. 예: '병오' → ('화', '화')."""
    return CHEONGAN_OHENG[pillar[0]], JIJI_OHENG[pillar[1]]
