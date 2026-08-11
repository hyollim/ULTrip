"""
03_build_vectorstore.py

firestore의 지정한 컬렉션(관광지, 음식점 등) 데이터를 임베딩해서
컬렉션별로 분리된 Chroma 벡터DB에 저장하는 스크립트

Input: Firestore 컬렉션 이름
Output: 로컬 chroma 벡터DB(컬렉션명과 동일한 이름으로 분리 저장)

방법:
- python 03_build_vectorstore.py    # 기본 컬렉션 전체 실행
- python 03_build_vectorstore.py restaurants   # restaurants만 실행
- python 03_build_vectorstore.py tourist_spots restaurants   # 여러 컬렉션 실행
"""

import os
import sys
from dotenv import load_dotenv
from google.cloud import firestore
from google import genai
import chromadb

load_dotenv(override=True)

SERVICE_ACCOUNT_KEY_PATH = os.getenv("FIREBASE_KEY_PATH")
db = firestore.Client.from_service_account_json(SERVICE_ACCOUNT_KEY_PATH)
 
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY) 

CHROMA_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chroma_db")
chroma_client = chromadb.PersistentClient(path=CHROMA_DB_PATH)


# ------------ 컬렉션 별 템플릿 설정 --------------
# 새 컬렉션이 추가되면, 해당 딕셔너리에 항목 추가
COLLECTION_TEMPLATES = {
    "tourist_spots" : {
        "type_name": "관광지",  # 장소 속성
        "type_field": "category",   # 세부 속성
        "extra_fields": ["admission_fee", "operating_hours", "notes"],  # 의미 검색에 도움되는 정보. 자연어 문장으로 조합되어 임베딩됨
        "metadata_fields": ["category", "address", "admission_fee", "operating_hours", 
                            "notes", "search_rank", "vehicle_accessible", "routing_latitude", 
                            "routing_longitude", "media"],    # 벡터화하지는 않지만 검색 결과와 함께 가져가는 정보 (필터링, UI 상세 표시 등으로 사용)
        # name/latitude/longitude는 upload_to_chroma에서 항상 포함됨
    },

    "restaurants": {
        "type_name": "음식점",
        "type_field": "food_category", # 260727) 현재 null -> 문장에선 미분류로 대체
        "extra_fields": ["signature_menu", "price_range", "operating_hours"],
        "metadata_fields": ["food_category", "address", "signature_menu", "price_range", "operating_hours", "media"],
    }
}


# 기본 처리 컬렉션
DEFAULT_COLLECTIONS = ["tourist_spots", "restaurants"]


# firestore document를 읽어서 딕셔너리 리스트로 반환
def fetch_collection(collection_name: str) -> list[str]:
    docs = db.collection(collection_name).stream()
    result = []
    for doc in docs:
        data = doc.to_dict()
        data["id"] = doc.id # id 필드 값(TOUR001 등)을 딕셔너리에도 추가 (이후 chroma id로 재사용)
        result.append(data)
    return result

def build_embedding_text(item: dict, collection_name: str) -> str:
    """
    관광지, 음식점 등의 데이터 딕셔너리를 하나의 자연어 문장으로 조합
    해당 문장을 임베딩에 사용
    
    item: 관광지, 음식점 등 하나의 딕셔너리
    collection_name: COLLECTION_TEMPLATES에 정의된 컬렉션 이름
    """
    template = COLLECTION_TEMPLATES[collection_name]

    # type_field 데이터가 null인 경우 "미분류"로 추가
    type_value = item.get(template["type_field"]) or "미분류"

    # 이름 + 유형 + 주소
    parts = [
        f"{item.get('name', '')}은(는) {type_value} 유형의 {template['type_name']}입니다.",
        f"주소는 {item.get('address', '')}입니다.",
    ]

    # extra_fields에 지정된 필드들을 값이 있을 때만 문장 뒤에 이어붙임
    for field in template["extra_fields"]:
        if item.get(field):
            parts.append(str(item[field]))
    return " ".join(parts)

