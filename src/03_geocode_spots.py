"""
geocode_spots.py

firestore에서 주소만 있고 좌표가 없는 document를 찾아
google geocoding API로 위도/경도를 자동 계산해서 채워 넣는다

INput: firestore 컬렉션 address 필드
Output: 각 document에 latitude, longitude 필드가 추가된 firestore

TODO: 지금은 API 응답의 정확도(location_type)를 확인 안 하고 좌표를 그대로 저장 중.
      "~일대"처럼 애매한 주소는 부정확한 좌표가 나올 수 있어서,(TOUR001)
      나중에 location_type(ROOFTOP/APPROXIMATE 등) 체크해서 부정확한 건
      "확인필요"로 표시하는 로직 추가 필요.
"""

import os
import requests
from dotenv import load_dotenv
from google.cloud import firestore

load_dotenv(override=True)

# Firestore 연결
SERVICE_ACCOUNT_KEY_PATH = os.getenv("FIREBASE_KEY_PATH")
db = firestore.Client.from_service_account_json(SERVICE_ACCOUNT_KEY_PATH)

# Geocoding API 키
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")


def geocode_address(address:str) -> tuple[float, float] | None:
    """
    주소 문자열을 Google Geocoding API에 넣어 위도/경도 반환
    
    address: 도로명 주소 등
    반환값: (위도, 경도) 튜플, 실패 시 None
    """

    url = "https://maps.googleapis.com/maps/api/geocode/json"
    params = {
        "address": address,
        "key": GOOGLE_MAPS_API_KEY,
    }

    response = requests.get(url, params=params)
    data = response.json()

    response = requests.get(url, params=params)
    data = response.json()

    if data["status"] != "OK":
        print(f"  [실패] {address} → 상태: {data['status']}")
        return None

    location = data["results"][0]["geometry"]["location"]  # 첫 번째 검색 결과 사용
    return location["lat"], location["lng"]


def update_all_coordinates(collection_name: str):
    """
    지정한 컬렉션의 모든 document에 대해 주소를 좌표로 변환하고 firestore에 저장
    collection_name 명시 필요
    """
    docs = db.collection(collection_name).stream()

    for doc in docs:
        data = doc.to_dict()
        doc_id = doc.id
        address = data.get("address")

        if not address:
            print(f"[건너뜀] {doc_id}: 주소 정보 없음")
            continue

        if data.get("latitude") and data.get("longitude"):
            print(f"[건너뜀] {doc_id}: 이미 좌표 있음")
            continue

        coords = geocode_address(address)
        if coords is None:
            continue

        lat, lng = coords
        db.collection(collection_name).document(doc_id).set(
            {"latitude": lat, "longitude": lng}, merge=True
        )
        print(f"[완료] {doc_id} ({data.get('name')}) → 위도 {lat}, 경도 {lng}")


if __name__ == "__main__":
    
    # 좌표가 필요한 컬렉션
    collections_to_geocode = [
        "tourist_spots",
        # "restaurants",
        # "accommodations",
    ]

    for collection_name in collections_to_geocode:
        print(f"\n*** {collection_name} 좌표 업데이트 시작 ***")
        update_all_coordinates(collection_name)