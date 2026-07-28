"""
retrieve.py

사용자 질문을 받아, Chroma에서 관련도 순으로 정렬된 후보 전체 반환

*컬렉션 추가 시 COLLECTIONS 리스트에 반영 필요

Input: 사용자 질문
Output: 관련도 순 정렬된 장소들의 정보 리스트
"""

import os
from dotenv import load_dotenv
from google import genai
from google.genai.errors import ServerError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential
import chromadb

load_dotenv(override=True)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY)

# ---------- 임베딩 API 호출 -----------
@retry(
    retry=retry_if_exception_type(ServerError),
    stop=stop_after_attempt(3),                   
    wait=wait_exponential(multiplier=1, min=2, max=10), 
)
# Gemini 과부하 대비
def _embed_content_with_retry(query: str):
    return client.models.embed_content(
        model="gemini-embedding-001",
        contents=query
    )


CHROMA_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chroma_db")
chroma_client = chromadb.PersistentClient(path=CHROMA_DB_PATH)

COLLECTIONS = ["tourist_spots", "restaurants"] # (TODO) 위로 올리기

def retrieve_spots(query:str) -> list[dict]:
    """
    사용자 질문과 관련도(거리) 순으로 정렬된 장소 후보 전체를 chroma에서 검색
    """
    # 질문을 벡터 변환
    embed_response = _embed_content_with_retry(query)
    query_vector = embed_response.embeddings[0].values

    # 컬렉션 별 후보 리스트 생성
    candidates = []
    for collection_name in COLLECTIONS:
        collection = chroma_client.get_or_create_collection(name=collection_name)

        if collection.count() == 0:
            continue
        results = collection.query(
            query_embeddings=[query_vector],
            n_results=collection.count()
        )

        for doc, meta, distance in zip(
            results["documents"][0], results["metadatas"][0], results["distances"][0]   # (TODO) 이후 질문 쪼개서 구성하는 것도 고려해복;
        ):
            candidates.append({
                "name": meta.get("name", ""),
                "document": doc,
                "metadata": meta,
                "type": collection_name,
                "distance": distance
            })
    candidates.sort(key=lambda c: c["distance"])
    return candidates


if __name__ == "__main__":
    test_query = "당일치기 관광지 추천해줘"
    results = retrieve_spots(test_query)

    print(f"질문: {test_query}\n")
    for spot in results:
        print(f"- [{spot['type']}] {spot['name']} (거리 {spot['distance']:.3f}): {spot['document'][:60]}...")
 