"""12-10 Mike "대본 글로 바꿔": 음성용 대본(voicebox/script/chNN_ko.tsv) → 화면 자막용 글(video/sub_script/chNN.tsv).
  조각 번호(1부터) → 화면 글. render.py가 SUB_SCRIPT=1일 때 서술 자막으로 쓴다.
  - ⟦es:…⟧는 원어 철자 그대로, 토막·쉼 표시(‖ ⏸ ¦)는 지운다.
  - 소리 나는 대로 적은 것은 화면용으로 되돌린다: 똥안→동안, readings.tsv의 발음 표기, 책 원고에 원어로 있던 낱말의 한글 표기(야베를→llave를),
    풀어 쓴 숫자(천구백 칠십팔년→1978년). 되돌릴 짝을 책 원고의 같은 조각에서 찾았을 때만 바꾼다.
  /opt/homebrew/bin/python3.14 tools/make_sub_script.py [장 ...]   → 바꾼 것·못 바꾼 것 표를 출력
"""
import sys, re, difflib, collections, unicodedata, io, contextlib
from pathlib import Path
AB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AB))
_argv, sys.argv = sys.argv, ['x']
with contextlib.redirect_stdout(io.StringIO()):
    import voicebox_book as V
sys.argv = _argv
LAT = r"[A-Za-zÁÉÍÓÚÑÜáéíóúñüàèòçï·']+"
INI = ['g', 'k', 'n', 'd', 't', 'l', 'm', 'b', 'p', 's', 's', '', 'j', 'ch', 'ch', 'k', 't', 'p', 'h']
MED = ['a', 'e', 'ia', 'ie', 'o', 'e', 'io', 'ie', 'o', 'ua', 'ue', 'ue', 'io', 'u', 'uo', 'ue', 'ui', 'iu', '', 'i', 'i']
FIN = ['', 'k', 'k', 'k', 'n', 'n', 'n', 't', 'l', 'l', 'l', 'l', 'l', 'l', 'l', 'l', 'm', 'p', 'p', 's', 's', 'n', 't', 't', 'k', 't', 'p', 't']
LETTER = {'m': '엠', 'd': '디', 'h': '에이치', 's': '에스', 'es': '이에스', 'th': '티에이치', 'y': '와이'}
JOSA = r'(?:은|는|이|가|을|를|의|에|와|과|도|로|으로|만|에서|에게|까지|보다|처럼|라고|이라고|라고만|이라고만|라는|이라는|였다|이었다|이다|인데|이냐고|냐고|과는|와는|에는|로는|란|이란|라|야|이야|들|들이|들은|들을|에도|이었고|였고|이고|고|입니다|예요|이에요)?'


def squash(s):
    return re.sub(r'(.)\1+', r'\1', s)


