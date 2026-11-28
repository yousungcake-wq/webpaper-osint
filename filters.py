#!/usr/bin/env python3
"""filters.py — 게시 직전 품질·중복 게이트 (2026-11-09)

세 가지를 담당한다. 전부 실제 사고 기록에서 나왔다.

1) 라운드업·오피니언·종목추천 판별
   한 페이지에 여러 사건을 섞은 '라운드업' 글은 요약이 뒤섞이고
   (금리 기사에 F1 우승이 붙는 식), 다음 날 같은 사실이 다른 URL로 또 올라온다.
   2026-11-09 실측: Rio Times 'The Big Read Brazil' 가 06:50·07:30 두 번 게시됨.
   오피니언(…, By 홍길동)과 종목 추천도 뉴스가 아니라서 뺀다.

2) URL 정규화
   같은 기사의 ?utm=, /amp, 끝 슬래시 차이는 같은 주소다. 기존 가드는
   문자열 완전일치라 같은 글을 다른 주소로 다시 받으면 통과했다.

3) 요약문 유사도 (교차 매체 중복)
   영문 제목이 달라도 같은 사건이면 한국어 요약이 거의 같아진다.
   실측: 채널 100건 4,950쌍 중 p99.5 = 0.117, 최댓값 0.444(실제 중복 쌍).
   임계값 0.25 는 오탐이 사실상 0 인 지점이다.
"""
import re
from urllib.parse import urlsplit

# 한 페이지가 여러 사건을 담는 글 (라운드업·브리핑·속보 블로그)
ROUNDUP_TITLE = re.compile(
    r"(?i)("
    r"daily[ _-]?brief|the big read|morning brief|evening brief|midday brief|"
    r"what to know|things to know|as it happened|live blog|live updates?|"
    r"\blive\s*[:\u2013-]|"                     # "Cop31 live: …" (2026-11-10 👎 #741)
    r"latest updates|markets? wrap|market wrap|closing bell|opening bell|"
    r"\broundup\b|\brecap\b|week in review|weekly wrap|top \d+ (stories|news|things)|"
    r"morning digest|news digest|newsletter|first thing|the brief\b|"
    # 2026-11-29 표본 #3993: 'Russo-Ukrainian war, day 1738: …' — 하루 단위 전황
    # 라운드업은 요약이 옛 사실(2024년 람슈타인 회의)을 섞는다. 1,075건 중 1건 적중.
    r"\b(war|conflict|fighting|invasion|war in ukraine)\b.{0,25}\bday\s*\d{2,4}\b"
    r")")

# 라운드업으로 보이는 URL 조각
ROUNDUP_URL = re.compile(
    r"(?i)/(daily-brief|the-big-read|live-blog|liveblog|live-updates?|roundup|"
    r"morning-brief|markets-wrap|what-to-know|live)(/|-|$)")

# 오피니언·사설
OPINION_URL = re.compile(
    r"(?i)/(opinion|opinions|commentary|voices|editorial|editorials|columns?|op-?ed)(/|$)")
OPINION_TITLE = re.compile(
    r"(?i)^(opinion|commentary|editorial|column|analysis)\s*[:\-]|"
    r",\s*by\s+[A-Z][a-z]+(\s+[A-Z][a-z]+)?$|"
    r"^(why|what|how)\s.+\?$")

# 종목 추천·시황 전망 (투자 광고)
# 오피니언·에세이 (2026-11-12: "A Rothbardian Critique of US Intervention" 가 NEWS 로 통과했다)
ESSAY = re.compile(
    r"(?i)(\bop-?ed\b|\bcommentary\b|\bcritique\b|\bessay\b|\bcolumn\b|"
    r"\bviewpoint\b|\bperspective\b|\bthe big picture\b|\bpodcast\b|\btranscript\b|"
    # 2026-11-29 표본: "America keeps forgetting what the Holodomor taught us about
    # Russia" — 1인칭 복수 + '역사가 우리에게 가르친 것'은 에세이다(비트 CONFLICT 로 통과했다).
    r"\b(taught|teaches) us\b|\bkeeps? forgetting\b)")

