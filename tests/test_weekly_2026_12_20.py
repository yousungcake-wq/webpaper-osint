#!/usr/bin/env python3
"""2026-12-20 주간 점검 회귀 테스트.

계기
- 품질 표본(t.me 지난 7일 140건 중 발췌): #6596 같은 글에서 'AI을 활용한',
  'AI이 세계적인' 처럼 영문 약어 뒤 조사가 틀렸다. 7일 게시 1,161건을 세니
  AI을 16 · AI이 10 · AI은 3 · AI과 2 = 36건 중 31건이 오류(맞은 건 AI가 1·AI는 1·AI를 3·AI와 1).
  → writer.fix_particles: 받침 유무를 아는 약어만 고친다.
- state/gate.jsonl 이 12-06 04:50 에서 멈춰 있었다. log_gate() 가 commit_state() 뒤에
  있어서 게시가 없던 회차 기록이 잡 종료와 함께 사라졌다 → 호출을 커밋 앞으로 옮겼다.
- 소스: 12-13 추가한 LATAM 2개로도 LATAM 게시 5.4%(목표 16.7%). 후보 단계(forms)에서도
  LATAM 이 171/4,120 = 4.2% 라 수집 부족이 원인 → Colombia Reports·El Pais EN 추가(102→104).
"""
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)

import writer  # noqa: E402
import run_once  # noqa: E402

FAIL = []


def check(name, got, want):
    if got != want:
        FAIL.append(f"{name}: got={got!r} want={want!r}")


# 1) 실제로 나간 문장(#6596) — AI 뒤 조사
check("AI을→AI를",
      writer.fix_particles("AI을 활용한 사이버 공격 방지에 협력할 것을 요구했어요."),
      "AI를 활용한 사이버 공격 방지에 협력할 것을 요구했어요.")
check("AI이→AI가",
      writer.fix_particles("경영진에게 AI이 세계적인 공격의 촉매제가 아니라고 강조했어요."),
      "경영진에게 AI가 세계적인 공격의 촉매제가 아니라고 강조했어요.")
check("AI은→AI는", writer.fix_particles("AI은 규제가 필요해요."), "AI는 규제가 필요해요.")
check("AI과→AI와", writer.fix_particles("AI과 반도체가 맞붙었어요."), "AI와 반도체가 맞붙었어요.")
# 받침 있는 약어는 그대로(UN·OPEC·IMF), 모르는 약어는 건드리지 않는다
check("UN유지", writer.fix_particles("UN이 경고했어요."), "UN이 경고했어요.")
check("OPEC유지", writer.fix_particles("OPEC과 회담했어요."), "OPEC과 회담했어요.")
check("미지약어", writer.fix_particles("XYZ을 보냈어요."), "XYZ을 보냈어요.")
check("이미맞음", writer.fix_particles("AI가 중요해요."), "AI가 중요해요.")
# 2) korean_smooth 안에서도 고쳐진다
check("smooth경유",
      writer.korean_smooth("미 국무부가 AI을 단속 대상으로 삼았어요."),
      "미 국무부가 AI를 단속 대상으로 삼았어요.")

# 3) 소스 목록
src = open(os.path.join(BASE, "sources.txt"), encoding="utf-8").read()
for name in ("Colombia Reports", "El Pais EN"):
    check(f"소스:{name}", name in src, True)

# 4) log_gate 가 커밋보다 먼저 불린다 (소스 순서 회귀)
body = open(os.path.join(BASE, "run_once.py"), encoding="utf-8").read()
call = body.index("    log_gate(con)")
commit = body.index("        commit_state()", call - 400)
check("gate가커밋앞", call < commit, True)

if FAIL:
    print("FAIL")
    for f in FAIL:
        print(" -", f)
    sys.exit(1)
print("OK 2026-12-20")
