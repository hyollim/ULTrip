"""
04_load_search_rank.py

data/raw의 검색순위 CSV를 읽어 firestore tourist_spots 컬렉션 각 document에
search_rank(int) 필드를 병합

Input: data/raw/search_ranking_202508_202606.csv, firestore tourist_spots 컬렉션의 각 document
Output: 매칭된 tourist_spots document에 search_rank 필드 추가
"""

import csv
import os

from dotenv import load_dotenv
from google.cloud import firestore

load_dotenv(override=True)

SERVICE_ACCOUNT_KEY_PATH = os.getenv("FIREBASE_KEY_PATH")
db = firestore.Client.from_service_account_json(SERVICE_ACCOUNT_KEY_PATH)

CSV_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..",
    "data",
    "raw",
    "search_ranking_202508_202606.csv",
)


def _normalize(name: str) -> str:
    return name.replace(" ", "").strip()


def load_search_ranking(csv_path: str) -> dict[str, list[int]]:
    ranking: dict[str, list[int]] = {}

    with open(csv_path, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            norm_name = _normalize(row["관광지명"])
            rank = int(row["순위"])
            ranking.setdefault(norm_name, []).append(rank)

    return ranking


def merge_search_rank(collection_name: str, ranking: dict[str, list[int]]):
    docs = list(db.collection(collection_name).stream())

    matched_norm_names: set[str] = set()
    unmatched_docs: list[tuple[str, str]] = []
    matched_count = 0

    for doc in docs:
        data = doc.to_dict()
        name = data.get("name")
        norm_name = _normalize(name) if name else None

        if norm_name and norm_name in ranking:
            ranks = ranking[norm_name]
            if len(ranks) > 1:
                raise SystemExit(
                    f"[에러] '{name}'(정규화: {norm_name})가 CSV에 {len(ranks)}번 중복 등장함 "
                    f"(순위: {ranks}). DB와 실제로 매칭되는 이름이라 자동 선택 불가 - CSV 확인 필요"
                )
            rank = ranks[0]
            db.collection(collection_name).document(doc.id).set(
                {"search_rank": rank}, merge=True
            )
            matched_norm_names.add(norm_name)
            matched_count += 1
            print(f"[완료] {doc.id} ({name}) → search_rank {rank}")
        else:
            unmatched_docs.append((doc.id, name))

    unmatched_csv_names = sorted(n for n in ranking if n not in matched_norm_names)

    if unmatched_docs:
        print("\n[매칭 실패 - DB에는 있는데 CSV에서 못 찾음]")
        for doc_id, name in unmatched_docs:
            print(f"  - {doc_id}: {name!r}")

    if unmatched_csv_names:
        print(
            f"\n[매칭 실패 - CSV에는 있는데 DB(name)에서 못 찾음] "
            f"(CSV에는 관광지 외 카테고리도 섞여 있어 대부분은 정상, 총 {len(unmatched_csv_names)}건)"
        )
        for n in unmatched_csv_names:
            print(f"  - {n!r}")

    if matched_count == 0:
        raise SystemExit(
            "[에러] 매칭된 항목이 하나도 없음"
        )

    print(f"\n총 {matched_count}/{len(docs)}개 tourist_spots document에 search_rank 반영 완료")


if __name__ == "__main__":
    ranking = load_search_ranking(CSV_PATH)
    merge_search_rank("tourist_spots", ranking)
