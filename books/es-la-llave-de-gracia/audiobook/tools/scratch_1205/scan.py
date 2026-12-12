"""1–30장 원고를 지금 생성 규칙(--hangul, readings.tsv)대로 토막 내어, 7–10장 검수에서 나온 유형을 찾는다(TTS 생성 없음).
  python3.14 tools/scratch_1205/scan.py  → 점검/자동점검_1-30장.tsv, 점검/자동점검_요약.md"""
import sys, os, re, io, json, collections, contextlib
sys.path.insert(0, os.getcwd())
import voicebox_book as V
V.HANGUL = True
OUT = V.AB / '점검' if hasattr(V, 'AB') else None
from pathlib import Path
AB = Path(os.getcwd()); OUT = AB / '점검'
KO = lambda t: len(re.sub(r'[^가-힣]', '', t))
PART = re.compile(r'^(이었다|였다|이라는|라는|이라고|라고|이란|란|이랑|랑|은|는|이|가|을|를|의|에|로|으로|와|과|도|만|에서|까지|부터|처럼|보다|이다|다)(?=[\s.,]|$)')
BAN = ['꼴', '귀에 걸린', '색유리', '적어 둔 줄', '주운 낱말', '머릿속보다']
WATCH = ['걸음', '고깔', '관광객용', '세다', '종소리', '리소토', '산타 마리아 델 마르', '바지 주머니', '나무 상자', '여자 경찰관']
CUE = re.compile(r'말이었다|뜻이었다|물음이었다|소리였다|다는 말|라는 말|냐는|하라는|자는 말|고 했다|라고 했다|물었다|대답|라는 뜻|이라는|인사였다|외침이었다|부탁이었다|농담이었다')
rows, summ, warn = [], collections.defaultdict(collections.Counter), {}
# 책 전체 대사·편지에 나온 스페인어 낱말(서술 속 라틴 낱말이 여기 없으면 영어·카탈루냐어 후보)
allseg = {}
for ch in range(1, 31):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        allseg[ch] = V.A.segments(ch)
    warn[ch] = [l.strip() for l in buf.getvalue().splitlines() if l.strip()]
SPW = set()
for ch, segs in allseg.items():
    for s in segs:
        if s['kind'] in ('say', 'letter'):
            SPW |= {w.lower() for w in re.findall(r"[A-Za-zÀ-ÿ']+", s['text'])}
def add(ch, n, typ, text, extra=''):
    rows.append((ch, n, typ, text.replace('\t', ' ').replace('\n', ' ')[:160], extra)); summ[ch][typ] += 1
