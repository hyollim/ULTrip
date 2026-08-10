"""
05_build_related_spots.py

연관 관광지 csv 파일들(data/raw/related_spots/)을 전처리해서
data/processed/related_spots.json 하나로 합쳐 저장
"""

import csv
import json
import os
from pathlib import Path
import unicodedata
 

BASE_DIR = Path(os.path.dirname(os.path.abspath(__file__))) / ".."
RELATED_SPOTS_DIR = BASE_DIR / "data" / "raw" / "related_spots"
TOURIST_SPOTS_JSON = BASE_DIR / "data" / "processed" / "tourist_spots.json"
OUTPUT_PATH = BASE_DIR / "data" / "processed" / "related_spots.json"
 
KNOWN_NO_DATA = {"남서모노레일"} # TODO: 매칭 실패 데이터 처리 방법 고안하기
 
 
def _normalize(name: str) -> str:
    return unicodedata.normalize("NFC", name.replace(" ", "").strip())
 
 
def parse_related_csv(csv_path: Path) -> tuple[str, list[dict]]:
    with open(csv_path, encoding="utf-8-sig") as f: 
        rows = list(csv.DictReader(f))
 
    if not rows:
        raise ValueError(f"{csv_path}: 빈 파일 - 데이터가 없음")
 
    center_name = rows[0]["중심관광지명"]
    related = [
        {
            "name": row["연관관광지명"],
            "type": row["구분"], 
            "rank": int(row["순위"]),
        }
        for row in rows
    ]
    return center_name, related
 
 
def build_related_map() -> dict[str, list[dict]]:
    related_map: dict[str, list[dict]] = {}
    csv_files = sorted(RELATED_SPOTS_DIR.glob("*.csv"))
    print(f"CSV 파일 {len(csv_files)}개 발견: {[f.name for f in csv_files]}")
 
    for csv_path in csv_files:
        center_name, related = parse_related_csv(csv_path)
 
        if _normalize(csv_path.stem) != _normalize(center_name):
            raise SystemExit(
                f"[에러] {csv_path.name}: 파일명({csv_path.stem})과 CSV 내부 "
                f"중심관광지명({center_name})이 일치하지 않음"
            )
 
        related_map[_normalize(center_name)] = related
        print(f"  {center_name}: 연관 관광지 {len(related)}개")
 
    return related_map
 
 
def load_our_spot_names() -> list[str]:
    with open(TOURIST_SPOTS_JSON, encoding="utf-8") as f:
        data = json.load(f)
    return [item["name"] for item in data]
 
 
def build_output(our_names: list[str], related_map: dict[str, list[dict]]) -> dict[str, list[dict]]:
    output: dict[str, list[dict]] = {}
    unmatched = []
 
    for name in our_names:
        norm_name = _normalize(name)
        if norm_name in related_map:
            output[norm_name] = related_map[norm_name]
            print(f"[완료] {name}: 연관 관광지 {len(related_map[norm_name])}건")
        elif name in KNOWN_NO_DATA:
            output[norm_name] = []
            print(f"[예외] {name}: 데이터셋에 없음 -> 빈 배열로 저장")
        else:
            unmatched.append(name)
 
    if unmatched:
        print(f"\n[매칭 실패 - DB에는 있는데 CSV에서 못 찾음] {unmatched}")
 
    if not output:
        raise SystemExit("[에러] 결과가 하나도 없음")
 
    return output
 
 
if __name__ == "__main__":
    related_map = build_related_map()
    print()
 
    our_names = load_our_spot_names()
    output = build_output(our_names, related_map)
 
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
 
    print(f"\n{OUTPUT_PATH} 에 {len(output)}개 관광지 저장 완료")