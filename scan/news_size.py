# 소식의 크기: 큰 소식(2)·작은 소식(0) (해기 2026-12-30 "크다 작다 판단할 고민해봐")
# 전에는 제목에 warn·인수 같은 말만 있으면 큰 소식이라, 유명인 경고·의견 글과 같은 합병 이야기의 반복이 물길 공부를 차지했음(14일치 168건).
# 큰 소식 = 네 가지를 다 지나야 함
#  1) 그 회사 이야기인가   : 'SK이노베이션'은 SK 소식이 아님
#  2) 실제로 일어난 일인가 : 승인·체결·완료·무산·전망 낮춤 같은 일. 누가 경고했다·목표가·~설·검토·물음표 제목은 작은 소식
#  3) 이익이나 돈길을 바꿀 크기인가 : 회사가 낸 실적 전망 변화·정부 규제는 그 자체로 큼. 인수·매각·계약은 1조 원(10억 달러) 이상이거나 서로 다른 언론사 셋 이상
#  4) 새 일인가            : 같은 회사의 같은 종류·같은 단계는 7일에 한 번 (발표 → 승인 → 완료 → 무산은 단계가 다르니 다시 큼)
# 제목만 보고 가르는 것이라 사실 확인은 공부(flow_study.py)에서 출처 둘 이상으로 한다. Claude 사용량 0.
import re, datetime
JOSA = r'(?:은|는|이|가|의|을|를|과|와|에|도|서|만|로|으로|에서|에게)?(?![0-9A-Za-z가-힣])'
MA = re.compile(r'\bacqui(?:re[sd]?|ring|sition)\b|takeover|buyout|\bmerg(?:er|es?|ed|ing)\b|인수|합병|M&A|매각|지분 ?(?:취득|매입)', re.I)
DEAL = re.compile(r'\b(?:contract|order|award(?:ed|s)?|supply (?:deal|agreement))\b|수주|공급 ?계약|단일판매|증설|대규모 투자', re.I)
CUT = r'(?:cuts?|lowers?|slashes|trims|raises?|lifts?|boosts?|hikes?)\b(?:\s+\S+){0,4}?\s+(?:guidance|outlook|forecast)|profit warning|warns? (?:of|on) (?:lower|weaker?|slower|falling) (?:\w+ )?(?:profit|sales|revenue|demand|earnings)|preannounc\w*'
GUIDE = re.compile(CUT + r'|실적 ?(?:경고|쇼크)|어닝 ?(?:쇼크|서프라이즈)|(?:가이던스|실적 전망)[^.]{0,12}(?:하향|상향|낮|올)', re.I)
RULE = re.compile(r'(?:export (?:curb|control|ban|restriction)s?|chip (?:bill|export)|tariffs?|antitrust|sanctions?|수출 ?(?:통제|규제|금지|제한)|관세|반독점)', re.I)
RULE_DO = re.compile(r'\b(?:pass(?:es|ed)?|signs?|signed|impos\w+|bans?|banned|approv\w+|blocks?|blocked|takes? effect|lets? .{0,20}pass)\b|통과|발효|시행|부과|금지|승인|서명', re.I)
OP_EN = re.compile(r'\?|\bwarn|\bsays?\b|\bsaid\b|\bcould\b|\bwould\b|\bmay\b|\bmight\b|\bshould\b|\bwhy\b|\bhow\b|expects?|analyst|price target|cramer|burry|dan ives|\bbulls?\b|\bbears?\b|stock alert|net worth|takeaways|rumou?r|talks|in spotlight|pending', re.I)
OP_KO = re.compile(r'\?|특징주|목표가|목표주가|\[?기업분석|\[분석|리스크|가능성|전망[^치]|기대|검토|추진|합병설|인수설|재점화|우려|논란|주간 ?브리핑|결산|10대 뉴스|영상|이유|뜯어보니|해부|득실|노조|의혹|수사|소환|갈등|과제|시너지|재산분할|년 만에 통합|인기뉴스|소송|눈앞|도전|공략|노린|앞두고|관측|전략|승부수|돌아보|주요 ?공시|(?:수주|계약|인수|매각)에도|^\'?20\d\d')
# 단계: 뒤집힘 > 끝남 > 승인 > 발표
# 큰 계약은 '새로 따낸 한 건'만: 금액과 수주·계약이 붙어 있어야 하고, 쌓인 합계(잔고·총액·누적)는 새 일이 아님
WON = re.compile(r'(?:조|억)\s?(?:원|달러|불)?(?:\s?(?:규모|대|어치))?(?:의|에)?\s?(?:\S+\s){0,3}?\S*(?:수주|공급 ?계약|계약|증설|투자)|(?:수주|공급 ?계약|계약 체결)[^.]{0,12}\d[\d,.]*\s?(?:조|억)|\b(?:wins?|won|awarded|signs?|signed|secures?|lands?)\b', re.I)
SUM = re.compile(r'잔고|총액|누적|합산|연간|올해|눈앞|돌파|싹쓸이|쓸어|실적|넘어|넘겨|넘었|넘긴|몰렸|\d+대 ?(?:건설사|그룹|기업)|\d+곳|동시 수주|backlog|total', re.I)   # 12/30: '수주 5조원 넘어'·'10대 건설사 71조 수주'도 쌓인 합계
STEP = [('무산·연기', re.compile(r'무산|불발|연기|해지|중단|철회|terminat|scrap|calls? off|abandon|delay', re.I)), ('끝남', re.compile(r'완료|마무리|납입|complet|closes?\b|closed|신규 보유|품으로|출범', re.I)),
        ('승인', re.compile(r'승인|통과|의결|approv|clears?\b', re.I)), ('발표', re.compile(r'체결|합의|확정|결정|최종|계약|공시|억 ?원?에|조 ?원?에|억 ?원? ?(?:인수|투입)|조 ?원? ?(?:인수|투입)|\bto (?:acquire|buy|sell)\b|\bacquires\b|agree[sd]? to|acquisition of|\bawarded\b|\bwins?\b|\bsigns?\b|수주', re.I))]


