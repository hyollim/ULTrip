"""
tour_api_related.py

한국관광공사_관광지별 연관 관광지 정보 API를 호출하여 응답 테스트
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv(override=True)

TOUR_API_KEY = os.getenv("TOUR_API_KEY")
BASE_URL = "https://apis.data.go.kr/B551011/TarRlteTarService1"

# 울릉도 행정코드
AREA_CD = "47"
SIGNGU_CD = "47940"

# 기준일
BASE_YM = "202606"

def _common_params(extra: dict) -> dict:
    # 공통 파라미터 + 개별 파라미터 반환
    params = {
        "MobileOS": "ETC",
        "MobileApp": "ULTrip",
        "_type": "json",
        "numOfRows": 20,
        "pageNo": 1,
        "baseYm": BASE_YM,
        "areaCd": AREA_CD,
        "signguCd": SIGNGU_CD
    }
    params.update(extra)
    return params

def _build_url(operation: str) -> str:
    # serviceKey를 이미 인코딩된 형태 그대로 URL에 붙여서 반환 -이중 인코딩 방지
    return f"{BASE_URL}/{operation}?serviceKey={TOUR_API_KEY}"

def _print_items(data: dict, label: str):
    # item 리스트 뽑아서 출력
    try:
        header = data["response"]["header"]
        if header["resultCode"] != "0000":
            print(f"[{label}] API 에러: {header['resultCode']} - {header['resultMsg']}")
            return

        body = data["response"]["body"]
        total = body.get("totalCount", 0)
        print(f"[{label}] 전체 결과 수: {total}")

        if total == 0:
            print(" -> 결과 없음. baseYm 변경 필요")
            return

        items = body["items"]["item"]
        if isinstance(items, dict):  # 결과가 1건이면 리스트가 아니라 dict로 올 수 있음
            items = [items]
 
        for item in items:
            print(
                f"  [{item.get('rlteRank')}위] {item.get('rlteTatsNm')} "
                f"({item.get('rlteCtgryLclsNm')}/{item.get('rlteCtgryMclsNm')}/{item.get('rlteCtgrySclsNm')}) "
                f"- 기준 관광지: {item.get('tAtsNm', '(키워드 검색이라 없음)')}"
            )
    except (KeyError, TypeError) as e:
        print(f"[{label}] 응답 구조가 예상과 다름 ({e}). 원본 응답:")
        print(data)

def call_area_based_list():
    # 지역기반 관광지별 연관 관광지 정보 조회 (/areaBasedList1) - 울릉군 전체 대상
    response = requests.get(
        _build_url("areaBasedList1"), params=_common_params({}), timeout=10
    )
    print(f"[areaBasedList1] status: {response.status_code}")
    _print_items(response.json(), "areaBasedList1")
    # print(response.json())
 
 
def call_search_keyword(keyword: str):
    """
    키워드검색 관광지별 연관 관광지 정보 조회 (/searchKeyword1)
 
    keyword: 검색할 관광지명 (예: "봉래폭포"). 매뉴얼 예시상 정확한 관광지 명칭으로
             검색해야 매칭되는 것으로 보임 - 우리 DB의 tourist_spots.name과
             정확히 일치하는지 확인 필요
    """
    response = requests.get(
        _build_url("searchKeyword1"), params=_common_params({"keyword": keyword}), timeout=10
    )
    print(f"\n[searchKeyword1: '{keyword}'] status: {response.status_code}")
    _print_items(response.json(), f"searchKeyword1:{keyword}")
 
 
if __name__ == "__main__":
    if not TOUR_API_KEY:
        print("TOUR_API_KEY가 .env에 없음")
        raise SystemExit(1)
 
    # 1) 울릉군 전체 지역기반 조회 - 어떤 관광지들이 서로 연관 있는지 한번에 확인
    call_area_based_list()
 
    # 2) 개별 관광지명으로 키워드 검색 (우리 DB에 있는 실제 관광지명으로 테스트)
    call_search_keyword("봉래폭포")
    call_search_keyword("독도전망대케이블카")
 
