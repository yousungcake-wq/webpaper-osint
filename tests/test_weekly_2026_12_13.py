#!/usr/bin/env python3
"""2026-12-13 주간 점검 회귀 테스트.

계기
- 👎 5577 (Aftermath, 12-08): 요약 끝에 'Around 400 people are expected to be laid
  off across Electronic Arts.' 라는 **번역 안 된 영문 문장**이 붙어 나갔다.
  7일 게시 1,161건을 훑으니 같은 유형이 5건(#5447·#5577·#5662·#6024·#6028)이었다.
  원인은 og:description 이 영어일 때 translate() 가 원문을 그대로 돌려주는 폴백.
- 같은 글에서 '…밝혔음.' 처럼 명사형 어미로 끝난 문장도 나왔다.
- 소스: 'GN Bloomberg' 가 164/164 회차에서 RemoteDisconnected 로 실패해
  수집 오류 회차가 100%였다. 같은 주 LATAM 게시 비중은 4.0%(목표 16.7%)로
  3주 연속 얇았다 — Buenos Aires Herald·MercoPress 를 넣어 후보를 늘린다.
"""
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)

import writer  # noqa: E402

FAIL = []


def check(name, got, want):
    if got != want:
        FAIL.append(f"{name}: got={got!r} want={want!r}")


# 1) 실제로 나간 요약 5건 — 영문 문장은 사라지고 한국어는 남아야 한다
CASES = [
    ("폼페오가 벅클리 회의에서 엔비디아 CEO를 비난하고 이란 전쟁 지지를 표명했어요."
     " Pompeo backs war in Iran at Buckley conference.",
     "폼페오가 벅클리 회의에서 엔비디아 CEO를 비난하고 이란 전쟁 지지를 표명했어요."),
    ("More than 100,000 South Sudanese at risk of famine: UN-backed agency Arab News "
     "남수단에서 10만명 이상이 기아 위험에 처했어요. UN 지원 기관이 경고했어요.",
     "남수단에서 10만명 이상이 기아 위험에 처했어요. UN 지원 기관이 경고했어요."),
]
for i, (src, want) in enumerate(CASES, 1):
    check(f"영문누출{i}", writer.strip_untranslated(src), want)

# 2) 한국어 문장 안의 고유명사·인용은 건드리지 않는다
KO = "미국이 멕시코를 상대로 관세 압박 수위를 높이면서 무역 합의 가능성이 낮아졌어요."
check("한국어유지", writer.strip_untranslated(KO), KO)
check("약어유지", writer.strip_untranslated("U.S. prosecutors say the case is closed."),
      "U.S. prosecutors say the case is closed.")

# 3) '음.' 어미 → 해요체
check("음어미", writer.korean_smooth("EA 측은 이를 표준 디스클로저라고 밝혔음."),
      "EA 측은 이를 표준 디스클로저라고 밝혔어요.")

# 4) 소스 목록 — 죽은 소스가 되살아나지 않게
src = open(os.path.join(BASE, "sources.txt"), encoding="utf-8").read()
check("GN블룸버그제거", "GN Bloomberg" in src, False)
for name in ("BBC Business", "BA Herald", "MercoPress"):
    check(f"소스:{name}", name in src, True)

if FAIL:
    print("FAIL")
    for f in FAIL:
        print(" -", f)
    sys.exit(1)
print("OK 2026-12-13")
