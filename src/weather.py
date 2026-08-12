"""
weather.py

기상청 API허브(apihub.kma.go.kr) 단기 육상예보(fct_afs_dl.php)로
울릉도 예보를 가져와서 일자별 강수 여부를 판단한다.
여행 코스의 실내/실외 관광지 배치를 조정하는 데 쓰인다.

[참고] apihub.kma.go.kr은 텍스트(CSV 유사) 응답을 반환한다.
data.go.kr의 getVilageFcst(JSON) 와는 완전히 다른 API이므로 혼용하지 말 것.

실제 응답 샘플(disp=1, help=0)로 확인한 컬럼 순서:
REG_ID, TM_FC, TM_EF, MOD, NE, STN, C, MAN_ID, MAN_FC, W1, T, W2, TA, ST, SKY, PREP, WF

- REG_ID : 예보구역코드 (울릉도 = 11E00101)
- TM_FC  : 발표시각 (YYYYMMDDHHMM)
- TM_EF  : 발효시각 = 예보 대상 시각 (YYYYMMDDHHMM)
- TA     : 기온
- ST     : 강수확률(%)
- SKY    : 하늘상태코드 (DB01=맑음, DB02=구름조금, DB03=구름많음, DB04=흐림)
- PREP   : 강수유무코드 (0=없음, 1=비, 2=비/눈, 3=눈, 4=눈/비 등 0이 아니면 강수 있음)
- WF     : 예보 문장 (예: "구름많고 한때 비")

Input: 없음 (호출 시점 기준 가장 최근 발표된 단기예보를 조회)
Output: fetch_ulleungdo_forecast() -> {날짜(YYYYMMDD): {"max_pop": int, "is_rainy": bool, "sky": str, "wf": str}}
        API 키가 없거나 호출/파싱에 실패하면 빈 dict를 반환한다 (호출부가 안전하게 폴백하도록).
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv(override=True)

KMA_API_KEY = os.getenv("KMA_API_KEY")
KMA_URL = "https://apihub.kma.go.kr/api/typ01/url/fct_afs_dl.php"

# 울릉도(울릉읍) 예보구역코드 — apihub stn_inf.php 조회로 확인됨
ULLEUNGDO_REG = "11E00101"

# 강수유무코드(PREP): '0'이면 강수 없음, 그 외(1=비,2=비/눈,3=눈,4=눈/비 등)는 강수 있음
_PREP_NONE = {"0", "", None, "--"}
_SKY_LABELS = {"DB01": "맑음", "DB02": "구름조금", "DB03": "구름많음", "DB04": "흐림"}
RAIN_POP_THRESHOLD = 60  # 강수확률(%) 이 값 이상이면 '비 오는 날'로 판단

# 데이터 라인의 컬럼 순서 (disp=1, 콤마 구분 기준 - 실제 응답으로 확인됨)
_COLUMNS = [
    "REG_ID", "TM_FC", "TM_EF", "MOD", "NE", "STN", "C", "MAN_ID", "MAN_FC",
    "W1", "T", "W2", "TA", "ST", "SKY", "PREP", "WF",
]


def _parse_forecast_lines(raw_text: str) -> dict:
    """fct_afs_dl.php 응답 텍스트를 날짜별 요약 dict로 변환 (테스트 용이성을 위해 파싱만 분리)"""
    by_date = {}

    for line in raw_text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue

        fields = line.split(",")
        if len(fields) < len(_COLUMNS):
            continue

        row = dict(zip(_COLUMNS, fields))
        tm_ef = row.get("TM_EF", "")
        if len(tm_ef) < 8:
            continue
        date = tm_ef[:8]  # YYYYMMDD

        try:
            pop = int(row.get("ST", "0"))
        except ValueError:
            pop = 0

        prep = row.get("PREP", "0").strip()
        sky_code = row.get("SKY", "").strip()
        wf = row.get("WF", "").strip()

        entry = by_date.setdefault(date, {"max_pop": 0, "has_precip": False, "sky_codes": [], "wf": []})
        entry["max_pop"] = max(entry["max_pop"], pop)
        if prep not in _PREP_NONE:
            entry["has_precip"] = True
        if sky_code:
            entry["sky_codes"].append(sky_code)
        if wf:
            entry["wf"].append(wf)

    result = {}
    for date, entry in by_date.items():
        is_rainy = entry["max_pop"] >= RAIN_POP_THRESHOLD or entry["has_precip"]
        sky_label = _SKY_LABELS.get(entry["sky_codes"][-1], "-") if entry["sky_codes"] else "-"
        result[date] = {
            "max_pop": entry["max_pop"],
            "is_rainy": is_rainy,
            "sky": sky_label,
            "wf": entry["wf"][-1] if entry["wf"] else "-",
        }
    return result


def fetch_ulleungdo_forecast() -> dict:
    """울릉도 단기예보를 일자별로 요약해서 반환. API 키 없음/호출 실패 시 빈 dict."""
    if not KMA_API_KEY:
        print("[weather] KMA_API_KEY가 설정되지 않아 날씨 반영을 건너뜁니다.")
        return {}

    params = {
        "reg": ULLEUNGDO_REG,
        "tmfc": "0",   # 0 = 가장 최근 발표
        "disp": "1",   # 1 = 콤마 구분 (엑셀/파싱에 적합)
        "help": "0",   # 0 = 도움말(설명) 텍스트 제외
        "authKey": KMA_API_KEY,
    }

    try:
        res = requests.get(KMA_URL, params=params, timeout=5)
        res.raise_for_status()
        text = res.text

        # apihub는 인증/파라미터 오류도 200 OK + 본문 텍스트로 내려주는 경우가 있어 별도 확인
        if "authKey" in text and ("AUTH" in text.upper() or "인증" in text):
            print(f"[weather] 기상청 API 인증 오류: {text[:200]}")
            return {}
        if "#START7777" not in text:
            print(f"[weather] 예상치 못한 응답 형식: {text[:200]}")
            return {}

        return _parse_forecast_lines(text)
    except Exception as e:
        print(f"[weather] 기상청 API 호출/파싱 실패: {e}")
        return {}


if __name__ == "__main__":
    result = fetch_ulleungdo_forecast()
    for date, info in sorted(result.items()):
        print(date, info)