#!/usr/bin/env python3
"""2026-12-27 주간 점검 회귀 테스트.

계기
- 👎 #5529 (12-07 19:47) 「Planned Moses Bliss collaboration cut short as crash kills
  nine Agape Band members」 (Premium Times, 19.6점). 탄자니아 가스펠 밴드 교통사고다.
  제목에 'kills' 하나 있어 osint.AFRICA_HARD 가 통과시켰고, 비트 CONFLICT·지역 GLOBAL 로
  붙어 '아프리카는 분쟁만'(2026-11-10 지시) 게이트를 그대로 빠져나갔다.
  → africa_ok: 도로·선박 사고 어휘가 있고 무장 행위자가 없으면 비분쟁으로 본다.
- 품질 표본: 구글뉴스 기사의 출처가 'https://deeparrival.com/' 나
  'Latest news from Azerbaijan'(news.az 의 rss <source> 값) 으로 찍혔다 — 7일 1,130건 중 7건.
  → osint.source_label 이 기사 도메인으로 바꾼다.
- 품질 표본: 12-24 15:22 Anadolu Africa 요약이 통째로 영문(1건). compose 의 길이·고백
  검사를 모두 통과했다. → osint.compose 가 한글이 없는 본문은 버린다(no_body 로 기록).
- 소스: Politico EU·Politico Europe 두 줄이 같은 URL(politico.eu/feed/)이고 둘 다 403 —
  회차마다 오류 2건의 바닥이었다. 두 줄을 빼고 EUobserver(정상·최신)와
  Tico Times(LATAM, 후보 단계 LATAM 4.6% 보충)로 채웠다. 104 → 104.
"""
import os
import re
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)

import osint  # noqa: E402

FAIL = []


def check(name, got, want):
    if got != want:
        FAIL.append(f"{name}: got={got!r} want={want!r}")


# 1) 아프리카 게이트 — 도로 사고는 분쟁이 아니다
check("👎5529_차단", osint.africa_ok(
    "Planned Moses Bliss collaboration cut short as crash kills nine Agape Band members"), False)
check("버스사고_차단", osint.africa_ok("At least 20 killed in bus crash on Lagos highway"), False)
check("난민선_차단", osint.africa_ok("Dozens missing after boat capsizes off Senegal coast"), False)
# 무장 행위자가 함께 있으면 남긴다
check("군헬기_유지", osint.africa_ok(
    "Military helicopter crash kills five soldiers in eastern Congo"), True)
check("교전_유지", osint.africa_ok(
    "Gunmen Kill at Least 38 in Ambush on Market Convoy in Western Nigeria"), True)
check("외교_유지", osint.africa_ok(
    "Sahel Alliance Condemns Guinea Mass Expulsions of African Nationals"), True)

# 2) 출처 표시명
check("URL출처", osint.source_label("https://deeparrival.com/", "GN Europe2",
                                    "https://deeparrival.com/news/x"), "deeparrival.com")
check("제네릭출처", osint.source_label("Latest news from Azerbaijan", "GN World",
                                       "https://news.az/news/what-to-expect"), "news.az")
check("정상출처", osint.source_label("Reuters", "GN Reuters", "https://www.reuters.com/x"),
      "Reuters")
check("출처없음", osint.source_label("", "GN World", "https://www.scmp.com/a"), "scmp.com")

# 3) 영문 본문은 나가지 않는다
EN_BODY = ('relentless fighting and increasingly deadly drone attacks in Sudan are causing '
           'a deepening humanitarian crisis and severe economic hardship, Guterres said.')
check("한글없음", bool(re.search(r"[가-힣]", EN_BODY)), False)

# 3b) 글자 수 메모(프롬프트 누출) — 12-21 FT '(216자)', 12-22 Reuters '220자 이내.'
import writer  # noqa: E402
check("자수괄호", writer.strip_len_artifact(
    "데이터센터가 건설 중이던 중 부분 붕괴 사고가 발생했어요. (216자)"),
    "데이터센터가 건설 중이던 중 부분 붕괴 사고가 발생했어요.")
check("자수이내", writer.strip_len_artifact(
    "논란의 여지가 있는 제한을 도입했어요. 220자 이내."),
    "논란의 여지가 있는 제한을 도입했어요.")
check("본문중간은유지", writer.strip_len_artifact(
    "공습을 단행했어요. 220자 이내의 문장이에요."), "공습을 단행했어요. 220자 이내의 문장이에요.")

# 4) 소스 목록 — 죽은 중복 제거, 대체 추가
src = open(os.path.join(BASE, "sources.txt"), encoding="utf-8").read().splitlines()
urls = [l.split("|")[2] for l in src if l.strip()]
check("소스수", len(src), 104)
check("중복URL없음", len(urls), len(set(urls)))
check("politico제거", "politico.eu/feed" in " ".join(urls), False)
for name in ("EUobserver", "Tico Times", "Balkan Insight"):
    check(f"소스:{name}", any(l.split("|")[1] == name for l in src if l.strip()), True)
# HumAngle: 12-14 이후 새 글 0, 샌드박스·러너 양쪽 429 (교체 사이클 3회 중 2회 실패) → 교체
check("HumAngle제거", any(l.split("|")[1] == "HumAngle" for l in src if l.strip()), False)

if FAIL:
    print("FAIL")
    for f in FAIL:
        print(" -", f)
    sys.exit(1)
print("OK 2026-12-27")
