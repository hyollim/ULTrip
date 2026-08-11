"""
itinerary.py

retrieve.py가 반환한 관련도 순 후보 리스트와 여행 일수를 입력받아서
실제 카카오모빌리티 도로망 기준 일자별 여행 코스를 생성

[핵심 로직 - 2026-08 개정]
울릉도는 해안 순환도로 하나로 연결된 '고리형(ring)' 지형이다.
이런 지형에서는 K-Medoids 같은 일반 클러스터링보다,
섬 중심점 기준 각도(방위각)로 정렬한 뒤 연속 구간으로 나누는
'각도 스윕(angular sweep)' 방식이 훨씬 안전하다 — 정의상 연속 구간은
서로 교차할 수 없기 때문에 일자 간 동선이 겹치는 문제(zigzag)가
알고리즘적으로 원천 차단된다.

(구 버전은 K-Medoids를 사용했으나, 클러스터가 비었을 때 medoid 개수가
조용히 줄어드는 버그가 있어 k=3으로 요청해도 실질적으로 2개 권역으로
수렴해 날짜 간 동선이 섞이는 문제가 있었다. 이번 개정에서 제거함.)

로직)
1. 후보지 유형 분리: candidates를 관광지(tourist_spots)와 식당(restaurants)으로 분류

2. 각도 스윕 기반 지리적 구역 분할 (Angular Sweep Clustering):
   - 전체 관광지의 중심점(centroid)을 계산
   - 중심점 기준 각 관광지의 각도를 계산해 각도순으로 정렬
   - 여행 일수(trip_days)만큼 연속 구간으로 균등 분할
     → 각 구간은 섬 둘레의 '연속된 호(arc)'이므로 날짜 간 동선이 교차하지 않음

3. 일자별 권역 순서 정렬:
   - 각 구간(클러스터)의 평균 위도가 가장 낮은(최남단, 도동/사동/남양 관문 권역) 구간을 1일차로 지정
   - 이후 각도 순서를 그대로 유지한 채 회전만 시켜 남부 -> 동/서 순으로 자연스럽게 이어지도록 함
     (재정렬이 아니라 회전이므로 연속 구간 성질이 유지됨)

4. 차로 거리 기반 2-Opt TSP 미세 최적화:
   - 이미 각도순으로 정렬돼 대체로 좋은 순서지만, 국지적인 교차만 2-Opt로 다듬음
   - 이동 소요시간 + 장소당 체류시간(60분)을 합산해 하루 최대 시간 예산(360분/6시간) 제어

5. 식당 배정 (하루 1곳으로 단순화):
   - 당일 동선의 중간 지점에서 가장 가까운 식당 1곳을 선택
   - '끝에 붙이기'가 아니라 동선상 우회 거리가 최소가 되는 위치에 끼워넣어(cheapest insertion)
     식당 때문에 동선이 다시 튀는 현상을 방지

Input: retrieve.py의 retrieve_spot()이 반환한 후보 리스트, 여행 일수(trip_days)
Output: 일자별 일정 [{"day": 1, "spots": [...], "lunch": {...}, "dinner": None}, ...]
        (dinner는 항상 None으로 유지 — 다운스트림 스키마 호환을 위해 필드는 남겨둠)
"""

import math
import os
import requests
from dotenv import load_dotenv
from geo import haversine_km

load_dotenv(override=True)

DAILY_BUDGET_MIN = 360     # 하루 시간 예산 (6시간)
VISIT_MIN_PER_SPOT = 60    # 관광지 1곳당 평균 체류 시간 (60분)
AVG_SPEED_KMH = 25         # API 실패 시 비상용 평균 속도 (km/h)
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
    """카카오모빌리티 API 기반 실제 차로 거리(m) 및 이동 소요시간(초) 산출.
    API 키가 없거나 호출이 실패하면(쿼터 초과 포함) 직선거리 기반으로 자동 대체된다."""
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


def _angular_sweep_clustering(spots: list[dict], k: int) -> list[list[dict]]:
    """
    울릉도처럼 순환도로로 연결된 '고리형' 지형에 최적화된 클러스터링.
    전체 중심점 기준 각도로 정렬 후 연속 구간(호)으로 균등 분할한다.
    연속 구간이므로 클러스터끼리 지리적으로 교차하지 않는 것이 알고리즘적으로 보장된다.
    """
    coord_spots = [s for s in spots if _has_coords(s)]
    no_coord_spots = [s for s in spots if not _has_coords(s)]

    if len(coord_spots) <= k:
        clusters = [[s] for s in coord_spots]
        while len(clusters) < k:
            clusters.append([])
        if no_coord_spots:
            if not clusters:
                clusters.append([])
            clusters[0].extend(no_coord_spots)
        return [c for c in clusters if c]

    lats = [float(s["metadata"]["latitude"]) for s in coord_spots]
    lngs = [float(s["metadata"]["longitude"]) for s in coord_spots]
    center_lat, center_lng = sum(lats) / len(lats), sum(lngs) / len(lngs)

    def bearing(s: dict) -> float:
        lat, lng = float(s["metadata"]["latitude"]), float(s["metadata"]["longitude"])
        return math.atan2(lng - center_lng, lat - center_lat)

    ordered = sorted(coord_spots, key=bearing)

    n = len(ordered)
    base_size, remainder = n // k, n % k
    clusters, idx = [], 0
    for i in range(k):
        size = base_size + (1 if i < remainder else 0)
        clusters.append(ordered[idx: idx + size])
        idx += size

    if no_coord_spots and clusters:
        clusters[0].extend(no_coord_spots)  # 좌표 없는 항목은 1번 구간에 붙이고 이후 시간예산 단계에서 자연 처리

    return [c for c in clusters if c]


