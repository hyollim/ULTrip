# 울릉트립 (ULTrip)

여행 일수와 취향을 자연어로 입력하면 울릉도 관광지와 음식점을 검색하고, 일자별 방문 순서와 이동 경로를 추천하는 Streamlit 서비스.

> 2박 3일 동안 전망 좋은 관광지와 식당을 추천해줘

**담당 범위** — 관광지, 음식점, 교통 자료를 조사하고 정리. Firestore에서 Chroma로 이어지는 데이터 파이프라인과 RAG 검색, 일자별 일정 배분, 지도와 날씨, 교통 안내 화면을 설계하고 구현.

## 시스템 아키텍처

```mermaid
flowchart TD
    A["관광지, 음식점 JSON"] --> B["Firestore / 시드와 좌표 보강"]
    B --> C["Gemini 임베딩 → 로컬 Chroma"]
    U["Streamlit / 자연어 질문"] --> R["질문 임베딩 → 관광지, 음식점 검색"]
    C --> R
    R --> P["일정 배분 / Angular Sweep, 2-Opt"]
    P --> G["Gemini / 확정된 일정 설명"]
    G --> V["일자별 목록 / 지도 / 상세 정보 / 날씨"]
    U -->|"교통편 질문"| T["교통 경로 JSON → 항로 비교"]
```

LangGraph로 검색, 일정 배분, 답변 생성을 순서대로 연결. `retrieve.py`는 질문을 임베딩하고 Chroma에서 관광지와 음식점 후보를 관련도순으로 반환. `itinerary.py`는 후보와 여행 일수를 받아 LLM 호출 없이 일정과 방문 순서를 계산. `generate.py`는 확정된 일정으로 안내 문장을 생성. 교통편 질문은 별도 분기에서 정적 JSON을 읽어 육지에서 울릉도로 가는 경로를 비교.

## 일정 배분과 경로 최적화

| 단계 | 접근 방식 |
| --- | --- |
| 초기 근접 배분 | 가까운 장소를 같은 날에 배정. |
| K-Medoids | 대표 장소를 기준으로 권역을 분할. 빈 클러스터가 생기면 대표점 수가 줄어 요청 일수와 권역 수가 어긋나는 문제 발생. |
| Angular Sweep | 관광지 좌표의 중심을 구하고 각도순으로 정렬한 뒤 여행 일수에 맞춰 연속 구간으로 분할. 가장 남쪽 권역을 1일차로 두고 나머지 권역의 각도 순서를 유지하는 현재 방식. |

각 일자의 관광지 방문 순서는 2-Opt로 부분 구간을 뒤집어 이동 비용이 줄어드는 경우에 갱신. 이동 시간과 장소당 60분의 체류 시간을 합산해 하루 360분 예산으로 관광지를 배분. 후보가 있으면 당일 동선의 중간 지점과 가까운 식당 한 곳을 골라 추가 이동이 적은 위치에 삽입.

일정 계산은 카카오모빌리티의 도로 거리, 시간을 우선 사용. 키가 없거나 경로 계산이 실패하면 Haversine 직선거리와 평균 속도를 바탕으로 이동 비용을 추정. 지도에서도 차량 경로를 얻지 못한 일자는 직선 연결을 점선으로 표시. 거리는 직선거리 추정치로 표기.

## 기술 스택과 구조

- **앱과 워크플로** — Python, Streamlit, LangGraph
- **검색과 생성** — Chroma, Gemini `gemini-embedding-001`, `gemini-3.1-flash-lite`
- **데이터 준비** — Firestore, 카카오 로컬 API 지오코딩
- **지도와 외부 연동** — 카카오맵 SDK, 카카오모빌리티 길찾기, 기상청 API허브 단기예보

