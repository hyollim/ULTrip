"""
itinerary.py

retrieve.py가 반환한 관련도 순 후보 리스트를 받아서
지정된 여행 일수만큼 날짜별 분배

- 분배 로직은 LLM 미사용 => LLM은 그 결과를 설명하는 역할만 # TODO 추후 논의 필요
- 거리, 시간은 haversine 직선거리 기반 추정치. 실제 차량 기반x # TODO 논의 필요

로직)
1. 관광지/음식점 리스트 분리
2. 해당일의 첫 장소는 관련도 상위 후보들끼리 서로 얼마나 연관 관광지로 이어지는지 계산해서, 가장 중심에 가까운 곳으로 시작
3. 남은 후보 중 거리+연관 관광지 순위를 종합해서 다음 장소 이어붙임
4. 종합 점수가 비슷한 후보가 여럿이면, 그중 검색순위가 더 높은 곳을 선택
5. 네 가지를 계산해 하루 예산을 넘기면 멈춤 - 관광 시간 예산(6시간), 장소당 체류 시간(1시간), 이동 평균 속도(30km/h), 좌표 기반 실제 이동시간
6. 모든 일자에 분배가 끝나면 그날 동선과 가까운 음식점을 점심/저녁으로 자동 배정

Input: retrieve.py의 retrieve_spot()이 반환한 후보 리스트, 여행 일수(trip_days), related_spots.json 의 연관 관광지 데이터
Output: 일자별로 묶인 일정 [{"day": 1, "spots": [...], "lunch": {...}, "dinner": {...}}, ...]
"""

import json
import os
from geo import haversine_km

# ================================================================================
DAILY_BUDGET_MIN = 360    # 하루 관광 시간 예산(분 단위) - 이동+체류 시간. 식사 시간은 별도
VISIT_MIN_PER_SPOT = 60 # 관광지 한 곳에 머무르는 시간(분)  
AVG_SPEED_KMH = 30  # 이동 평균 속도 - TODO 논의 필요

COVISIT_WEIGHT_KM = 0.0 # 연관순위 1위 조합에 줄 최대 가중치(km 환산)  - TODO 데이터 추가한 결과 보고 점수 설정하기  
COVISIT_MAX_RANK = 10 # 최대 연관순위 (이 순위보다 밖이면 가중치 0)
TIE_THRESHOLD_KM = 0.0 # 검색순위를 반영할 경계치 - 이 이내이면 동점으로 보고 검색순위로 결정 - TODO 데이터 추가한 결과 보고 점수 설정하기  
FIRST_PICK_POOL_SIZE = 3 
# ================================================================================

_RELATED_SPOTS_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "data", "processed", "related_spots.json"
)
with open(_RELATED_SPOTS_PATH, encoding="utf-8") as f:
    _RELATED_SPOTS_MAP: dict[str, list[dict]] = json.load(f)


def _normalize(name: str) -> str:
    return name.replace(" ", "").strip()

# 위도/경도 존재 여부 확인
def _has_coords(item: dict) -> bool:
    meta = item["metadata"]
    return bool(meta.get("latitude")) and bool(meta.get("longitude"))

# a, b 사이의 직선거리(km)
def _distance_km(a: dict, b: dict) -> float:
    if not _has_coords(a) or not _has_coords(b):
        return 0.0 
    ma, mb = a["metadata"], b["metadata"]
    return haversine_km(ma["latitude"], ma["longitude"], mb["latitude"], mb["longitude"])


def _search_rank(item: dict) -> int | None:
    rank = item["metadata"].get("search_rank")
    return rank if isinstance(rank, int) else None

def _covisit_bonus(current: dict, candidate: dict) -> float:
    """
    current -> candidate 조합이 연관 관광지 데이터에서 몇 위인지 찾아 km 단위 가중치로 환산
    순위 높을수록 가중치가 크고, COVISIT_MAX_RANK 밖이면 0
    """
    related_list = _RELATED_SPOTS_MAP.get(_normalize(current["metadata"]["name"]), [])
    candidate_name = _normalize(candidate["metadata"]["name"])

    for related in related_list:
        if _normalize(related["name"]) == candidate_name:
            rank = related["rank"]
            if rank > COVISIT_MAX_RANK:
                return 0.0
            return COVISIT_WEIGHT_KM * (COVISIT_MAX_RANK - rank + 1) / COVISIT_MAX_RANK

    return 0.0

def _combined_score(current: dict, candidate: dict) -> float:
    return _distance_km(current, candidate) - _covisit_bonus(current, candidate)

def _pick_best_candidate(current: dict, pool: list[dict]) -> dict:
    """ 남은 후보 중 종합 점수(거리-연관성 가중치)가 가장 좋은 곳을 고른다. 점수가 동점 처리 된 경우 검색 순위가 더 좋은 곳을 최종 선택"""
    scored = [(s, _combined_score(current, s)) for s in pool]
    best_score = min(score for _, score in scored)
    tied = [s for s, score in scored if score - best_score <= TIE_THRESHOLD_KM]

    if len(tied) == 1:
        return tied[0]

    tied.sort(key=lambda s: (_search_rank(s) is None, _search_rank(s) or 0))
    return tied[0]