# 연예·왕실 — 국제 뉴스가 아니다 (2026-11-16 실측: Prince Harry·Pope 기사가 NEWS 로 통과)
CELEB = re.compile(
    r"(?i)(prince harry|prince william|princess|duchess|meghan|kate middleton|"
    r"royal family|buckingham|celebrity|red carpet|k-pop idol)")

# 자연현상·영상 클립 — 사건이 아니라 화면 (재난 사망자가 있으면 NEWS 로 남는다)
SOFT_VIDEO = re.compile(
    r"(?i)(^\s*(watch|look)\s*:|ash emission|volcanic smog|caught on camera|dramatic (video|footage)|"
    r"in pictures|photo(s)? of the (day|week))")

# 뉴스가 아닌 글 — 조언 칼럼·영화 시상·시황 요약·미리보기 목록 (2026-11-13 실측 4/4 정확)
NONNEWS = re.compile(
    r"(?ix)("
    r"\b\d+\ things\ to\ (watch|know)|call\ sheet|\#video_?news|"
    r"(wins?|won|takes?)\b.{0,30}\b(awards?|prizes?|medals?)\b|"
    r"\b(oscars?|golden\ rooster|golden\ globe|film\ festival)\b|"
    r"^(my|our)\ (wife|husband|partner|family)\b|should\ (we|i|you)\b|"
    r"\bpay\ off\b.{0,30}\bmortgage\b|here'?s\ how\ much|what\ to\ do\ if|"
    # 2026-11-29 표본: "The need for broad scope of data center policies" — 논설형
    # 제목('~의 필요성')은 사건이 아니라 주장이다.
    r"^the\ need\ for\b"
    r")")

# 건강·의학·생물학 연구 보도 — 사용자 지시(2026-11-13): "과학 연구 기사 뺌".
# 실측 659건 중 1건 적중(그 1건이 정확히 지적된 사례). 제목에 드물게만 나타나므로
# 이 규칙은 백스톱이고, 주 판정은 분류 LLM 의 STUDY 형식이 맡는다.
STUDY = re.compile(
    r"(?ix)("
    r"study\ (finds?|suggests?|shows?|reveals?)|"
    r"researchers?\ (found|say|said|report|discover)|"
    r"scientists?\ (found|say|said|discover|report)|"
    r"according\ to\ a\ (new\ )?study|"
    r"published\ in\ (the\ )?(journal|lancet|jama|nejm|bmj|nature|science|plos)|"
    r"peer-?reviewed|clinical\ trial|\b(lancet|jama|nejm|bmj)\b"
    r")")

STOCK_PICK = re.compile(
    r"(?i)(stock picks?|stocks to buy|top picks?|best stocks|"
    r"investment ideas|buy list|market outlook|worth (buying|watching))")


# ── 주제 차단 (2026-11-10 👎 분석) ────────────────────────────────────────
# 👎 11건의 사유를 세어 보니 3덩어리였다.
#   아프리카 비분쟁(4) · 스포츠/종교/생활(2: 잠비아 U23 축구, 교회 30주년)
#   · 홍보/의례(3: 장학금 수여, 대사 학교 방문, 행사 확장)
# 여기서는 국제 뉴스로서 정보 가치가 없는 **주제**를 먼저 걸러낸다.
SPORT = re.compile(
    r"(?i)\b(u-?1[5-9]|u-?2[0-3]|under-?\d{2}|national team|national squad|"
    r"world cup|premier league|la liga|serie a|bundesliga|champions league|europa league|"
    r"afcon|africa cup of nations|copa|nba|nfl|mlb|nhl|cricket|olympic|olympics|"
    r"athletics|grand prix|formula one|motor racing|nascar|indycar|motogp|"
    r"wrc|rally championship|rallycross|"      # 2026-11-12: 맨 'rally' 는 stocks rally·정치 집회를 잡는다
    r"tennis|golf|boxing|"
    r"football|soccer|midfielder|striker|goalkeeper|fixture|"  # 2026-11-15: 1001건 중 0 오탐
    r"referee|match official|linesman|"        # 2026-11-15 👎 #1409 (심판 칭찬 기사)
    r"fifa|caf|uefa|ioc)\b")

