"""
route.py

카카오모빌리티 다중 경유지 길찾기 API로
방문 순서대로 정렬된 좌표들을 실제 차량 경로로 변환

Input: 방문 순서대로 정렬된 (경도, 위도) 좌표 튜플, 장소 이름 리스트(디버깅용)
Output: (경로 좌표 리스트, 총 거리m, 총 소요시간(초))
"""

import requests
import streamlit as st
import os

KAKAO_REST_API_KEY = os.getenv("KAKAO_REST_API_KEY")
MOBILITY_URL = "https://apis-navi.kakaomobility.com/v1/waypoints/directions"

def resolve_routing_points(marker_items: list[dict]) -> tuple:
    """
    지도 표시용 및 차량 라우팅용 좌표 추출
    """
    points = []
    names = []
    for m in marker_items:
        meta = m.get("metadata", {})
        names.append(meta.get("name", "이름없음"))

        r_lat = meta.get("routing_latitude")
        r_lng = meta.get("routing_longitude")

        # 라우팅 좌표가 존재하면 최우선 적용
        if r_lat and r_lng and str(r_lat).strip() != "" and str(r_lng).strip() != "":
            lng, lat = float(r_lng), float(r_lat)
        else:
            lng, lat = float(m["lng"]), float(m["lat"])

        points.append((lng, lat))
    return tuple(points), names


def get_car_route(points: tuple, point_names: list[str] = None) -> tuple:
    """
    카카오모빌리티 다중경유지 길찾기 API 호출
    """
    if len(points) < 2:
        return None, None, None

    origin = {"x": points[0][0], "y": points[0][1]}
    destination = {"x": points[-1][0], "y": points[-1][1]}
    waypoints = [{"x": lng, "y": lat} for lng, lat in points[1:-1]]

    headers = {"Authorization": f"KakaoAK {KAKAO_REST_API_KEY}"}
    body = {
        "origin": origin,
        "destination": destination,
        "waypoints": waypoints,
        "priority": "RECOMMEND"
    }

    try:
        res = requests.post(MOBILITY_URL, headers=headers, json=body, timeout=10)
        res.raise_for_status()
        route = res.json()["routes"][0]

        if route["result_code"] != 0:
            result_msg = route.get('result_msg', '')
            print(f"\n[카카오모빌리티 지도 경로 생성 실패]")
            print(f"   - 사유: {result_msg}")
            if point_names:
                print(f"   - 출발지: {point_names[0]} {origin}")
                if len(point_names) > 2:
                    for idx, name in enumerate(point_names[1:-1], start=1):
                        print(f"   - 경유지{idx}: {name} {waypoints[idx-1]}")
                print(f"   - 도착지: {point_names[-1]} {destination}\n")
            return None, None, None

        summary = route["summary"]
        path = [
            (verts[i + 1], verts[i])
            for section in route["sections"]
            for road in section["roads"]
            for j in range(0, len(road["vertexes"]), 2)
            for verts, i in [(road["vertexes"], j)]
        ]
        return path, summary["distance"], summary["duration"]

    except (requests.RequestException, KeyError, IndexError) as e:
        print(f"[카카오모빌리티] API 네트워크/응답 예외: {e}")
        return None, None, None