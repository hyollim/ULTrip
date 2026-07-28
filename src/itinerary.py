"""
itinerary.py

retrieve.py가 반환한 관련도 순 후보 리스트를 받아서
지정된 여행 일수만큼 날짜별 분배

- 분배 로직은 LLM 미사용 => LLM은 그 결과를 설명하는 역할만 # TODO 추후 논의 필요
- 거리, 시간은 haversine 직선거리 기반 추정치. 실제 차량 기반x # TODO 논의 필요

Input: retrieve.py의 retrieve_spot()이 반환한 후보 리스트, 여행 일수(trip_days)
Output: 일자별로 묶인 일정 [{"day": 1, "spots": [...], "lunch": {...}, "dinner": {...}}, ...]
"""

from geo import haversine_km

# ================================================================================
DAILY_BUDGET_MIN = 360    # 하루 관광 시간 예산(분 단위) - 이동+체류 시간. 식사 시간은 별도
VISIT_MIN_PER_SPOT = 60 # 관광지 한 곳에 머무르는 시간(분)  
AVG_SPEED_KMH = 30  # 이동 평균 속도 - TODO 논의 필요
# ================================================================================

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

        # 해당일의 시작점은 남은 후보 중 관련도 1순위
        current = spots.pop(0)
        day_spots = [current]
        elapsed_min = VISIT_MIN_PER_SPOT

        # target_count와 DAILY_BUDGET_MIN을 모두 만족하는 조건에서 가까운 곳을 순서대로 이어붙임
        while spots and len(day_spots) < target_count:
            candidate = min(spots, key=lambda s: _distance_km(current, s))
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
 
    test_query = "1박 2일 관광지 추천해줘"
    candidates = retrieve_spots(test_query)
    itinerary = plan_itinerary(candidates, trip_days=2)
 
    print(f"질문: {test_query}\n")
    for day in itinerary:
        print(f"[Day {day['day']}]")
        for spot in day["spots"]:
            print(f"  - {spot['name']}")
        if day["lunch"]:
            print(f"  점심: {day['lunch']['name']}")
        if day["dinner"]:
            print(f"  저녁: {day['dinner']['name']}")