"""
retrieve.py

사용자 질문을 받아서 Chroma 벡터DB에서 가장 관련 있는 관광지를 검색해 반환
Input: 사용자 질문(자연어 문자열)
Output: 관련 관광지들의 정보(이름, 원문 텍스트, 메타데이터) 리스트
"""

import os
from dotenv import load_dotenv
from google import genai
import chromadb

load_dotenv(override=True)

# Gemini API 설정
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY)

# Chroma 클라이언트 연결 (02_build_vectorstore에서 만들어둔 로컬 DB를 그대로 불러옴)
chroma_client = chromadb.PersistentClient(path="./src/chroma_db")
chroma_collection = chroma_client.get_or_create_collection(name="tourist_spots") # 확인필요


def retrieve_spots(query: str, n_results: int = 3) -> list[dict]:
    """
    사용자 질문과 유사한 관광지를 Chroma에서 검색
    
    query: 사용자 질문
    n_results: 반환할 결과 개수 (기본 3개)
    반환값: [{"name": ..., "document": ..., "metadata": {...}}, ...] 형태의 리스트
    """

    # 1) 질문을 벡터로 변환
    embed_response = client.models.embed_content(
        model="gemini-embedding-001",
        contents=query,
    )
    query_vector = embed_response.embeddings[0].values

    # 2) Chroma에서 이 벧ㄱ터와 가장 유사한 문서들을 검색
    results = chroma_collection.query(
        query_embeddings=[query_vector],
        n_results=n_results,
    )

    # 3) Chroma의 원본 반환 형식(리스트 안의 리스트)을 딕셔너리 리스트로 정리
    spots = []
    for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
        spots.append({
            "name": meta.get("name", ""),
            "document": doc, # 임베딩에 쓰였던 원문 텍스트 (LLM에게 컨텍스트로 넘길 부분)
            "metadata": meta # 카테고리 등 부가 정보
        })
    return spots


# 테스트
if __name__ == "__main__":
    test_query = "전망 좋은 곳 추천해줘"
    results = retrieve_spots(test_query)

    print(f"질문: {test_query}\n")
    for spot in results:
        print(f"- {spot['name']}: {spot['document'][:60]}...")

