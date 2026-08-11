"""
parse_route_intent.py

사용자 질문이 서울에서 울릉도 가는 방법(교통편)을 묻는 질문인지 판단
parse_trip_days.py와 동일하게 정규식 기반으로 처리 (LLM 미사용).

이 판단 결과에 따라 app.py가 기존 코스 추천 파이프라인(graph.py)을 타지 않고
별도의 교통정보 화면으로 분기

Input: 사용자 질문(자연어 문자열)
Output: 교통편 질문이면 True, 아니면 False
"""

import re

ROUTE_KEYWORDS = [
    "가는 방법", "가는 법", "가는길", "가는 길",
    "교통편", "이동방법", "이동 방법",
    "배편", "여객선", "항로", "선박",
    "어떻게 가", "울릉도 가",
]


def is_route_question(query: str) -> bool:
    return any(keyword in query for keyword in ROUTE_KEYWORDS)


# 테스트
if __name__ == "__main__":
    test_cases = [
        ("서울에서 울릉도까지 가는 방법을 알려줘", True),
        ("울릉도 가는 배편이 궁금해", True),
        ("여객선 타고 어떻게 가나요?", True),
        ("교통편 안내해줘", True),
        ("2박3일로 전망 좋은 곳 위주로 여행 계획해줘", False),
        ("관광지 추천해줘", False),
        ("당일치기로 다녀올 수 있는 곳", False),
    ]

    print("=== is_route_question 테스트 ===\n")
    all_passed = True
    for query, expected in test_cases:
        result = is_route_question(query)
        status = "OK" if result == expected else "FAIL"
        if result != expected:
            all_passed = False
        print(f"[{status}] '{query}' -> {result} (기대값: {expected})")

    print(f"\n{'전체 통과' if all_passed else '일부 실패 - 위 FAIL 항목 확인 필요'}")