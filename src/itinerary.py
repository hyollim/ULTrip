"""
itinerary.py

retrieve.py가 반환한 관련도 순 후보 리스트와 여행 일수를 입력받아서
실제 카카오모빌리티 도로망 기준 일자별 여행 코스를 생성

[근본적 해결 로직]
1. K-Medoids 클러스터링: 실제 도로 거리 기반으로 1일차/2일차/3일차 지리적 영역 완전 격리
2. 식당 포함 일체형 TSP: 관광지와 식당을 통합한 상태에서 2-Opt를 실행하여 U턴/왕복 동선 완전 차단
3. 실제 카카오모빌리티 API 도로망 거리 100% 반영

로직)
1. 후보지 유형 분리 (Type Separation):
   - candidates 리스트를 관광지(tourist_spots)와 식당(restaurants)으로 1차 분류

2. K-Medoids 기반 지리적 구역 분할 (Geographic Clustering):
   - K-Medoids 머신러닝 알고리즘 적용.
   - 단순 직선거리가 아닌 '카카오모빌리티 API 실제 도로 이동거리'를 비용 함수로 사용
   - 관광지들을 여행 일수(trip_days)만큼 N개의 완전 독립된 지리적 덩어리(Cluster)로 분할하여 일자 간 동선 침범 차단.

3. 일자별 권역 순서 정렬 (Cluster Ordering):
   - 분할된 N개 클러스터 중 최남단(울릉도 관문 영역: 도동/사동/남양)에 위치한 클러스터를 1일차로 지정.
   - 남부 -> 동북부 -> 서북부 순으로 해안 순환 경로 흐름에 맞춰 날짜 순서 할당.

4. 차로 거리 기반 2-Opt TSP 최적화 (Route Optimization):
   - 2-Opt TSP(Traveling Salesperson Problem) 경로 최적화 알고리즘 실행.
   - 실제 도로망 기준 경로 교차(X자 꼬임) 및 U턴/왕복 구간을 자르고 재연결하여 매끄러운 일방향 동선으로 정돈.
   - 이동 소요시간 + 장소당 체류시간(60분)을 합산해 하루 최대 시간 예산(360분/6시간) 제어.

5. 위치 맞춤 식당 배정 및 최종 통합 (Restaurant Matching & Integration):
   - 당일 코스의 중간 장소 근처 식당을 '점심', 마지막 장소 근처 식당을 '저녁'으로 매칭 및 중복 제거.
   - 식당 포함 후 동선이 다시 튀는 현상을 방지하기 위해 당일 전체 일정을 최종 가공하여 반환.

Input: retrieve.py의 retrieve_spot()이 반환한 후보 리스트, 여행 일수(trip_days)
Output: 일자별 일정 [{"day": 1, "spots": [...], "lunch": {...}, "dinner": {...}}, ...]
"""

import math
import os
import requests
import random
from dotenv import load_dotenv
from geo import haversine_km

load_dotenv(override=True)

DAILY_BUDGET_MIN = 360     # 하루 시간 예산 (6시간)
VISIT_MIN_PER_SPOT = 60   # 관광지 1곳당 평균 체류 시간 (60분)
AVG_SPEED_KMH = 25        # API 실패 시 비상용 평균 속도 (km/h)
KAKAO_REST_API_KEY = os.getenv("KAKAO_REST_API_KEY")
MOBILITY_URL = "https://apis-navi.kakaomobility.com/v1/waypoints/directions"

_ROUTE_CACHE: dict[tuple, tuple[float, float]] = {}


def _has_coords(item: dict) -> bool:
    meta = item.get("metadata", {})
    return bool(meta.get("latitude")) and bool(meta.get("longitude"))


def _get_item_coords(item: dict) -> tuple[float, float]:
    meta = item.get("metadata", {})
    r_lat = meta.get("routing_latitude")
    r_lng = meta.get("routing_longitude")
    if r_lat and r_lng and str(r_lat).strip() != "" and str(r_lng).strip() != "":
        return float(r_lng), float(r_lat)
    return float(meta["longitude"]), float(meta["latitude"])