```text
ULTrip/
├── app.py                        # Streamlit 진입점
├── .streamlit/config.toml
├── .env.example
├── requirements.txt
├── data/processed/
│   ├── tourist_spots.json
│   ├── restaurants.json
│   └── access_routes.json
└── src/
    ├── 01_seed_firestore.ipynb  # Firestore 시드
    ├── 02_geocode_spots.py      # 주소에서 좌표 보강
    ├── 03_build_vectorstore.py  # Firestore → Gemini 임베딩 → Chroma
    ├── 04_load_search_rank.py   # 선택 단계 / 검색순위 CSV 병합
    ├── 05_build_related_spots.py # 선택 단계 / 연관 관광지 CSV 가공
    ├── graph.py, retrieve.py, itinerary.py, generate.py
    ├── geo.py, route.py, parking.py, route_info_view.py
    ├── parse_route_intent.py, parse_trip_days.py
    ├── weather.py, weather_banner.py
    └── tour_api_related.py      # 한국관광공사 API 탐색
```

## 설치와 환경변수

저장소 루트에서 Python 3.11 이상으로 가상환경 생성. 아래 명령은 macOS와 Linux 기준.

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

| 환경변수 | 사용 범위 |
| --- | --- |
| `GEMINI_API_KEY` | 인덱스 구축, 앱의 질문 임베딩과 답변 생성 |
| `FIREBASE_KEY_PATH` | 데이터 구축용 Firestore 서비스 계정 JSON의 로컬 절대 경로 |
| `KAKAO_JS_KEY` | 카카오맵 표시. 카카오 앱 설정에 실행 주소 등록 필요 |
| `KAKAO_REST_API_KEY` | 지오코딩, 주차장 검색과 카카오모빌리티 차량 경로 |
| `KMA_API_KEY` | 기상청 단기예보와 강수확률 반영 |
| `TOUR_API_KEY` | 선택 항목. `src/tour_api_related.py`의 API 탐색 |

## 로컬 검색 인덱스 재구축

1. 테스트용 Firestore 프로젝트를 준비하고 서비스 계정 JSON 경로를 `FIREBASE_KEY_PATH`에 설정. 시드와 지오코딩 결과는 해당 Firestore 프로젝트에 저장.
2. Jupyter 환경이 없다면 같은 가상환경에서 `python -m pip install jupyterlab`을 실행. 노트북의 상대 데이터 경로는 `src/` 기준. `src/01_seed_firestore.ipynb`를 열어 `collections_to_upload`의 `tourist_spots` 항목도 활성화한 뒤 실행. 초기 설정에서 활성화된 컬렉션은 `restaurants`.
3. 좌표가 필요한 경우 `src/02_geocode_spots.py`의 `collections_to_geocode`에 `tourist_spots`와 `restaurants`가 모두 포함되도록 로컬에서 설정한 뒤 실행. 초기 설정에서 활성화된 컬렉션은 `restaurants`. 카카오 로컬 API 키가 필요하며, 반영된 좌표를 확인.
4. 아래 명령으로 두 컬렉션을 임베딩. 결과는 `src/chroma_db/`에 저장. 기존 인덱스의 자료 범위가 다르면 깨끗한 로컬 디렉터리에서 구축.

```bash
python src/02_geocode_spots.py
python src/03_build_vectorstore.py tourist_spots restaurants
python -m streamlit run app.py
```

기본 검색과 일정 추천에는 저장소의 관광지와 음식점 JSON을 사용. `04_load_search_rank.py`와 `05_build_related_spots.py`는 별도 CSV가 있을 때 실행하는 선택 단계. 교통 안내는 인덱스 구축과 별개로 `access_routes.json`에서 조회.

## 현재 구현 범위와 한계

- 일정 결과는 관광지, 식당 상세, 일자별 지도, 주차장 안내를 제공. 예보 조회에 성공하면 강수확률에 따라 실내외 방문 순서를 조정.
- 좌표가 없거나 주소가 모호한 관광지는 권역 배분과 지도 표시에 제약. 도로가 없는 지점이나 API 실패 시 직선거리와 점선 경로를 사용.
- 교통 안내는 저장된 항로, 운항, 요금 정보를 표시. 최신 운항 일정과 예약 조건은 출발 전 선사에서 확인.
- 일정 계산은 검색 후보와 지리 정보를 기준으로 수행. 검색순위와 연관 관광지 가중치, 숙소 추천, 실시간 교통 예약은 현재 구현 범위 밖.
