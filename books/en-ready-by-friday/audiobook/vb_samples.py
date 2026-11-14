# 그라시아 audiobook/voicebox_gen.py + voicebox_align.py에서 복사해 영어책용으로 고침(11-14), _kit 분리 때 합칠 것
"""배역별 Gemini 긴 샘플 → 받아쓰기 검사 → 30초 이하 조각 + 10초 기준 녹음(11-14 Mike: "등장인물들 목소리 샘플전부 받아서").

  python3 audiobook/vb_samples.py --plan            # 요청 없이 배역·글자 수·예상 비용
  python3 audiobook/vb_samples.py                   # 아직 없는 배역 전부(한 배역 = 요청 1회, 미달이면 1회 다시)
  python3 audiobook/vb_samples.py narr jisu         # 그 배역만
  python3 audiobook/vb_samples.py --cut-only        # 요청 없이 이미 받은 원본을 다시 나눈다

- 대본·인물 설명: voicebox/scripts.txt. 목소리: cast.tsv(Gemini 기본 목소리).
- 원본: voicebox/ref_gemini/<배역>_full.wav(+ _full.json 검사 결과). 조각: voicebox/ref/<배역>_NN.wav/.txt,
  기준 녹음: voicebox/ref/short/<배역>_01.wav/.txt. 모두 커밋하지 않는다.
- 비용 상한 BUDGET(누적, cache/ledger.tsv 기준). 넘을 것 같으면 요청 전에 멈춘다.
"""
import argparse, difflib, json, re, sys, time, unicodedata, wave
from array import array
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ab as A  # noqa: E402

VB = A.CONF / 'voicebox'
GEN = VB / 'ref_gemini'
REF = VB / 'ref'
SHORT = REF / 'short'
BUDGET = 3.0
PART = 29.5           # Voicebox 샘플 하나 상한(30초)
MAX_PARTS = 5         # 프로필 하나에 넣는 조각 수(약 150초, 그라시아 합계 상한 165초 안)
PASS = 0.85
MAX_RETRIES = 13      # 다시 만들기 상한(11-14 지시)
RETRIES = [0]
LAST = [0.0]


def scripts():
    d, cur = {}, None
    for l in (VB / 'scripts.txt').read_text().split('\n'):
        l = l.strip()
        if l.startswith('=== '):
            cur = l[4:].strip(); d[cur] = dict(prompt='', scene='', lines=[]); continue
        if not cur or not l or l.startswith('#'):
            continue
        for k in ('prompt', 'scene'):
            if l.startswith(k + ':'):
                d[cur][k] = l[len(k) + 1:].strip(); break
        else:
            d[cur]['lines'].append(l)
    return d


def prompt_of(sc):
    return ('Voice sample recording for an audiobook cast. Read the transcript below aloud as one continuous recording.\n'
            f'Speaker: {sc["prompt"]}.\n'
            f'Situation (not to be read aloud): {sc["scene"]}\n'
            'Natural, understated delivery. Leave a short natural pause between lines. '
            'Read every line exactly as written, in order; do not add, skip or repeat words. Do not read these instructions.\n\n'
            'Transcript:\n' + '\n'.join(sc['lines']))


def est_usd(sc, lang):
    text = ' '.join(sc['lines'])
    sec = len(text) / A.CHARS_PER_SEC[lang] + 0.5 * len(sc['lines'])
    return sec * 25 / 1e6 * A.USD_PER_M[A.SAMPLE_MODEL]['out'] + len(prompt_of(sc)) / 3 / 1e6


# ── 받아쓰기·비교 ─────────────────────────────────────
_W = None


def hear(pcm, lang, words=False):
    global _W
    import tempfile, warnings
    if _W is None:
        warnings.filterwarnings('ignore')
        import whisper
        _W = whisper.load_model('turbo')
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'h.wav'
        save(p, pcm)
        r = _W.transcribe(str(p), language=lang, fp16=False, word_timestamps=words, condition_on_previous_text=False)
    if words:
        return [w for s in r['segments'] for w in s.get('words', [])]
    return r['text'].strip()