def embed_text(text: str) -> list[float]:
    """
    텍스트 하나를 임베딩 모델에 넣어서 벡터로 변환
    
    text: 임베딩 할 문장 (build_embedding_text의 반환값)
    반화값: 벡터 리스트
    """
    result = client.models.embed_content(
        model="gemini-embedding-001",
        contents=text,
    )
    return result.embeddings[0].values  # (TODO) 일단 텍스트는 하나만 사용. 추후 사용하는 컬렉션 보고 결정

def upload_to_chroma(items: list[dict], collection_name: str):
    """
    딕셔너리 리스트에서 각각 임베딩 텍스트 생성 -> 벡터화 -> chroma에 저장
    chroma 컬렉션은 firestore 컬렉션명과 동일한 이름으로 분리해서 관리 (= tourist_spots, restaurants는 서로 다른 Chroma 컬렉션에 저장)

    items: 업로드할 딕셔너리들의 리스트 (fetch_collection 반환값)
    collection_name: COLLECTION_TEMPLATES에 정의된 컬렉션 이름
    """
    template = COLLECTION_TEMPLATES[collection_name]
    chroma_collection = chroma_client.get_or_create_collection(name=collection_name) # 컬렉션 가져오거ㅓ나 없으면 생성

    for item in items:
        text = build_embedding_text(item, collection_name)  # 1) 문장 생성
        vector = embed_text(text)   # 2) 문장 -> 벡터 변환

        # 3) Chroma에 저장할 공통 metadata 구성
        metadata = {
            "name": item.get("name", ""),
            "latitude": item.get("latitude") or 0,  # 좌표 없으면 0으로 대체
            "longitude": item.get("longitude") or 0,
        }
        # 컬렉션별 추가 필드 반영
        for field in template["metadata_fields"]:
            metadata[field] = item.get(field) or "" # none이면 빈 문자열로 대체 (chroma는 none 미허용)

        # 같은 id 있으면 덮어쓰기, 없으면 새로 추가
        chroma_collection.upsert(   # (TODO) 데이터 변동 없어도 덮어쓰기 중. 건너뛰기 추가 필요
            ids=[item["id"]],
            embeddings=[vector],    # 검색 매칭에 사용되는 벡터
            documents=[text],   # 원문 문장 (이후 프롬프트에 활용)
            metadatas=[metadata],
        )
        print(f"Chroma 저장 완료 [{collection_name}]: {item['id']} ({item.get('name')})")

# 스크립트 동작 확인용 테스트 함수. retrieve.py의 실제 검색 로직과는 별개
def search(collection_name: str, query: str, n_results: int = 3):
    """
    자연어 질문을 벡터로 변환한 뒤, 지정 컬렉션에서 가장 유사항 항목 검색
    
    collection_name: 검색할 chroma 컬렉션 이름
    query: 사용자 질문
    n_results: 반환할 결과 개수 (기본 3개)
    """
    chroma_collection = chroma_client.get_or_create_collection(name=collection_name)

    query_vector = client.models.embed_content(
        model="gemini-embedding-001",
        contents=query,
    ).embeddings[0].values

    return chroma_collection.query(
        query_embeddings=[query_vector],
        n_results=n_results
    )

# 지정 컬렉션 전체 임베딩해서 chroma에 저장하는 파이프라인 실행
def build_vectorstore(collection_name: str):
    if collection_name not in COLLECTION_TEMPLATES:
        print(f"[컨너뜀] '{collection_name}'은(는) COLLECTION_TEMPLATES에 정의되지 않음")
        return
    
    items = fetch_collection(collection_name)
    print(f"불러온 {collection_name}: {len(items)}개")

    if not items:
        print(f"[건너뜀] {collection_name}에 데이터 없음")
        return
    
    upload_to_chroma(items, collection_name)


if __name__ == "__main__":
    targets = sys.argv[1:] if len(sys.argv) > 1 else DEFAULT_COLLECTIONS
 
    for name in targets:
        print(f"\n*** {name} 벡터화 시작 ***")
        build_vectorstore(name)
    
    # 테스트
    if targets:
        test_query = "전망 좋은 곳 추천해줘" if "tourist_spots" in targets else "든든하게 먹을 수 있는 곳 추천해줘"
        print(f"\n*** 검색 테스트: {targets[-1]} ***")
        results = search(targets[-1], test_query)
        for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
            print(f"- {meta['name']}: {doc[:60]}...")