RELIGION_LIFE = re.compile(
    r"(?i)\b(pope|papal|vatican|church|cathedral|pastor|bishop|diocese|congregation|ministry\b(?! of)|"
    r"mosque|imam|rabbi|temple|anniversary|celebrates? \d+|wedding|funeral|"
    r"beauty pageant|miss world|reality show|box office|celebrity gossi?p)\b")

CSR_PROMO = re.compile(
    r"(?i)(\b(scholarships?|donat(e|es|ed|ion)|charit\w+|foundation (awards?|grants?)|"
    r"ribbon.?cutting|ground.?breaking)\b|"
    r"\b(expo|exhibition|pavilion|trade show|showcase|festival)\b.{0,45}"
    r"\b(expands?|debuts?|returns?|line.?up|edition)\b|"
    r"\b(expands?|debuts?)\b.{0,45}\b(expo|pavilion|trade show|showcase)\b)")

# ── 일상 시황 백스톱 (2026-11-12) ──────────────────────────────────────
# 형식 판정은 분류 LLM 콜에 실려 있다. 그 콜이 429/503 이면 form 이 비어 게이트가
# 꺼지는데, 무료 키는 하루에도 몇 번씩 그렇게 된다. 그때만 쓰는 **좁고 정확한** 규칙이다.
# 2026-11-12 실측(게시 212건): 17/17 정밀도(오탐 0), 재현율 63%.
# 평상시 경로가 아니다 — form 이 채워져 있으면 이 함수는 호출되지 않는다.
_MKT_VERB = (r"(rise|rises|rising|fall|falls|falling|drop|drops|gain|gains|climb|climbs|"
             r"slip|slips|jump|jumps|sink|sinks|rebound|rebounds|tumble|tumbles|extend|"
             r"extends|poised|set to|surge|surges|slide|slides|dip|dips|rally|rallies|"
             r"retreat|retreats|regain|regains|pick up|picks up|whipsaw|edge|edges|"
             r"mixed|flat|low|high|record)")
MARKET_WRAP = re.compile(
    r"(?ix)(stock\ market\ today|market\ (wrap|report|today)|earnings\ call|key\ facts|"
    r"(stocks?|shares?|index|futures|nasdaq|s&p|dow|yields?|bonds?|dollar|sterling|yen|"
    r"euro|crude)\b.{0,50}\b" + _MKT_VERB + r"|"
    + _MKT_VERB + r"\b.{0,30}\b(stocks|shares|index|futures|nasdaq|yield|dollar|wall street)|"
    r"bargain\ or\ a\ falling|target\ price|price\ target|market\ outlook|"
    r"stock\ picks|stocks\ to\ (buy|watch)|top\ gainers|top\ losers)")


def market_wrap(title):
    """일상 시황 기사인가 — LLM 형식 판정이 없을 때만 쓰는 백스톱."""
    return bool(MARKET_WRAP.search(title or ""))


# ── 나이지리아 내수 정치 (2026-11-15 👎 #1429 #1413 #819 #736) ─────────────
# 사건이 아니라 인사·당의 발언·반박·전망만 있는 기사다. 비트 분류가 이걸 CONFLICT 로
# 주는 바람에(호송대 투석 '부인') '아프리카는 분쟁만'(2026-11-10 지시) 게이트를 그대로
# 통과했다. 게시 999건에 재 보니 이 규칙은 14건(1.4%)을 잡고, 잡힌 14건이 전부 같은
# 유형이었다 — 나이지리아 인명·당명 + 발언 동사, 단 단단한 사건(사망·습격·폭격)이 없는 글.
NG_NAME = re.compile(
    r"(?i)\b(tinubu|atiku|amaechi|shettima|buhari|uzodimma|segalink|kalu|"
    r"apc|pdp|inec|nass|reps aspirant|adc)\b")
NG_SPEECH = re.compile(
    r"(?i)\b(denies|denied|flays|faults|hails|lauds|condemns|rejects|insists?|"
    r"tells?|urges?|warns?|speaks?|lists?|vows?|can win|will win|reelection|"
    r"re-election|aspirant|turbaning|campaign promises|soundbites|rally|stalwarts?)\b")
