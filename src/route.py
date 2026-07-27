"""
route.py

카카오모빌리티 다중 경유지 길찾기 API로
방문 순서대로 정렬된 좌표들을 실제 차량 경로로 변환

Input: 방문 순서대로 정렬된 (경도, 위도) 좌표 튜플
Output: (경로 좌표 리스트, 총 거리m, 총 소요시간(초))
"""

import requests
import streamlit as st

MOBILITY_URL = "https://apis-navi.kakaomobility.com/v1/waypoints/directions"

def resolve_routing_points(marker_items: list[dict]) -> tuple:
    """
    지도에 표시할 좌표(lat, lng)와 차량 라우팅용 좌표(r_lat, r_lng)를 분리해서 변환
    
    차량 접근 불가 장소(vehicle_accessible = false) 처리를 위해 차량이 접근 가능한 좌표를 대신 사용하고
    지도 마커는 원래 장소 좌표를 그대로 유지

    Input:
        marker_items: [{
            "lat": float, "lng": float,
            "vehicle_accessible": boolean,
            "routing_lat": float, "routing_lng": float // (선택)
        }, ...]

    Returns:
        tuple: ((lng, lat), ...) — get_car_route에 바로 넘길 수 있는 형태
    """
    points = []
    for m in marker_items:
        if m.get("vehicle_accessible", True):
            lng, lat = m["lng"], m["lat"]
        else: 
            # false인데 routing 좌표 없는 경우 원래 좌표로 풀백(파이썬 에러는 방지)
            lng = m.get("routing_lng", m["lng"])
            lat = m.get("routing_lat", m["lat"])
        points.append((lng, lat))
    return tuple(points)