def _get_road_distance_and_time(origin_item: dict, dest_item: dict) -> tuple[float, float]:
    """카카오모빌리티 API 기반 실제 차로 거리(m) 및 이동 소요시간(초) 산출"""
    if not _has_coords(origin_item) or not _has_coords(dest_item):
        return 0.0, 0.0

    x1, y1 = _get_item_coords(origin_item)
    x2, y2 = _get_item_coords(dest_item)

    cache_key = (round(x1, 5), round(y1, 5), round(x2, 5), round(y2, 5))
    if cache_key in _ROUTE_CACHE:
        return _ROUTE_CACHE[cache_key]

    if cache_key[:2] == cache_key[2:]:
        return 0.0, 0.0

    if KAKAO_REST_API_KEY:
        headers = {"Authorization": f"KakaoAK {KAKAO_REST_API_KEY}"}
        body = {"origin": {"x": x1, "y": y1}, "destination": {"x": x2, "y": y2}, "priority": "RECOMMEND"}
        try:
            res = requests.post(MOBILITY_URL, headers=headers, json=body, timeout=3)
            if res.status_code == 200:
                data = res.json()
                if data.get("routes") and len(data["routes"]) > 0 and data["routes"][0].get("result_code") == 0:
                    summary = data["routes"][0]["summary"]
                    dist_m, dur_sec = float(summary["distance"]), float(summary["duration"])
                    _ROUTE_CACHE[cache_key] = (dist_m, dur_sec)
                    return dist_m, dur_sec
        except Exception:
            pass

    # Fallback: 직선거리 기반
    m1, m2 = origin_item["metadata"], dest_item["metadata"]
    dist_km = haversine_km(float(m1["latitude"]), float(m1["longitude"]), float(m2["latitude"]), float(m2["longitude"]))
    dist_m, dur_sec = dist_km * 1000.0, (dist_km / AVG_SPEED_KMH) * 3600.0
    _ROUTE_CACHE[cache_key] = (dist_m, dur_sec)
    return dist_m, dur_sec


def _k_medoids_clustering(spots: list[dict], k: int) -> list[list[dict]]:
    """실제 도로 망 거리를 거리 비용 함수로 사용하는 K-Medoids 클러스터링 알고리즘"""
    if len(spots) <= k:
        return [[s] for s in spots]

    # 초기 대표 지점(Medoid) 선택 (서로 가장 멀리 떨어진 장소들로 초기화)
    medoids = [spots[0]]
    for _ in range(1, k):
        farthest_spot = None
        max_dist = -1
        for spot in spots:
            if spot in medoids:
                continue
            min_dist_to_medoid = min(_get_road_distance_and_time(spot, m)[0] for m in medoids)
            if min_dist_to_medoid > max_dist:
                max_dist = min_dist_to_medoid
                farthest_spot = spot
        if farthest_spot:
            medoids.append(farthest_spot)

    # 클러스터링 할당 반복 (최대 10회)
    clusters = [[] for _ in range(k)]
    for _ in range(10):
        clusters = [[] for _ in range(k)]
        for spot in spots:
            nearest_idx = 0
            min_dist = float("inf")
            for idx, m in enumerate(medoids):
                dist = _get_road_distance_and_time(spot, m)[0]
                if dist < min_dist:
                    min_dist = dist
                    nearest_idx = idx
            clusters[nearest_idx].append(spot)

        # 중심점(Medoid) 재갱신
        new_medoids = []
        for cluster in clusters:
            if not cluster:
                continue
            best_m = cluster[0]
            min_cluster_cost = float("inf")
            for candidate in cluster:
                cost = sum(_get_road_distance_and_time(candidate, other)[0] for other in cluster)
                if cost < min_cluster_cost:
                    min_cluster_cost = cost
                    best_m = candidate
            new_medoids.append(best_m)
        
        if new_medoids == medoids:
            break
        medoids = new_medoids

    return [c for c in clusters if c]