NG_HARD_EVENT = re.compile(
    r"(?i)\b(killed|killings?|dead|death toll|massacre|gunmen|airstrikes?|bomb\w*|"
    r"kidnap\w*|abduct\w*|hostage\w*|famine|displaced|troops|insurgents?|"
    r"militants?|bandits?|boko haram|ceasefire|coup)\b")


def nigeria_politics(title):
    """나이지리아 내수 정치 발언 기사인가 — '아프리카는 분쟁만' 지시의 빗나간 구멍."""
    t = title or ""
    if not NG_NAME.search(t) or not NG_SPEECH.search(t):
        return False
    return not NG_HARD_EVENT.search(t)


# ── 2026-11-22 주간 점검 (👎 45건 사유 분석) ──────────────────────────────
# 사유를 문장으로 세어 보니 4덩어리였고, 그중 셋은 기존 규칙의 **구멍**이었다.

# (1) 스포츠 — SPORT 는 리그·종목명만 알고 팀 애칭·동작어를 몰랐다.
#     👎 #1588 "Super Eagles debut"(축구), #1755 "fifth straight win"(NFL),
#     #2125 "a swim for hope"(수영), #950 "Junior Chipolopolo Arrive" 가 전부 통과했다.
#     제목에 'football'·'nfl' 이 없으면 걸리지 않는 구조였다.
#     (11-22 실측: 최근 게시 327건 중 0건 차단 — 오탐 없음)
SPORT_EXTRA = re.compile(r"(?i)("
    r"super eagles|black stars|chipolopolo|teranga lions|indomitable lions|"
    r"\bswim(ming|mer|s)?\b|\bathletics\b|\bmarathon\b|\bwrestl\w+|\bjudo\b|\btaekwondo\b|"
    r"\bbadminton\b|\bvolleyball\b|\bhandball\b|\brugby\b|\bhockey\b|\bbasketball\b|"
    r"\bhat-?trick\b|\bpenalty shootout\b|\bsemi-?finals?\b|\bquarter-?finals?\b|"
    r"\bstraight win\b|\bwinning (run|streak)\b|\bunbeaten\b|"
    # 2026-11-29 표본: "NPFL 'exile' Shooting Stars to Owerri, recommend referees'
    # delisting" 이 통과했다. 리그 약어(NPFL)와 팀 애칭은 위 어휘에 없었다.
    r"\bnpfl\b)")

# (2) 외교·행사 의례 — 사과·MOU·정상회의 '방안 모색'·의상·'협력 모색'.
#     사건이 아니라 자리다. 👎 #1584 #1599 #1627 #2025 #2341 #1774.
#     단 cyber 사고 사과(#1599 Coles 👍)는 사건이므로 제외한다.
CEREMONY = re.compile(r"(?i)("
    r"apolog(is|iz)\w+(?![^.]{0,70}(cyber|outage|customers?|data breach|glitch|service))|"
    r"\bsign(s|ed|ing)?\b.{0,60}\b(mou|memorandum|agreement|accord)\b.{0,60}"
    r"\b(social services|family protection|social protection|cultural|tourism|youth|women|"
    r"children|education)\b|"
    r"\bmou\b|"
    r"\b(wears?|wore|donned)\b.{0,45}\b(silk|dress|attire|costume|outfit)\b|"
    r"\b(drawing|draws|drew) praise\b|"
    r"\b(seeks?|seeking|explores?|mulls?)\b.{0,40}\b(cooperation|partnership|synerg\w+)\b|"
    r"\b(seek|seeks)\b.{0,35}\b(tackle|address|find|explore)\b.{0,30}\bchallenges?\b|"
    # 2026-11-29 표본: "Somalia, Djibouti sign agreement to strengthen parliamentary
    # cooperation" — 서명+의회 협력은 사건이 아니라 자리다(기존 패턴은 사회·문화만 봤다).
    r"\b(parliamentary|legislative)\s+(cooperation|exchange|ties)\b|"
    r"\b(eye|eyes|eyeing|weigh\w*|mull\w*)\b.{0,30}\b(talks|visit|summit|deal|pact)\b)")

