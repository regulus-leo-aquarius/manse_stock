# 만세력 오행 × 주식 종가 분석기

선택한 오행(목·화·토·금·수) 기운이 있는 날의 주식 종가를 그래프와 표로 확인하는 Streamlit 앱.

## 설치

```bash
cd ~/workspace/manse-stock
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 실행

```bash
source .venv/bin/activate
streamlit run app.py
```

브라우저가 자동으로 `http://localhost:8501`을 엽니다.

## 사용법

1. 사이드바에서 종목을 선택 (예: `005930 · 삼성전자`)
2. 날짜 범위 지정
3. 보고 싶은 오행을 체크 (예: 화, 또는 화+토)
4. 매칭 기준 선택
   - **일간 OR 일지**: 그 날의 천간이나 지지 중 하나라도 선택 오행이면 매칭 (가장 자연스러움)
   - **일간만 / 일지만**: 한쪽만 본다
   - **일간 AND 일지**: 둘 다 선택 오행일 때만 매칭 (드뭄)
5. 차트의 컬러 마커가 매칭일, 회색 선이 전체 종가 추이

## 구조

```
manse.py    날짜 → 일간(천간) / 일지(지지) / 오행. korean_lunar_calendar 사용.
stock.py    FinanceDataReader 래퍼 (KRX 종목 목록, 일별 OHLCV).
app.py      Streamlit UI + Plotly 차트.
```

## Windows x64 단일 배포본 빌드

> PyInstaller는 cross-compile이 불가하므로 Windows EXE는 Windows에서 빌드해야 합니다.

### 방법 A — Windows 머신에서 직접 빌드

1. [Python 3.11 Windows installer (64-bit)](https://www.python.org/downloads/windows/) 설치 (설치 시 "Add Python to PATH" 체크)
2. 이 프로젝트 폴더 전체를 Windows로 복사
3. `build_windows.bat` 더블클릭
4. 완료 후 `dist\manse-stock\` 폴더 전체를 배포 (받는 사람은 그 안의 `manse-stock.exe` 더블클릭)

### 방법 B — GitHub Actions (Windows 머신 없이)

1. 이 프로젝트를 GitHub 저장소에 push
2. Actions 탭에서 `Build Windows x64` 워크플로우가 자동 실행
3. 완료되면 Artifacts에서 `manse-stock-windows-x64.zip` 다운로드
4. 압축 해제 후 `manse-stock.exe` 실행

태그 `v1.0.0` 형태로 push하면 Release에도 자동 첨부됩니다.

### 받은 사람 사용법

1. `manse-stock` 폴더 통째로 받음
2. `manse-stock.exe` 더블클릭
3. 검은 콘솔이 잠시 뜬 뒤 브라우저가 자동으로 `http://localhost:8501` 열림
4. 종료할 때는 콘솔 창 닫기

Python·pip 설치 불필요. 첫 실행 시 윈도우 방화벽 알림이 뜨면 "엑세스 허용" 클릭.

## 오행 매핑

- **천간**: 갑을(목) · 병정(화) · 무기(토) · 경신(금) · 임계(수)
- **지지**: 인묘(목) · 사오(화) · 진술축미(토) · 신유(금) · 자해(수)
