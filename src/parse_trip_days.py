"""
parse_trip_days.py

사용자 질문 문자열에서 여행 일수(trip_days) 추출
정규식 사용 (재현성, 지연시간+비용 문제로)

Input: 사용자 질문(자연어 문자열)
Output: 여행 일수(int), 패턴 못 찾으면 기본값 1
"""

import re

def parse_trip_days(query: str, default: int = 1) -> int:
    # N박 M일 - trip_days=M
    match = re.search(r"(\d+)\s*박\s*(\d+)\s*일", query)
    if match:
        return int(match.group(2))
    
    # 당일치기 - trip_days=1
    if re.search(r"당일치기|당일|무박|하루", query):
        return 1
    
    # N일 - trip_days=N
    match = re.search(r"(\d+)\s*일", query)
    if match:
        return int(match.group(1))
    
    return default

# ---------- 테스트 (이 파일을 단독 실행했을 때만 동작) ----------
if __name__ == "__main__":
    test_cases = [
        ("2박3일로 여행 계획해줘", 3),
        ("2박 3일 코스 추천해줘", 3),
        ("1박2일 짧게 다녀오려고", 2),
        ("3박4일 여유롭게 돌고 싶어", 4),
        ("당일치기로 다녀올 수 있는 곳", 1),
        ("당일 여행 코스 짜줘", 1),
        ("하루 동안 갈만한 곳", 1),
        ("3일 코스로 짜줘", 3),
        ("그냥 전망 좋은 곳 추천해줘", 1),  # 패턴 없음 -> 기본값 1
        ("관광지 추천해줘", 1),              # 패턴 없음 -> 기본값 1
    ]
 
    print("=== parse_trip_days 테스트 ===\n")
    all_passed = True
    for query, expected in test_cases:
        result = parse_trip_days(query)
        status = "OK" if result == expected else "FAIL"
        if result != expected:
            all_passed = False
        print(f"[{status}] '{query}' -> {result} (기대값: {expected})")
 
    print(f"\n{'전체 통과' if all_passed else '일부 실패 - 위 FAIL 항목 확인 필요'}")
 