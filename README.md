# 울릉트립 (ULTrip)

AI 기반 울릉도 여행 추천 챗봇. 질문을 받으면 RAG로 관광지, 음식점 등을 검색해 여행 코스를 추천한다.

## 소개

사용자가 자연어로 여행 조건(일수, 취향 등)을 물으면, 검색 → 일정 배분 → 답변 생성 3단계를 거쳐 실제 동선이 반영된 여행 코스를 추천한다.

## 주요 기능

- 관광지·음식점 벡터 검색 (관련도 순)
- 각도 기반 클러스터링 + 2-Opt로 일자별 실제 동선 생성
- 시간 예산(하루 6시간)을 고려한 코스 구성 + 식당 1곳 자동 배정
- Gemini 기반 자연어 코스 설명
- 실시간 날씨 반영 (강수확률 기반 실내외 배치 조정)
- 카카오모빌리티 기반 실제 차량 경로 계산 및 지도 표기
- 주차장 안내, 육지→울릉도 교통편 안내(항로 비교)

## 아키텍처

```
사용자 질문
   │
   ▼
[검색]        retrieve.py   — 질문 임베딩 → Chroma에서 관광지+음식점 관련도 순 후보 반환
   ▼
[일정 배분]   itinerary.py  — 각도 기반 클러스터링 + 2-Opt + 시간 예산 관리 (LLM 미사용)
   ▼
[답변 생성]   generate.py   — 확정된 일정을 Gemini가 자연어로 서술
   ▼
graph.py (LangGraph StateGraph) — 위 3단계 순차 연결
   ▼
app.py (Streamlit UI) — 카카오맵 시각화
```


## 기술 스택

- **언어/런타임**: Python 3.11
- **오케스트레이션**: LangGraph (StateGraph)
- **벡터DB**: Chroma (로컬)
- **DB**: Firestore
- **LLM/임베딩**: Gemini API (`gemini-embedding-001`, `gemini-3.1-flash-lite`)
- **UI**: Streamlit
- **지도**: 카카오맵 SDK
- **외부 API**: 카카오 로컬 API(지오코딩), 카카오모빌리티(길찾기), 기상청 API허브(단기예보)

## 프로젝트 구조

```
ULTrip/
├── .streamlit/
├── data/
│   ├── processed/               # 가공된 JSON (tourist_spots, restaurants, related_spots, access_routes)
│   └── raw/                     # 원본 CSV (related_spots/, search_ranking_*.csv)
├── src/
│   ├── chroma_db/               # 로컬 벡터DB (git 미포함)
│   ├── 01_seed_firestore.ipynb  # Firestore에 원본 데이터 업로드
│   ├── 02_geocode_spots.py      # 주소 → 좌표 지오코딩
│   ├── 03_build_vectorstore.py  # Firestore → Chroma 임베딩
│   ├── 04_load_search_rank.py   # 검색순위 CSV → Firestore 병합
│   ├── 05_build_related_spots.py # 연관 관광지 CSV → 정적 JSON 생성
│   ├── generate.py              # 자연어 답변 생성
│   ├── geo.py                   # 공용 거리 계산 유틸
│   ├── graph.py                 # LangGraph 파이프라인 구성
│   ├── itinerary.py             # 일자별 코스 배분 로직
│   ├── parking.py               # 주차장 안내
│   ├── parse_route_intent.py    # 교통편 질문 의도 분류
│   ├── parse_trip_days.py       # 여행 일수 파싱 (정규식)
│   ├── retrieve.py              # 벡터 검색
│   ├── route_info_view.py       # 교통편 안내 화면
│   ├── route.py                 # 카카오모빌리티 실제 차량 경로
│   ├── tour_api_related.py      # 한국관광공사 API 탐색용 테스트 스크립트(파이프라인 미연결)
│   ├── weather_banner.py        # 날씨 배너 UI
│   └── weather.py               # 날씨 반영
├── .env                          # API 키 모음 (git 미포함)
├── .gitignore
├── app.py                        # Streamlit 진입점 (초기화면/계획화면/교통정보화면)
├── README.md
└── requirements.txt
```


## 시작하기

### 1. 사전 준비

- Python 3.11
- Firebase 프로젝트 + 서비스 계정 키(JSON)
- API 키 발급: Gemini API, 카카오 REST API(로컬/모빌리티 공용), 기상청 API허브

### 2. 환경변수 (`.env`)

```
FIREBASE_KEY_PATH=      # firebase-key.json 경로
GEMINI_API_KEY=
KAKAO_REST_API_KEY=     # 카카오 로컬 API + 카카오모빌리티 공용
KMA_API_KEY=            # 기상청 API허브 인증키
TOUR_API_KEY=           # 한국관광공사 API (현재 파이프라인 미사용, 탐색용 스크립트에서만 사용)
```


### 3. 설치

```bash
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 4. 데이터 파이프라인 실행 (최초 1회, 순서대로)

```bash
# 01_seed_firestore.ipynb 실행 (Jupyter)
python 02_geocode_spots.py
python 03_build_vectorstore.py
python 04_load_search_rank.py
python 05_build_related_spots.py
```

### 5. 앱 실행

```bash
streamlit run src/app.py
```

## TODO

- 지오코딩 결과 정확도 미검증 (애매한 주소는 검색 실패/부정확 가능)
- 일부 관광지 도착 경로탐색 실패 케이스 있음 (도로 없는 지점)
- `search_rank`(검색순위)는 Firestore에 저장은 됐으나 `retrieve.py`/`itinerary.py` 로직에는 아직 미반영
- 연관 관광지 데이터(`related_spots.json`)도 일정 배분 가중치로는 아직 미반영, 향후 2차 보정 로직으로 확장 예정
- 카카오모빌리티 실제 차량 경로는 일정 배분·지도 렌더링 모두에서 우선 시도하되, 실패 시 직선거리로 대체
- `accommodations`/`transportation`/`course_meta` 컬렉션은 스키마 설계만 완료, 실제 데이터/코드 미구현