def about(t, names, kr):
    """제목이 그 회사 이야기인가. names = 이름들(한국은 회사 이름, 미국은 티커·영어 이름)"""
    if kr: return any(re.search(r'(?<![0-9A-Za-z가-힣])' + re.escape(n) + JOSA, t) for n in names if n)
    return any(re.search(rf'\b{re.escape(n)}\b', t, re.I) for n in names if n)


def amount(t):
    """제목 속 가장 큰 금액(억 원). 달러는 1,400원으로 어림(크기만 가름)"""
    v = [0.0]; n = r'(\d[\d,]*(?:\.\d+)?)'; f = lambda x: float(x.replace(',', ''))
    v += [f(a) * 10000 for a in re.findall(n + r'\s?조', t)] + [f(a) for a in re.findall(n + r'\s?억(?! ?(?:달러|불))', t)] + [f(a) * 1400 for a in re.findall(n + r'\s?억 ?(?:달러|불)', t)]
    v += [f(a) * 14000 for a in re.findall(r'\$\s?' + n + r'\s?(?:billion|bn|b)\b', t, re.I)] + [f(a) * 14 for a in re.findall(r'\$\s?' + n + r'\s?(?:million|mn|m)\b', t, re.I)]
    return max(v)


def size(x, names):
    """(크기, 종류, 단계, 까닭). x = 소식 한 줄(t 제목, s 종목, srcs 쓴 언론사들)"""
    t = re.sub(r'\s+-\s+[^-]+$', '', x['t']); kr = bool(re.search(r'\.K[SQ]$', x['s'])); no = lambda w: (0, '', '', w)
    if not about(t, names, kr): return no('다른 회사 이야기')
    g = GUIDE.search(t)
    if g and not (OP_KO if kr else re.compile(r'\?|analyst|price target', re.I)).search(t):
        if kr or about(t[:g.start()], names, kr): return 2, '실적 전망', '', '회사 실적 전망이 바뀜'   # 영어는 회사가 주어일 때만 (조사 회사·증권사가 바꾼 전망은 아님)
    if RULE.search(t) and RULE_DO.search(t) and not re.search(r'\?|could|may|might|가능성|검토|우려', t, re.I): return 2, '정부 규제', '시행' if re.search(r'\bsign|\blets?\b|takes? effect|impos|서명|발효|시행|부과', t, re.I) else '통과', '정부 규제가 실제로 움직임'
    k = '인수·매각' if MA.search(t) else '큰 계약' if DEAL.search(t) else ''
    if not k: return no('인수·계약·전망·규제가 아님')
    if (OP_KO if kr else OP_EN).search(t): return no('의견·전망·소문')
    st = next((n for n, r in STEP if r.search(t)), '')
    if not st: return no('일어난 일인지 제목으로 모름')
    if k == '큰 계약' and (not WON.search(t) or SUM.search(t)): return no('새로 따낸 계약 한 건이 아님')
    a = amount(t); m = len(set(x.get('srcs') or []))
    if a >= 10000: return 2, k, st, '1조 원(10억 달러) 이상'
    if k == '인수·매각' and m >= 3: return 2, k, st, f'언론사 {m}곳'
    return no('크기가 작거나 한두 곳만 씀')


def grade(L, names_of):
    """시간 차례로 크기를 매김. 같은 회사·종류·단계는 7일에 한 번만 크게, 이미 더 나아간 일의 앞 단계(승인 뒤의 '발표' 기사)도 되풀이"""
    last = {}; go = ['발표', '승인', '끝남']
    for x in sorted(L, key=lambda x: x['d']):
        z, k, st, w = size(x, names_of(x)); d = datetime.date.fromisoformat(x['d'][:10])
        seen = [o for (s_, k_, t_), o in last.items() if s_ == x['s'] and k_ == k and (t_ == st or (st in go and t_ in go and go.index(t_) > go.index(st)))]
        if z and any((d - o).days < 7 for o in seen): z, w = 0, '같은 일의 되풀이'
        elif z: last[(x['s'], k, st)] = d
        x.update(lv=z, kind=k, step=st, lvw=w)
    return L