# (3) 기업 임상·자금조달 디테일 — 사건이 아니라 파이프라인 진행 상황.
#     👎 #1955 (FDA 불승인), #2059 (8.36M 조달·Phase III), #1587 (30억 조달).
#     범위를 좁게 잡았다: 'ipo' 만으로 걸면 Anthropic IPO 처럼 큰 사건까지 날아간다.
PIPELINE = re.compile(r"(?i)("
    r"\bphase\s(i{1,3}|[123])\b|"
    r"\bfda\b.{0,50}\b(approv\w*|reject\w*|declin\w*|denies|deny|halt\w*)\b|"
    r"\b(series\s[a-c]|pre-ipo|post-ipo)\b)")

# (4) 확인되지 않은 경고·주장 — 사건이 아니라 단체·인물의 말.
#     👎 #1600 "Warning of Suspected Chemical Weapons Storage",
#     #1623 "pose threat to Somalia's existence: Somali president".
#     ⚠️ 'X says/deneid' 를 통째로 막으면 "Trump says no rush on Iran decision" 같은
#     진짜 뉴스가 죽는다(실측 327건 중 38건). 그래서 **제목이 경고문이거나,
#     발언을 콜론 뒤 인물에게 붙인 형태**만 잡는다.
HEDGED = re.compile(r"(?i)("
    r"^(warning|alert|claim|claims)\s+(of|that)\b|"
    r"\bpose(s|d)?\s+(a\s+)?(threat|risk)\s+to\b.{0,50}:\s*\S+\.?$|"
    r":\s*[A-Z]?\w*\s?(president|minister|premier|leader|spokesman|envoy)\s*\.?$)")

def topic_block(title):
    """주제 자체가 뉴스 가치 없는 것(스포츠·종교·생활·홍보/의례)이면 이유 문자열."""
    t = title or ""
    if SPORT.search(t) or SPORT_EXTRA.search(t):
        return "sport"
    if CEREMONY.search(t):
        return "ceremony"
    if PIPELINE.search(t):
        return "pipeline"
    if HEDGED.search(t):
        return "hedged"
    if RELIGION_LIFE.search(t):
        return "life"
    if CSR_PROMO.search(t):
        return "promo"
    if nigeria_politics(t):
        return "ngpolitics"
    return None

def is_digest(title, url):
    """라운드업/오피니언/종목추천이면 이유 문자열, 아니면 None."""
    t = title or ""
    u = url or ""
    if ROUNDUP_TITLE.search(t) or ROUNDUP_URL.search(u):
        return "digest"
    if OPINION_URL.search(u):
        return "opinion"
    if STOCK_PICK.search(t):
        return "stockpick"
    if ESSAY.search(t):
        return "opinion"
    if NONNEWS.search(t):
        return "nonnews"
    if CELEB.search(t):
        return "life"
    if SOFT_VIDEO.search(t):
        return "video"
    if STUDY.search(t):
        return "study"
    if OPINION_TITLE.search(t) and len(t) < 220:
        return "opinion"
    return None


def canon_url(url):
    """같은 기사를 가리키는 주소 차이를 지운다.

    https://www.Example.com/a/b/?utm_source=x#frag  →  example.com/a/b
    """
    if not url:
        return ""
    try:
        p = urlsplit(url.strip())
    except Exception:
        return url.strip().lower()
    host = p.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    if host.startswith("amp."):
        host = host[4:]
    path = re.sub(r"/amp/?$", "/", p.path)
    path = re.sub(r"/amp\.html?$", "/", path)
    path = re.sub(r"/index\.html?$", "/", path)
    path = path.rstrip("/")
    return f"{host}{path}".lower()


def _grams(s, n=3):
    s = re.sub(r"[^가-힣0-9A-Za-z ]", " ", (s or ""))
    s = re.sub(r"\s+", " ", s).strip().lower()
    if len(s) < n:
        return set()
    return {s[i:i + n] for i in range(len(s) - n + 1)}


def overlap(a, b, n=3):
    """두 한국어 요약문의 문자 n-gram 자카드 유사도 (0~1)."""
    ga, gb = _grams(a, n), _grams(b, n)
    if len(ga) < 10 or len(gb) < 10:
        return 0.0
    return len(ga & gb) / len(ga | gb)
