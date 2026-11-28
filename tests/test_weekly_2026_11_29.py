#!/usr/bin/env python3
"""주간 점검(2026-11-29) 반영분 — 회귀 테스트 (네트워크 불필요).

이번 주 👎 는 0건이었다(마지막 반응 11-20). 대신 **채널 표본 20건**에서 나온
품질 결함 4종을 고쳤다. 각 규칙은 최근 게시 1,073건에 재 보니 정확히 1건씩만
잡았다(합계 0.4%, 오탐 0).

  · #3979 NPFL 'exile' Shooting Stars …        → 스포츠(리그 약어)
  · #3980 Somalia, Djibouti sign agreement …   → 의례(의회 협력)
  · #3988 America keeps forgetting what the
          Holodomor taught us about Russia      → 에세이(1인칭 복수)
  · #3983 The need for broad scope of data
          center policies                      → 논설형 제목

  python3 tests/test_weekly_2026_11_29.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import filters  # noqa: E402
import osint    # noqa: E402

FAIL = []


def blocked(title, expect, why):
    got = filters.topic_block(title) or filters.is_digest(title, "")
    if expect and not got:
        FAIL.append(f"막아야 하는데 통과: {title!r} ({why})")
    elif not expect and got:
        FAIL.append(f"통과해야 하는데 막힘({got}): {title!r} ({why})")


# ── 막아야 한다: 실제 게시된 표본 ────────────────────────────────────────
blocked("NPFL ‘exile’ Shooting Stars to Owerri, recommend referees’ delisting",
        True, "#3979 축구")
blocked("Somalia, Djibouti sign agreement to strengthen parliamentary cooperation",
        True, "#3980 의례")
blocked("America keeps forgetting what the Holodomor taught us about Russia",
        True, "#3988 에세이")
blocked("The need for broad scope of data center policies", True, "#3983 논설")
blocked("Russo-Ukrainian war, day 1738: Germany, EU, and Hungary move on Ukraine’s support",
        True, "#3993 전쟁일지 라운드업")

# ── 통과해야 한다: 오탐 방지 ─────────────────────────────────────────────
blocked("US and China sign trade deal to cut tariffs", False, "실제 통상 뉴스")
blocked("Parliamentary election results announced in Georgia", False, "실제 선거 뉴스")
blocked("Data center demand surges in Virginia", False, "실제 산업 뉴스")
blocked("Ministers sign accord on grain exports through the Black Sea", False, "실제 협정")
blocked("Ukraine war: 3 killed in day of strikes", False, "실제 전황 뉴스")

# ── 요약 자기고백 게이트 (#3985) ─────────────────────────────────────────
CASES = [
    ("레바논과 이스라엘 간 휴전이 2년을 맞아 주목받고 있어요. "
     "스니펫에 수치나 인용이 없어 세부 내용은 확인할 수 없어요.", True),
    ("수단 정치 단체들이 스위스 회담에서 휴전에 합의했어요. "
     "안보와 정치 절차를 연계하기로 했습니다.", False),
    ("피해 규모는 아직 확인되지 않았어요. 당국은 구조 작업을 이어가고 있어요.", False),
]
for body, expect in CASES:
    got = bool(osint.META_ADMIT.search(body))
    if got != expect:
        FAIL.append(f"META_ADMIT {got} != {expect}: {body!r}")

if FAIL:
    print("FAIL %d" % len(FAIL))
    for f in FAIL:
        print("  -", f)
    sys.exit(1)
print("OK  tests/test_weekly_2026_11_29.py (11 assertions)")