# 첫 방문지 선택 함수
def _pick_first_spot(spots: list[dict]) -> dict:
    """
    관련도 상위 FIRST_PICK_POOL_SIZE개 후보들끼리
    서로 얼마나 연관 관광지로 이어지는지를 계산해서(연결성), 그중 가장 중심에 가까운 곳을 선택
    
    연결성 점수 계산 공식)
    pool = 관련도 상위 FIRST_PICK_POOL_SIZE개 후보
    pool 안의 후보 A에 대해:
        연결성(A) = Σ[_covisit_bonus(A, B) + _covisit_bonus(B, A)] (B는 A를 제외한 pool의 모든 후보)
    """
    pool = spots[:FIRST_PICK_POOL_SIZE]

    def _connectivity(spot: dict) -> float:
        return sum(
            _covisit_bonus(spot, other) + _covisit_bonus(other, spot)
            for other in pool if other is not spot
        )

    scored = [(s, _connectivity(s)) for s in pool]
    best_spot, best_score = max(scored, key=lambda x: x[1])
    chosen = best_spot if best_score > 0 else pool[0]
    spots.remove(chosen)
    return chosen


def _pop_nearest(current: dict, pool: list[dict]) -> dict:
    """
    후보리스트(pool)에서 current와 가장 가까운 항목 찾아서 꺼내고, 해당 항목 반환
    """
    nearest = min(pool, key=lambda item: _distance_km(current, item))
    pool.remove(nearest)
    return nearest


def _pop_nearest_meal(day_spots: list[dict], pool: list[dict]) -> dict | None:
    """
    해당일에 방문하는 관광지 중 첫 번째 관광지와 가장 가까운 음식점을 음식점 후보에서 꺼내서 반환
    - 점심, 저녁을 동선 어디에 넣을 지는 app.py의 build_day_route()에서 셜정. 여기서는 일단 출발점과 가까운 식당으로 고려
    # TODO 로직 고도화 고려 (저녁 관광지 가까이에..)
    """
    if not pool or not day_spots:
        return None
    return _pop_nearest(day_spots[0], pool)


def plan_itinerary(candidates: list[dict], trip_days: int) -> list[dict]:
    """
    후보 리스트를 받아 일자별 일정으로 분배
    """
    spots = [c for c in candidates if c["type"] == "tourist_spots"]
    restaurants = [c for c in candidates if c["type"] == "restaurants"]

    itinerary = []
    for day_num in range(1, trip_days + 1):
        if not spots:
            break
        
        # 관광지를 일수로 균등하게 나눔 (상한은 시간 로직에서 설정)
        days_left = trip_days - day_num +1
        target_count = -(-len(spots) // days_left)

        current = _pick_first_spot(spots)
        day_spots = [current]
        elapsed_min = VISIT_MIN_PER_SPOT

        # target_count와 DAILY_BUDGET_MIN을 모두 만족하는 조건에서 가까운 곳을 순서대로 이어붙임
        while spots and len(day_spots) < target_count:
            candidate = _pick_best_candidate(current, spots)
            travel_min = (_distance_km(current, candidate) / AVG_SPEED_KMH) * 60

            if elapsed_min + travel_min + VISIT_MIN_PER_SPOT > DAILY_BUDGET_MIN:
                break

            spots.remove(candidate)
            day_spots.append(candidate)
            current = candidate
            elapsed_min += travel_min + VISIT_MIN_PER_SPOT

        # 동선과 가까운 음식점을 점심, 저녁으로 배정
        lunch = _pop_nearest_meal(day_spots, restaurants)
        dinner = _pop_nearest_meal(day_spots, restaurants)

        itinerary.append({
            "day": day_num,
            "spots": day_spots,
            "lunch": lunch,
            "dinner": dinner,
        })
 
    return itinerary



if __name__ == "__main__":
    from retrieve import retrieve_spots

    test_query = "2박 3일 관광지 추천해줘"
    candidates = retrieve_spots(test_query)
    itinerary = plan_itinerary(candidates, trip_days=3)

    print(f"질문: {test_query}\n")
    for day in itinerary:
        print(f"[Day {day['day']}]")
        spots = day["spots"]

        for i, spot in enumerate(spots):
            meta = spot["metadata"]
            print(f"  {i+1}. {spot['name']} (search_rank: {meta.get('search_rank')})")

            if i > 0:
                prev = spots[i - 1]
                dist = _distance_km(prev, spot)
                bonus = _covisit_bonus(prev, spot)
                combined = dist - bonus
                print(
                    f"      : {prev['name']} → {spot['name']}: "
                    f"거리 {dist:.2f}km, 연관 가중치 {bonus:.2f}km, "
                    f"종합점수 {combined:.2f}km"
                    + ("  ← 연관성이 순서에 영향 줬을 가능성" if bonus > 0 else "")
                )

        if day["lunch"]:
            print(f"  점심: {day['lunch']['name']}")
        if day["dinner"]:
            print(f"  저녁: {day['dinner']['name']}")
        print()