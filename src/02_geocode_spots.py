"""
geocode_spots.py

firestore에서 주소만 있고 좌표가 없는 document를 찾아
카카오 주소 검색 API로 위도/경도를 자동 계산해서 채워 넣는다

*실행 전 메인 코드 내 collections_to_geocode 변환 필요

Input: firestore 컬렉션 address 필드
Output: 각 document에 latitude, longitude 필드가 추가된 firestore

TODO: 지금은 API 응답의 정확도를 확인 안 하고 좌표를 그대로 저장 중.
      "~일대"처럼 애매한 주소는 검색이 아예 실패하거나 부정확한 결과가 나올 수 있어서,
      나중에 결과 를 확인해서 부정확한 건 "확인필요"로 표시하는 로직 추가 필요.
TODO: TOUR001(독도전망대 케이블카, "도동약수공원 일대")은 주소가 애매해서
      좌표 검색 실패함. 좌표 없음 상태로 남아있어서, 지도 표시할 땐 이 항목만
      마커가 안 찍힘. 나중에 수동으로 좌표 채워야 함.
"""

import os
import requests
from dotenv import load_dotenv
from google.cloud import firestore

load_dotenv(override=True)

# Firestore 연결
SERVICE_ACCOUNT_KEY_PATH = os.getenv("FIREBASE_KEY_PATH")
db = firestore.Client.from_service_account_json(SERVICE_ACCOUNT_KEY_PATH)

# 카카오 API 키
KAKAO_REST_API_KEY = os.getenv("KAKAO_REST_API_KEY")  # 이 줄 추가


def geocode_address(address:str) -> tuple[float, float] | None:
    """
    주소 문자열을 카카오 주소 검색 API에 넣어 위도/경도 반환
    
    address: 도로명 주소 등
    반환값: (위도, 경도) 튜플, 실패 시 None
    """

    url = "https://dapi.kakao.com/v2/local/search/address.json"
    headers = {"Authorization": f"KakaoAK {KAKAO_REST_API_KEY}"}
    params = {"query": address}

    response = requests.get(url, headers=headers, params=params)
    data = response.json()

    documents = data.get("documents", [])
    if not documents:
        print(f"  [실패] {address} → 검색 결과 없음")
        return None

    result = documents[0]
    lat = float(result["y"])   # 카카오는 y가 위도
    lng = float(result["x"])   # 카카오는 x가 경도
    return lat, lng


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
        # "tourist_spots",
        "restaurants",
        # "accommodations",
]

    for collection_name in collections_to_geocode:
        print(f"\n*** {collection_name} 좌표 업데이트 시작 ***")
        update_all_coordinates(collection_name)