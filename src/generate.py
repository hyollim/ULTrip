"""
generate.py

검색된 정보와 사용자 질문을 Gemin에게 넘겨서 한국어 답변 생성

Input: 사용자 질문 + retrieve 함수가 찾은 정보 리스트
Output: LLM이 생성한 답변 텍스트
"""

import os
from dotenv import load_dotenv
from google import genai

load_dotenv(override=True)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY)


def build_context(items: list[dict]) -> str:
    """
    검색된 항목 리스트를 LLM에게 줄 하나의 텍스트 블록으로 합치는 함수
    
    item: retrieve 함수가 반환한 [{"name": ..., "document": ..., "metadata": ...}, ...]
    반환값: LLM 프롬프트에 넣을 참고자료 텍스트
    """
    context_parts = []
    for i, item in enumerate(items, start=1):
        context_parts.append(f"[{i}] {item['document']}")
    return "\n".join(context_parts)

def generate_answer(query: str, items: list[dict]) -> str: ##### 함수에서 retrieve의 어떤 함수 보는지
    """
    사용자 질문 + 검색된 정보를 조합해서 Gemini에게 답변을 생성시키는 함수
    
    query: 사용자 질문
    items: retireve 함수로 찾은 정보 리스트
    반환값: LLM이 생성한 답변 문자열
    """

    context = build_context(items)

    prompt = f"""당신은 울릉도 여행 추천 비서입니다.
    아래 [참고자료]에 있는 정보(관광지, 음식점, 숙박 등)만 활용해서 사용자 질문에 답하세요.
    참고자료에 없는 내용은 지어내지 말고, 모르면 모른다고 답하세요.

    [참고자료]
    {context}

    [사용자 질문]
    {query}

    [답변]"""

    response = client.models.generate_content(
        # model="gemini-3.5-flash", ##### 트래픽 문제
        model="gemini-3.1-flash-lite",

        contents=prompt,
    )

    return response.text


if __name__ == "__main__":
    from retrieve import retrieve_spots

    test_query = "전망 좋은 곳 추천해줘"
    spots = retrieve_spots(test_query)
    answer = generate_answer(test_query, spots)

    print(f"질문: {test_query}\n")
    print(f"답변:\n{answer}")