EN1 = ('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen '
       'seventeen eighteen nineteen').split()
EN10 = {2: 'twenty', 3: 'thirty', 4: 'forty', 5: 'fifty', 6: 'sixty', 7: 'seventy', 8: 'eighty', 9: 'ninety'}


def en_num(n):
    if n < 20:
        return EN1[n]
    if n < 100:
        t, u = divmod(n, 10)
        return EN10[t] + (EN1[u] if u else '')
    if n < 1000:
        h, r = divmod(n, 100)
        return EN1[h] + 'hundred' + (en_num(r) if r else '')
    if 1100 <= n < 2100 and n % 100:          # 연도식(1987 → nineteen eighty-seven)
        return en_num(n // 100) + (('oh' + EN1[n % 100]) if n % 100 < 10 else en_num(n % 100))
    if n < 10000:
        k, r = divmod(n, 1000)
        return EN1[k] + 'thousand' + (en_num(r) if r else '')
    return str(n)


def en_words(s):
    s = re.sub(r'\$(\d+)\.(\d\d)', lambda m: en_num(int(m.group(1))) + ' ' + en_num(int(m.group(2))), s)
    s = re.sub(r'(\d+)(st|nd|rd|th)\b', r'\1', s)
    s = re.sub(r'(\d+)%', r'\1 percent', s)
    return re.sub(r'\d+', lambda m: en_num(int(m.group(0))), s)


def jamo(s):
    V = 'ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ'
    same = {'ㅐ': 'ㅔ', 'ㅒ': 'ㅖ', 'ㅙ': 'ㅞ', 'ㅚ': 'ㅞ'}
    out = []
    for c in s:
        k = ord(c) - 0xAC00
        if 0 <= k < 11172:
            v = V[k % 588 // 28]
            out += [chr(0x1100 + k // 588), same.get(v, v)] + ([chr(0x11A7 + k % 28)] if k % 28 else [])
        else:
            out.append(c)
    return ''.join(out)


def norm(s, lang):
    if lang == 'ko':
        s = jamo(re.sub(r'[A-Za-z0-9]', '', s))      # 서술 속 영어 낱말은 받아쓰기가 한글로 적으므로 뺀다
    else:
        s = en_words(s)
    s = unicodedata.normalize('NFKD', s.lower())
    return ''.join(c for c in s if c.isalnum() and not unicodedata.combining(c))


def score(text, heard, lang):
    a, b = norm(text, lang), norm(heard, lang)
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() if a and b else 0.0


# ── 자르기 ──────────────────────────────────────────
def pauses(pcm, quiet=300, least=0.25, win=0.05):
    a = array('h', pcm)
    n = int(A.RATE * win)
    rms = [(sum(x * x for x in a[i:i + n]) / max(1, len(a[i:i + n]))) ** 0.5 for i in range(0, len(a), n)]
    out, start = [], None
    for i, r in enumerate(rms + [quiet + 1]):
        if r < quiet:
            start = i if start is None else start
        else:
            if start is not None and (i - start) * win >= least:
                out.append((start + i) / 2 * win)
            start = None
    return out


def cut(pcm, part=PART, least=3):
    total = len(pcm) / 2 / A.RATE
    ps = pauses(pcm)
    bounds, last = [], 0.0
    while total - last > part:
        c = max([p for p in ps if last + least < p <= last + part] or [last + part])
        bounds.append((last, c)); last = c
    bounds.append((last, total))
    b = lambda s: int(s * A.RATE) * 2
    return [A.trim(pcm[b(s):b(e)], head=0.1, tail=0.3) for s, e in bounds]


def short_of(pcm, lo=7.0, hi=12.0):
    """앞에서 10초 안팎(쉼에서)."""
    ps = [p for p in pauses(pcm) if lo <= p <= hi]
    at = min(ps, key=lambda p: abs(p - 10)) if ps else min(hi, len(pcm) / 2 / A.RATE)
    return A.trim(pcm[:int(at * A.RATE) * 2], head=0.1, tail=0.3)


def npos(s):
    out, pos = [], []
    for i, ch in enumerate(s):
        c = ''.join(x for x in unicodedata.normalize('NFKD', ch.lower()) if x.isalnum())
        for x in c:
            out.append(x); pos.append(i)
    return ''.join(out), pos


def align(heard, script):
    """조각별 받아쓰기 → 대본 위 경계로 옮긴 조각별 대본 글(받아쓰기 오자를 reference_text에서 없앤다)."""
    if len(heard) < 2:
        return [' '.join(script.split())]
    h, _ = npos(' '.join(heard))
    s, spos = npos(script)
    blocks = difflib.SequenceMatcher(None, h, s, autojunk=False).get_matching_blocks()

    def to_script(i):
        for a, b, n in blocks:
            if a <= i < a + n:
                return b + (i - a)
            if a > i:
                return b
        return len(s)
    cuts, acc = [], 0
    for t in heard[:-1]:
        acc += len(npos(t)[0])
        j = to_script(acc)
        k = spos[j] if j < len(spos) else len(script)
        while k > 0 and not script[k - 1].isspace():
            k -= 1
        cuts.append(k)
    bounds = [0] + cuts + [len(script)]
    return [' '.join(script[a:b].split()) for a, b in zip(bounds, bounds[1:])]


def save(path, pcm):
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(A.RATE); w.writeframes(pcm)


def load(path):
    with wave.open(str(path)) as w:
        return w.readframes(w.getnframes())


# ── 배역 하나 ────────────────────────────────────────
def check(name, sc, pcm, lang):
    text = ' '.join(sc['lines'])
    sec = len(pcm) / 2 / A.RATE
    expect = len(text) / A.CHARS_PER_SEC[lang] + 0.5 * len(sc['lines'])
    heard = hear(pcm, lang)
    sc_ = score(text, heard, lang)
    ok = sc_ >= PASS and 0.6 * expect <= sec <= 1.8 * expect
    return dict(name=name, sec=round(sec, 1), expect=round(expect, 1), score=round(sc_, 3), ok=ok, heard=heard)


def split(name, sc, pcm, lang):
    pcm = A.level(A.trim(pcm))
    parts = cut(pcm)
    heard = [hear(p, lang) for p in parts]
    texts = align(heard, ' '.join(sc['lines']))
    for f in list(REF.glob(f'{name}_[0-9][0-9].*')) + list(SHORT.glob(f'{name}_01.*')):
        f.unlink()
    keep = []
    for i, (p, t, h) in enumerate(zip(parts, texts, heard), 1):
        s = score(t, h, lang)
        sec = len(p) / 2 / A.RATE
        if s < 0.8 or sec < 4:                # 받아쓰기와 안 맞거나 너무 짧은 조각은 프로필에 넣지 않는다
            print(f'    {name}_{i:02d} 뺌(일치 {s:.2f}, {sec:.1f}초)')
            continue
        keep.append((p, t))
    keep = keep[:MAX_PARTS]
    for i, (p, t) in enumerate(keep, 1):
        save(REF / f'{name}_{i:02d}.wav', p)
        (REF / f'{name}_{i:02d}.txt').write_text(t + '\n')
    if keep:
        p0, t0 = keep[0]
        sp = short_of(p0)
        hs = hear(sp, lang)
        st = align([hs, hear(p0[len(sp):], lang) or '.'], t0)[0]
        save(SHORT / f'{name}_01.wav', sp)
        (SHORT / f'{name}_01.txt').write_text(st + '\n')
    secs = [len(p) / 2 / A.RATE for p, _ in keep]
    print(f'  {name:13s} 조각 {len(keep)}개 {sum(secs):5.1f}초 ({", ".join(f"{s:.1f}" for s in secs)})', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('names', nargs='*')
    ap.add_argument('--plan', action='store_true')
    ap.add_argument('--redo', action='store_true')
    ap.add_argument('--cut-only', action='store_true')
    ap.add_argument('--model', default=A.SAMPLE_MODEL)
    ap.add_argument('--gap', type=float, default=0, help='요청 사이 쉼(초, 분당 한도)')
    ap.add_argument('--tries', type=int, default=2, help='배역당 최대 요청 수(첫 요청 + 미달 시 다시)')
    a = ap.parse_args()
    sc = scripts()
    names = a.names or list(sc)
    for d in (GEN, REF, SHORT):
        d.mkdir(parents=True, exist_ok=True)
    if a.plan:
        tot = 0
        for n in names:
            lang = A.CAST[n]['lang']
            u = est_usd(sc[n], lang); tot += u
            print(f'{n:13s} {A.CAST[n]["voice"]:14s} {lang} 줄 {len(sc[n]["lines"]):3d} 글자 {len(" ".join(sc[n]["lines"])):5d} 약 ${u:.3f}')
        print(f'요청 {len(names)}회, 약 ${tot:.2f} (누적 사용 ${A.spent():.3f}, 상한 ${BUDGET})')
        return
    report = {}
    for n in names:
        lang, voice = A.CAST[n]['lang'], A.CAST[n]['voice']
        raw = GEN / f'{n}_full.wav'
        res = json.loads((GEN / f'{n}_full.json').read_text()) if (GEN / f'{n}_full.json').exists() else None
        if a.cut_only or (raw.exists() and not a.redo and res and res.get('ok')):
            if raw.exists():
                split(n, sc[n], load(raw), lang)
            continue
        best = None
        for k in range(a.tries):
            if k and RETRIES[0] >= MAX_RETRIES:
                print(f'  다시 만들기 {MAX_RETRIES}회를 다 써서 {n}은 첫 결과로 둔다'); break
            RETRIES[0] += 1 if k else 0
            if A.spent() + est_usd(sc[n], lang) * 1.3 > BUDGET and a.model == A.SAMPLE_MODEL:
                print(f'비용 상한 ${BUDGET}에 닿아 멈춤(누적 ${A.spent():.3f})'); return finish(report)
            try:
                if LAST[0]:
                    time.sleep(max(0, a.gap - (time.time() - LAST[0])))
                LAST[0] = time.time()
                pcm = A.gemini(prompt_of(sc[n]), voice, f'sample {n} try{k + 1}', model=a.model)
            except A.DailyLimit as e:
                print(f'{n}: {e} — 저장하고 멈춤'); return finish(report)
            except RuntimeError as e:
                print(f'  {n} 시도 {k + 1}: {e}'); continue
            save(GEN / f'{n}_try{k + 1}.wav', pcm)
            r = check(n, sc[n], pcm, lang)
            r['try'] = k + 1
            print(f'  {n} 시도 {k + 1}: {r["sec"]}초(예상 {r["expect"]}) 일치 {r["score"]} {"통과" if r["ok"] else "미달"}  누적 ${A.spent():.3f}', flush=True)
            if best is None or r['score'] > best[1]['score']:
                best = (pcm, r)
            if r['ok']:
                break
        if best:
            save(raw, best[0])
            (GEN / f'{n}_full.json').write_text(json.dumps(best[1], ensure_ascii=False, indent=1))
            report[n] = best[1]
            split(n, sc[n], best[0], lang)
    finish(report)


def finish(report):
    for n, r in report.items():
        print(f'{n:13s} {r["sec"]:6.1f}초 일치 {r["score"]:.3f} {"통과" if r["ok"] else "미달"} (시도 {r["try"]})')
    print(f'누적 Gemini 사용 ${A.spent():.3f}')


if __name__ == '__main__':
    main()