def _rotate_to_start_from_south(clusters: list[list[dict]]) -> list[list[dict]]:
    """연속 구간 순서(=교차 없음)는 유지한 채, 최남단(관문 권역) 구간이 1일차가 되도록 회전만 한다."""
    if not clusters:
        return clusters

    def avg_lat(cluster: list[dict]) -> float:
        lats = [float(s["metadata"]["latitude"]) for s in cluster if _has_coords(s)]
        return sum(lats) / len(lats) if lats else 999.0

    start_idx = min(range(len(clusters)), key=lambda i: avg_lat(clusters[i]))
    return clusters[start_idx:] + clusters[:start_idx]


def _optimize_route_2opt(items: list[dict]) -> list[dict]:
    """2-Opt 알고리즘 기반 순서 최적화 (이미 각도순으로 정렬돼 대체로 좋은 순서이므로, 국지적 교차만 다듬는 역할)"""
    if len(items) <= 2:
        return items

    best_route = list(items)

    def _calc_total_dist(route):
        return sum(_get_road_distance_and_time(route[i], route[i + 1])[0] for i in range(len(route) - 1))

    best_dist = _calc_total_dist(best_route)

    for _ in range(15):
        updated = False
        for i in range(-1, len(best_route) - 1):
            seg_start = i + 1
            for j in range(seg_start + 1, len(best_route)):
                if i == -1 and j == len(best_route) - 1:
                    continue  # 전체 구간을 통째로 뒤집는 건 대칭이라 의미 없음(무한루프 방지용)
                prefix = best_route[:seg_start]
                reversed_seg = list(reversed(best_route[seg_start: j + 1]))
                new_route = prefix + reversed_seg + best_route[j + 1:]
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
    """가장 가까운 식당 선택 (pool에서 제거해 다른 날짜와 중복 추천되지 않게 함)"""
    if not pool or not target_spot:
        return None
    best_idx, min_dist = -1, float("inf")
    for idx, rest in enumerate(pool):
        dist_m, _ = _get_road_distance_and_time(target_spot, rest)
        if dist_m < min_dist:
            min_dist, best_idx = dist_m, idx
    return pool.pop(best_idx) if best_idx != -1 else None


def _insert_at_best_position(route: list[dict], extra_item: dict) -> list[dict]:
    """extra_item(식당 등)을 route 안에서 우회 거리가 가장 적게 늘어나는 위치에 끼워넣는다 (cheapest insertion)"""
    if not route:
        return [extra_item]

    best_idx, best_cost = len(route), float("inf")
    for i in range(len(route) + 1):
        if i == 0:
            cost = _get_road_distance_and_time(extra_item, route[0])[0]
        elif i == len(route):
            cost = _get_road_distance_and_time(route[-1], extra_item)[0]
        else:
            prev_item, next_item = route[i - 1], route[i]
            d_direct = _get_road_distance_and_time(prev_item, next_item)[0]
            d_via = _get_road_distance_and_time(prev_item, extra_item)[0] + _get_road_distance_and_time(extra_item, next_item)[0]
            cost = d_via - d_direct
        if cost < best_cost:
            best_cost, best_idx = cost, i

    new_route = route[:]
    new_route.insert(best_idx, extra_item)
    return new_route


def plan_itinerary(candidates: list[dict], trip_days: int) -> list[dict]:
    spots = [c for c in candidates if c["type"] == "tourist_spots"]
    restaurants = [c for c in candidates if c["type"] == "restaurants"]
    if not spots:
        return []

    # 1. 각도 스윕 기반 연속 구간 클러스터링 (교차 없음이 알고리즘적으로 보장됨)
    day_clusters = _angular_sweep_clustering(spots, trip_days)

    # 2. 연속 구간 성질을 유지한 채, 최남단 구간이 1일차가 되도록 회전
    day_clusters = _rotate_to_start_from_south(day_clusters)

    itinerary = []

    for day_num, day_spots in enumerate(day_clusters, start=1):
        # 당일 관광지 순서 미세 최적화 (이미 각도순이라 대체로 안정적)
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

        # 3. 식당은 하루 1곳만 배정 — 당일 동선 중간 지점 기준으로 가장 가까운 곳 선택
        anchor = final_spots[len(final_spots) // 2] if final_spots else None
        meal = _pop_nearest_restaurant(anchor, restaurants) if anchor else None

        full_day_items = list(final_spots)
        if meal:
            full_day_items = _insert_at_best_position(full_day_items, meal)

        reordered_spots = [item for item in full_day_items if item["type"] == "tourist_spots"]

        itinerary.append({
            "day": day_num,
            "spots": reordered_spots if reordered_spots else final_spots,
            "lunch": meal,
            "dinner": None,
        })

    return itinerary