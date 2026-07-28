"""
generate.py

itinerary.py가 만든 일자별 일정과 사용자 질문을 Gemini에게 넘겨서 한국어 답변 생성

Input: 사용자 질문 + plan_itinerary가 만든 일자별 일정
Output: LLM이 생성한 답변 텍스트
"""

import os
from dotenv import load_dotenv
from google import genai
from google.genai.errors import ServerError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

load_dotenv(override=True)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY)


def build_context(itinerary: list[dict]) -> str:
    """
    일자별 일정을 LLM에게 줄 하나의 텍스트 블록으로 합치는 함수

    itinerary: plan_itinerary()가 반환한 [{"day":..., "spots":[...], "lunch":..., "dinner":...}, ...]
    반환값: LLM 프롬프트에 넣을 참고자료 텍스트 (이미 날짜/동선이 정해진 상태)
    """
    parts = []
    for day in itinerary:
        parts.append(f"[Day {day['day']}]")
        for i, spot in enumerate(day["spots"], start=1):
            parts.append(f"  {i}. {spot['document']}")
        if day.get("lunch"):
            parts.append(f"  점심: {day['lunch']['document']}")
        if day.get("dinner"):
            parts.append(f"  저녁: {day['dinner']['document']}")
    return "\n".join(parts)

@retry(
    retry=retry_if_exception_type(ServerError),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
)
def _generate_content_with_retry(prompt: str):
    return client.models.generate_content(
        # model="gemini-3.5-flash", # 트래픽 문제
        model="gemini-3.1-flash-lite",
        contents=prompt,
    )

# 사용자 질문 + 일자별 일정을 조합해서 Gemini에게 답변을 생성
def generate_answer(query: str, itinerary: list[dict]) -> str:
    context = build_context(itinerary)

    prompt = f"""당신은 울릉도 여행 추천 비서입니다.
    아래 [일정]은 이동 동선과 식사 시간을 이미 고려해 날짜별로 배분해 둔 결과입니다.
    이 날짜 구성과 순서를 바꾸지 말고, [일정]에 나온 관광지와 점심/저녁 식당을 하나도 빠짐없이 모두 포함해서
    자연스러운 한국어 여행 코스 설명으로 정리해 주세요. 일부만 골라 요약하지 마세요.
    [일정]에 없는 내용은 지어내지 말고, 모르면 모른다고 답하세요.

    다음 마크다운 형식 규칙을 반드시 지켜서 작성하세요:
    - 전체 맨 앞에 인사말 1~2문장을 제목 없이 적으세요.
    - 각 날짜는 정확히 "## Day N: 소제목" 형태(마크다운 2단계 제목, 대괄호 없이)로 시작하세요.
    - 날짜가 바뀔 때마다 그 앞에 구분선 "---"을 넣으세요.
    - 하루 안의 일정은 "- **관광:** ...", "- **점심:** ...", "- **저녁:** ..." 형태의 글머리 기호로 작성하세요.


    [일정]
    {context}

    [사용자 질문]
    {query}

    [답변]"""

    response = _generate_content_with_retry(prompt)

    return response.text


if __name__ == "__main__":
    from retrieve import retrieve_spots
    from itinerary import plan_itinerary

    test_query = "2박 3일 여행 일정 추천해줘"
    candidates = retrieve_spots(test_query)
    itinerary = plan_itinerary(candidates, trip_days=3) # 일자 계산 함수 분리되어 있으므로, 따로 명시
    answer = generate_answer(test_query, itinerary)

    print(f"질문: {test_query}\n")
    print(f"답변:\n{answer}")