def rom(h):
    out = ''
    for c in h:
        k = ord(c) - 0xAC00
        if not 0 <= k < 11172:
            return None
        out += INI[k // 588] + MED[(k % 588) // 28] + FIN[k % 28]
    return squash(out)


def norm(w):
    w = w.lower().replace('ñ', 'ni').replace('·', '').replace("'", '').replace('ç', 's')
    w = ''.join(c for c in unicodedata.normalize('NFD', w) if not unicodedata.combining(c))
    for a, b in (('ch', 'C'), ('ll', 'i'), ('rr', 'l'), ('qu', 'k'), ('gue', 'ge_'), ('gui', 'gi_')):
        w = w.replace(a, b)
    w = re.sub(r'g(?=[ei](?!_))', 'h', w).replace('_', '')
    w = re.sub(r'c(?=[ei])', 's', w).replace('c', 'k').replace('C', 'ch')
    w = w.replace('h', '') if 'ch' not in w else re.sub(r'(?<!c)h', '', w)
    w = re.sub(r'g(?=[ei])', 'g', w)
    for a, b in (('v', 'b'), ('z', 's'), ('j', 'h'), ('x', 'ks'), ('f', 'p'), ('y', 'i'), ('r', 'l'), ('q', 'k'), ('w', 'u')):
        w = w.replace(a, b)
    return squash(w)


def norm_j(w):      # j·ge·gi는 위에서 h가 지워지므로 따로: 원래 낱말에서 직접
    w0 = w.lower()
    w0 = re.sub(r'j|g(?=[eiéí])', 'H', w0)
    return norm(w0.replace('H', '\x00')).replace('\x00', 'h')


def fixes(ch):
    fx = []
    for l in (AB / 'voicebox' / 'readings.tsv').read_text().splitlines():
        c = l.split('\t')
        if len(c) < 3 or l.startswith('#') or c[0] not in ('*', str(ch)) or c[1] == c[2] or len(c[2]) < 2:
            continue
        if re.search('[⏸¦]', c[2]) or re.search(r'[A-Za-zÁ-ú]{3,}', c[1]) or '조안' in c[1]:
            continue
        fx.append((c[2], c[1]))
    return fx


ALLBOOK = set()
with contextlib.redirect_stdout(io.StringIO()):
    for _c in range(1, 31):
        ALLBOOK |= set(re.findall(r'[가-힣]+', ' '.join(s['text'] for s in V.A.segments(_c))))
OVERRIDE = {(5, 58): [('그리고 이, 5.', '그리고 2, 5.')]}
KEEP = {'joan'}          # 호안(12-07 Mike): 들리는 대로 한글로 둔다


def build(ch, log):
    sc, segs = V.script_ko(ch), V.A.segments(ch)
    bookwords = ALLBOOK
    out = {}
    for n, raw in sc.items():
        seg = segs[n - 1]
        if seg['who'] != 'narr' or seg['kind'] == 'title':
            continue
        es = []
        t = re.sub(r'⟦es:([^⟧]*)⟧', lambda m: (es.append(m.group(1)) or f'\x01{len(es) - 1}\x02'), raw)
        t = re.sub(r'[‖⏸¦]', ' ', t)
        t = re.sub(r'(\S)똥안', r'\1 동안', t)
        for a_, b_ in fixes(ch):
            if a_ in t:
                t = t.replace(a_, b_); log['읽기표'][(a_, b_)] += 1
        book = seg['text']
        # 숫자: 책 어절(숫자 든 것)을 읽는 글로 바꿔 보고 대본에 그대로 있으면 책 어절로
        for w in sorted(set(re.findall(r'\S*\d\S*', book)), key=len, reverse=True):
            w = w.strip('.,?!…»«"\'()')
            sp = V.ko_digits(w)
            sp = re.sub(r'(\S)똥안', r'\1 동안', sp)
            if sp == w or not re.search('[가-힣]', sp):
                continue
            bare = not re.search(r'[가-힣]', w)            # 숫자만 있는 어절(7, 20)은 뒤 경계도 본다
            pat = r'(?<![가-힣])' + r'\s*'.join(map(re.escape, sp.replace(' ', ''))) + (r'(?![가-힣])' if bare else '')
            t, k = re.subn(pat, w, t)
            if k:
                log['숫자'][(sp, w)] += k
        # 원어 낱말: 책 조각에 원어로 있고 대본에는 한글로 적힌 것
        have = set(x.lower() for x in re.findall(LAT, t + ' ' + ' '.join(es)))
        lost = [w for w in dict.fromkeys(re.findall(LAT, book)) if w.lower() not in have]
        short = []
        for w in sorted(lost, key=len, reverse=True):
            if w.lower() in KEEP:
                continue
            nw = norm_j(w)
            done = False
            for r in sorted(dict.fromkeys(re.findall(r'[가-힣]+', t)), key=lambda x: x[-1] in '은는이가을를의에와과도로만'):   # 조사로 끝나는 어절은 뒤로(에스타시오는≠estación)
                for L in range(len(r), 0, -1):
                    head, tail = r[:L], r[L:]
                    if not re.fullmatch(JOSA, tail) or head in bookwords:
                        continue
                    if w.lower() in LETTER:
                        ok = head == LETTER[w.lower()]
                    else:
                        ok = len(nw) >= 1 and rom(head) == nw      # 소리가 정확히 같을 때만
                    if ok and len(head) == 1 and w.lower() not in LETTER:
                        short.append((head, w)); done = True; break   # 한 글자는 옆이 원어일 때만(아래)
                    if ok:
                        t = re.sub(r'(?<![가-힣])' + re.escape(head) + '(' + JOSA + r')(?![가-힣])', lambda m: w + (m.group(1) or ''), t)   # 같은 낱말은 조사가 달라도 모두
                        log['낱말'][(head + tail, w + tail)] += 1
                        done = True
                        break
                if done:
                    break
            if not done and len(w) > 1:
                log['그대로'][w] += 1
        for _ in range(2):
            for head, w in short:
                A_ = r"[A-Za-zÁÉÍÓÚÑÜáéíóúñüàèòçï·']"
                t, k = re.subn(rf'(?<={A_} ){head}(?= )|(?<![가-힣]){head}(?= {A_})', w, t)
                if k:
                    log['낱말'][(head, w)] += k
        # 책에 원어로 이어 적힌 두 낱말(me llamo) 중 하나만 원어로 돌아왔으면 옆의 한글 낱말도 원어로
        for _ in range(3):
            for w1, w2 in re.findall(rf"({LAT}) (?=({LAT}))", book):
                for m in list(re.finditer(r'(?<![가-힣])([가-힣]{1,6}) ' + re.escape(w2) + r'(?![A-Za-z])', t)):
                    if rom(m.group(1)) == norm_j(w1):
                        t = t[:m.start(1)] + w1 + t[m.end(1):]; log['낱말'][(m.group(1) + ' ' + w2, w1 + ' ' + w2)] += 1; break
                for m in list(re.finditer(r'(?<![A-Za-z])' + re.escape(w1) + r' ([가-힣]+)', t)):
                    r = m.group(1)
                    for L in range(len(r), 0, -1):
                        if re.fullmatch(JOSA, r[L:]) and rom(r[:L]) == norm_j(w2):
                            t = t[:m.start(1)] + w2 + r[L:] + t[m.end(1):]; log['낱말'][(w1 + ' ' + r, w1 + ' ' + w2 + r[L:])] += 1; break
                    else:
                        continue
                    break
        for a_, b_ in OVERRIDE.get((ch, n), []):
            t = t.replace(a_, b_)
        t = re.sub(r'\x01(\d+)\x02', lambda m: es[int(m.group(1))], t)
        out[n] = re.sub(r'\s+', ' ', t).strip()
    d = AB / 'video' / 'sub_script'
    d.mkdir(exist_ok=True)
    (d / f'ch{ch:02d}.tsv').write_text(''.join(f'{n}\t{t}\n' for n, t in sorted(out.items())))
    return out


if __name__ == '__main__':
    chs = [int(x) for x in sys.argv[1:]] or range(1, 31)
    log = collections.defaultdict(collections.Counter)
    with contextlib.redirect_stdout(io.StringIO()):
        res = {c: build(c, log) for c in chs}
    print('장', len(res), '조각', sum(len(v) for v in res.values()))
    for k in ('읽기표', '숫자', '낱말', '그대로'):
        print(f'== {k}: {len(log[k])}종 {sum(log[k].values())}건')
        print('  ' + ' | '.join(f'{a}→{b} {n}' if isinstance(ab, tuple) else f'{ab} {n}' for ab, n in log[k].most_common() for a, b in [ab if isinstance(ab, tuple) else (ab, '')]))