for ch, segs in allseg.items():
    for n, s in enumerate(segs, 1): s['_n'] = n
    summ[ch]['조각'] = len(segs)
    for w in warn[ch]: add(ch, 0, '말투메모 경고', w)
    letters_tail = 0
    for k, s in enumerate(segs):
        n, t = s['_n'], s['text']
        try: ps = V.spoken(s, ch)
        except Exception as e: add(ch, n, '토막내기 오류', t, str(e)); continue
        summ[ch]['토막'] += len(ps)
        for b in BAN:
            if b in t: add(ch, n, '어색한 표현', t[max(0, t.find(b) - 20):t.find(b) + 30], b)
        for w in WATCH:
            if w in t and s['lang'] == 'ko': add(ch, n, '발음 확인 낱말', t[max(0, t.find(w) - 15):t.find(w) + 25], w)
        if s['kind'] in ('narr', 'letter'):
            for m in re.finditer(r"(?<![A-Za-zÀ-ÿ'’«])[A-Z](?=[.…»’'\s가-힣]|$)(?![a-zà-ÿ])", t):
                if not re.match(r"[A-Z]\w", t[m.start():m.start() + 2]):
                    add(ch, n, '알파벳 한 글자', t[max(0, m.start() - 20):m.start() + 20], m.group(0))
        for j, (l, x) in enumerate(ps):
            nxt = ps[j + 1] if j + 1 < len(ps) else None; prv = ps[j - 1] if j else None
            if l == 'ko':
                if nxt and nxt[0] == 'es' and KO(x) <= 15 and not x.rstrip('⏸').rstrip().endswith(('.', '?', '!', '…')) and prv and prv[0] == 'ko':
                    add(ch, n, '짧은 우리말 꼬리', x, f'토막 {j + 1}, 뒤: {nxt[1][:20]}')
                elif KO(x) <= 4 and s['kind'] == 'narr':
                    add(ch, n, '아주 짧은 우리말 토막', x, f'토막 {j + 1}')
                if prv and prv[0] == 'es' and PART.match(x.lstrip('‘’“” ')):
                    add(ch, n, '스페인어 뒤 조사 분리', (prv[1][-25:] + ' ▸ ' + x[:30]), f'토막 {j + 1}')
                if re.search(r'[A-Za-z]{3,}', x): add(ch, n, '한국어 토막 속 로마자', x[:80], f'토막 {j + 1}')
                if KO(x) > 420: add(ch, n, '아주 긴 우리말 토막', x[:60], f'{KO(x)}자')
            else:
                if s['kind'] == 'narr':
                    ws = re.findall(r"[A-Za-zÀ-ÿ']+", x)
                    if len(ws) == 1: add(ch, n, '낱말 하나짜리 스페인어 토막', x, f'토막 {j + 1}')
                    for w in ws:
                        if w.lower() not in SPW and len(w) > 2: add(ch, n, '대사에 없는 로마자 낱말', x[:60], w)
                if re.search(r'\d', x): add(ch, n, '스페인어 토막 속 숫자', x[:80])
        if s['kind'] == 'say':
            ws = re.findall(r"[A-Za-zÀ-ÿ']+", t)
            if '…' in t and len(ws) <= 3: add(ch, n, '말줄임표 든 짧은 대사', t, s.get('note', ''))
            j = k + 1
            while j < len(segs) and segs[j]['kind'] == 'say': j += 1
            follow = segs[j]['text'] if j < len(segs) and segs[j]['kind'] == 'narr' else ''
            key = [w.lower() for w in ws if len(w) > 3]
            hit = any(w in follow.lower() for w in key) or bool(CUE.search(follow[:400]))
            if len(ws) >= 3 and not hit: add(ch, n, '설명 없는 대사 후보', t, (s.get('gloss') or '')[:60])
        if s['kind'] == 'narr' and re.search(r'\d+[.,]\d+|\d+\s?(%|km|kg|€|m\b|cm)', t):
            m = re.search(r'\d+[.,]\d+|\d+\s?(%|km|kg|€|m\b|cm)', t); add(ch, n, '소수·단위 숫자', t[max(0, m.start() - 15):m.end() + 15])
    # 일기 꼴: 장 끝 letter+풀이 번갈이인지
    k = len(segs)
    while k > 0 and (segs[k - 1]['kind'] == 'letter' or (k > 1 and segs[k - 2]['kind'] == 'letter')): k -= 1
    nl = sum(x['kind'] == 'letter' for x in segs[k:])
    summ[ch]['끝 일기 줄'] = nl
    lets = [i for i, x in enumerate(segs) if x['kind'] == 'letter']
    run = max((sum(1 for _ in g) for _, g in __import__('itertools').groupby(range(len(segs)), key=lambda i: segs[i]['kind'] == 'letter') if _), default=0)
    if run >= 3: add(ch, 0, '편지·일기 몰아 읽기', f'letter 조각이 {run}개 이어짐')
    scenes = len({x.get('scene') for x in segs if x.get('scene')}); imgs = len(list((AB / 'video' / 'img').glob(f'ch{ch:02d}_s*.png')))
    summ[ch]['장면'] = scenes; summ[ch]['그림'] = imgs
tags = json.loads((AB / 'tools' / 'editor' / 'final_tags.json').read_text())
OUT.mkdir(exist_ok=True)
(OUT / '자동점검_1-30장.tsv').write_text('장\t조각\t유형\t글\t덧붙임\n' + ''.join('\t'.join(map(str, r)) + '\n' for r in rows))
types = [t for t, _ in collections.Counter(r[2] for r in rows).most_common()]
md = ['# 자동 점검 요약 (1–30장)', '', '원고를 지금 생성 규칙대로 토막 내어 찾은 건수. 낱낱의 줄은 `자동점검_1-30장.tsv`.', '', '| 장 | 최종본 판 | 조각 | 토막 | 일기 줄 | ' + ' | '.join(types) + ' |', '|' + '---|' * (5 + len(types))]
for ch in range(1, 31):
    c = summ[ch]; md.append(f"| {ch} | {tags[str(ch)]['tag']} | {c['조각']} | {c['토막']} | {c['끝 일기 줄']} | " + ' | '.join(str(c[t] or '') for t in types) + ' |')
tot = collections.Counter(r[2] for r in rows)
md.append('| 합계 | | | | | ' + ' | '.join(str(tot[t]) for t in types) + ' |')
(OUT / '자동점검_요약.md').write_text('\n'.join(md) + '\n')
print('\n'.join(md))
