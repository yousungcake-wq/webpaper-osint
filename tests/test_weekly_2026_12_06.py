#!/usr/bin/env python3
"""2026-12-06 주간 점검 회귀 테스트.

계기
- 👎 4550 (Yonhap EN, 12-02): 원문 제목은 'Lee instructs…' 인데 요약이
  '윤석열 대통령'으로 나갔다(현직 대통령 이름 오기). 같은 오기가 👎 1774
  (11-16) 에서도 있었다 — 모델이 성(姓)만 보고 이름을 채워 넣는 유형.
- 👎 4122 (12-02) 지적 글에서 해요체 이탈('…했다.') 확인. 7일 표본 1,235건 중
  21건(1.7%)이 평서체로 나갔다. 원인은 writer.to_haeyo 의 ENDINGS 목록이
  했다/됐다/밝혔다/전했다/말했다/강조했다 6개만 잡던 것.
- 주간 점검의 '수집 성공률 0/0회' 는 :memory: DB 의 runs 테이블을 읽어서
  구조적으로 항상 0 이었다(3주 연속).
"""
import os
import sys
import tempfile

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)

import llm  # noqa: E402
import osint  # noqa: E402
import writer  # noqa: E402

FAIL = []


def check(name, got, want):
    if got != want:
        FAIL.append(f"{name}: got={got!r} want={want!r}")


# 1) 해요체 — 2026-11-28~12-05 표본에서 평서체로 새어 나간 문장들
HAEYO = [
    ("브리엄은 Fox News 진행자로서 AI 관련 발언을 했다.",
     "브리엄은 Fox News 진행자로서 AI 관련 발언을 했어요."),
    ("상장을 성공적으로 마쳤다.", "상장을 성공적으로 마쳤어요."),
    ("외교적 파장을 일으켰다.", "외교적 파장을 일으켰어요."),
    ("항소심 선고를 내렸다.", "항소심 선고를 내렸어요."),
    ("보복 관세 검토에 나섰다.", "보복 관세 검토에 나섰어요."),
    ("선박이 기뢰를 만났다.", "선박이 기뢰를 만났어요."),
    ("기쁨을 드러냈다.", "기쁨을 드러냈어요."),
    ("총리를 선출하게 됩니다.", "총리를 선출하게 돼요."),
]
for src, want in HAEYO:
    check(f"haeyo:{src[:14]}", writer.to_haeyo(src), want)

# 이미 맞는 문장은 건드리지 않는다
for src in ("시장은 열렸어요.", "그는 갔어요. 물가는 올랐어요."):
    check(f"haeyo-idempotent:{src[:10]}", writer.to_haeyo(src), src)

# 2) 인명 규칙 — 성만 나온 인물의 이름을 채우지 말라는 지시가 프롬프트에 있어야 한다
p = llm.prompt_for("Lee instructs diplomatic missions", "본문")
check("prompt:성만", "이름을 지어내지 마라" in p, True)
check("prompt:직함한국어", "한국어로" in p and "영어 직함을 그대로 남기지 마라" in p, True)
check("prompt:신분", "현재 신분을 단정하지 마라" in p, True)

# 2b) 트럼프 직위 — 같은 시기 게시분이 '전 대통령'(26건)과 '대통령'(61건)으로 갈렸다
check("glossary:트럼프",
      writer.korean_smooth("도널드 트럼프 전 대통령이 중간선거를 언급했어요."),
      "도널드 트럼프 대통령이 중간선거를 언급했어요.")


# 3) 수집 회차 로그 — 0/0 이 아니라 파일에서 읽는다
old = osint.COLLECT_LOG
tmp = tempfile.mktemp(suffix=".jsonl")
with open(tmp, "w", encoding="utf-8") as f:
    f.write('{"a": "2026-12-05 22:00 UTC", "ok": 1, "n": 7, "e": 0}\n')
    f.write('{"a": "2026-12-05 22:05 UTC", "ok": 0, "n": 3, "e": 2}\n')
    f.write('{"a": "2026-01-01 00:00 UTC", "ok": 1, "n": 9, "e": 0}\n')
osint.COLLECT_LOG = tmp
got = osint.collect_runs(osint.now_utc().replace(day=5, month=12, year=2026, hour=0, minute=0,
                                                second=0, microsecond=0))
check("collect_runs:len", len(got), 2)          # 2026-01-01 줄은 걸러진다
check("collect_runs:sum", sum(d["n"] for d in got), 10)
check("collect_runs:fail", sum(1 for d in got if not d["ok"]), 1)
os.remove(tmp)
osint.COLLECT_LOG = old

# 4) 소스 목록에 LATAM 추가분이 살아 있는지(형식 포함)
src = open(os.path.join(BASE, "sources.txt"), encoding="utf-8").read().splitlines()
check("sources:latam", any(l.startswith("politics|Global Voices LatAm|") for l in src), True)
bad = [l for l in src if l.strip() and len(l.split("|")) != 3]
check("sources:format", bad, [])

if FAIL:
    print("FAIL")
    for f in FAIL:
        print("  -", f)
    sys.exit(1)
print(f"ok — {len(HAEYO)} haeyo cases, prompt rules, collect log, sources")