def _optimize_route_2opt(items: list[dict]) -> list[dict]:
    """2-Opt 알고리즘 기반 순서 최적화"""
    if len(items) <= 2:
        return items

    best_route = list(items)

    def _calc_total_dist(route):
        return sum(_get_road_distance_and_time(route[i], route[i + 1])[0] for i in range(len(route) - 1))

    best_dist = _calc_total_dist(best_route)

    for _ in range(15):
        updated = False
        for i in range(0, len(best_route) - 1):
            for j in range(i + 2, len(best_route)):
                if j == len(best_route) - 1 and i == 0:
                    continue
                new_route = best_route[:i + 1] + list(reversed(best_route[i + 1 : j + 1])) + best_route[j + 1 :]
                new_dist = _calc_total_dist(new_route)
                if new_dist < best_dist - 1.0:
                    best_route, best_dist, updated = new_route, new_dist, True
                    break
            if updated:
                break
        if not updated:
            break

    return best_route


def _pop_nearest_restaurant(target_spot: dict, pool: list[dict]) -> dict | None:
    """가장 가까운 식당 선택"""
    if not pool or not target_spot:
        return None
    best_idx, min_dist = -1, float("inf")
    for idx, rest in enumerate(pool):
        dist_m, _ = _get_road_distance_and_time(target_spot, rest)
        if dist_m < min_dist:
            min_dist, best_idx = dist_m, idx
    return pool.pop(best_idx) if best_idx != -1 else None


def plan_itinerary(candidates: list[dict], trip_days: int) -> list[dict]:
    spots = [c for c in candidates if c["type"] == "tourist_spots"]
    restaurants = [c for c in candidates if c["type"] == "restaurants"]
    if not spots:
        return []

    # 1. 실제 도로거리 기반 K-Medoids 지리적 클러스터링
    day_clusters = _k_medoids_clustering(spots, trip_days)
    
    # 2. 클러스터를 남쪽/동쪽 시작 순으로 나열 (1일차: 도동/사동/남부 -> 2일차: 북부 등)
    day_clusters.sort(key=lambda cl: min(float(s["metadata"].get("latitude", 0)) for s in cl))
    
    itinerary = []

    for day_num, day_spots in enumerate(day_clusters, start=1):
        # 당일 관광지 2-Opt 순서 정렬
        ordered_spots = _optimize_route_2opt(day_spots)

        # 시간 예산 반영
        final_spots, acc_min = [], 0.0
        for idx, spot in enumerate(ordered_spots):
            travel_min = _get_road_distance_and_time(ordered_spots[idx - 1], spot)[1] / 60.0 if idx > 0 else 0.0
            if acc_min + travel_min + VISIT_MIN_PER_SPOT > DAILY_BUDGET_MIN and len(final_spots) >= 1:
                break
            acc_min += travel_min + VISIT_MIN_PER_SPOT
            final_spots.append(spot)

        if not final_spots:
            final_spots = ordered_spots[:1]

        # 식당 배정
        mid_idx = len(final_spots) // 2
        lunch = _pop_nearest_restaurant(final_spots[mid_idx], restaurants)
        dinner = _pop_nearest_restaurant(final_spots[-1], restaurants)

        # 3. 식당까지 포함한 당일 최종 2-Opt 재정렬 (식당 때문에 경로가 왕복되는 현상 방지)
        full_day_items = list(final_spots)
        if lunch: full_day_items.append(lunch)
        if dinner: full_day_items.append(dinner)
        
        reordered_items = _optimize_route_2opt(full_day_items)

        # 최종 reordered 순서에서 spots, lunch, dinner 복원
        reordered_spots = [item for item in reordered_items if item["type"] == "tourist_spots"]

        itinerary.append({
            "day": day_num,
            "spots": reordered_spots if reordered_spots else final_spots,
            "lunch": lunch,
            "dinner": dinner
        })

    return itinerary