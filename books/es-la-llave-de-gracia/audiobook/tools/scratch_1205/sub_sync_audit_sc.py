"""12-06 대본판(_sc1)용 사본: video/out/vb_sc, out/vb_final_sc, 출력 video/out/sync_audit_sc. --fixed로 돌린다."""
"""최종 영상(video/out/vb/chNN.mp4)의 자막 쪽이 실제 말소리와 맞는지 장 전체를 점검한다. 읽기만 한다(11-23 Mike "1-5장 전수조사").
1) 영상에서 소리를 뽑아 받아쓰기(낱말 시각) — 영상에 실제로 들어간 소리 기준
2) render.py와 같은 방법으로 자막 쪽(page) 시간표를 다시 만든다 — 영상에 실제로 그려진 자막 기준
3) 자막 글자 전체와 받아쓰기 글자 전체를 줄 세워 맞추고(difflib), 쪽마다 '그 쪽 첫 글자가 실제로 들리는 시각'을 찾는다.
   차이 = 들리는 시각 - 자막이 뜨는 시각. 쪽 끝도 같은 식으로(마지막 글자가 들리는 시각 vs 자막이 내려가는 시각).
  /opt/homebrew/bin/python3.14 tools/sub_sync_audit.py 1 2 3 4 5   → video/out/sync_audit/chNN.tsv + 요약
"""
import difflib, json, os, re, subprocess, sys, tempfile
from pathlib import Path
AB = Path(__file__).resolve().parent.parent.parent
V = AB / 'video'
sys.path.insert(0, str(V)); sys.path.insert(0, str(AB))
import render as R
OUT = V / 'out' / 'sync_audit_sc'; OUT.mkdir(parents=True, exist_ok=True)
NORM = re.compile(r'[^0-9A-Za-z가-힣áéíóúñüàèòç]')


def norm(s):
    return NORM.sub('', s.lower())


def mp4_words(ch):
    mp4 = V / 'out' / 'vb_sc' / f'ch{ch:02d}.mp4'
    cache = OUT / f'ch{ch:02d}.words.json'
    key = f'{mp4.stat().st_size}:{int(mp4.stat().st_mtime)}'
    if cache.exists():
        d = json.loads(cache.read_text())
        if d['key'] == key:
            return d['words']
    wav = Path(tempfile.mkdtemp()) / 'a.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(mp4), '-vn', '-ac', '1', '-ar', '16000', str(wav)], check=True)
    import warnings; warnings.filterwarnings('ignore')
    import voicebox_book as VB
    r = VB.whisper_model().transcribe(str(wav), language='ko', fp16=False, word_timestamps=True, condition_on_previous_text=False)
    words = [dict(w=x['word'], s=round(x['start'], 2), e=round(x['end'], 2)) for g in r['segments'] for x in g.get('words', [])]
    cache.write_text(json.dumps(dict(key=key, words=words), ensure_ascii=False))
    return words


def old_split(t0, t1, chunks, words, text=''):
    """11-18~11-23 영상을 만들 때 쓴 쪽 나누기(글자 수 비율만, 구멍 검사 없음) 그대로."""
    ws = [w for w in words if t0 - 0.1 <= w['s'] < t1]
    if len(ws) < 2 * len(chunks):
        return None
    lens = [max(1, len(re.sub(r'\W', '', w['w']))) for w in ws]
    tot, cum, acc = sum(lens), [], 0
    for x in lens:
        acc += x; cum.append(acc / tot)
    total = sum(R.weight(c) for c in chunks)
    bounds, f, j = [t0], 0.0, 0
    for c in chunks[:-1]:
        f += R.weight(c) / total
        while j < len(ws) - 1 and cum[j] < f - 1e-6:
            j += 1
        nxt = ws[min(j + 1, len(ws) - 1)]['s']
        bounds.append(max(bounds[-1] + 0.3, min(nxt, t1 - 0.3)))
    bounds.append(t1)
    return bounds


def audit(ch, mode='now'):
    """mode='now': 지금 영상에 그려진 자막(옛 쪽 나누기). mode='fixed': 고친 render.py로 다시 그리면 나올 자막."""
    R.set_src(str(AB / 'out' / 'vb_final_sc'))
    if mode == 'now':
        R.split_by_speech = old_split
        if ch == 1 or ch >= 6:   # 1장(11-14)·6–30장(11-15~17) 영상은 받아쓰기 맞춤(11-18) 전, 글자 수 비율로 나눴다
            os.environ['SUB_SYNC'] = '0'
    c = R.Chapter(ch)
    os.environ.pop('SUB_SYNC', None)
    starts = {round(it['start'], 2) for it in c.items}
    pages = [p for p in c.pages]
    words = mp4_words(ch)
    # 받아쓰기 글자열과 글자별 시각(낱말 안에서는 고르게 나눈다)
    hc, ht = [], []
    for w in words:
        s = norm(w['w'])
        for i, ch_ in enumerate(s):
            hc.append(ch_); ht.append(w['s'] + (w['e'] - w['s']) * i / max(1, len(s)))
    # 자막 글자열과 쪽 번호
    pc, pi = [], []
    for k, p in enumerate(pages):
        for ch_ in norm(' '.join(p.lines)):
            pc.append(ch_); pi.append(k)
    sm = difflib.SequenceMatcher(None, pc, hc, autojunk=False)
    m = {}
    for a, b, n in sm.get_matching_blocks():
        for j in range(n):
            m[a + j] = ht[b + j]
    rows, bad = [], []
    for k, p in enumerate(pages):
        idx = [i for i, x in enumerate(pi) if x == k]
        hit = [m[i] for i in idx if i in m]
        cover = len(hit) / max(1, len(idx))
        first = min(hit) if hit else None
        last = max(hit) if hit else None
        d0 = None if first is None else first - p.start
        d1 = None if last is None else last - p.show
        txt = ' / '.join(p.lines)
        flag = ''
        cont = round(p.start, 2) not in starts          # 조각의 둘째 쪽부터(받아쓰기로 넘김 시각을 정한 쪽)
        rows.append([k, p.start, p.show, d0, d1, cover, p.kind, flag, txt, cont])
    import statistics as st
    firsts = [r[3] for r in rows if not r[9] and r[5] >= 0.5 and r[3] is not None]
    bias = st.median(firsts) if firsts else 0.0      # 받아쓰기 시각 치우침(조각 첫 쪽은 소리 시작과 맞음 — sync_check로 확인)
    for r in rows:
        if r[9] and r[5] >= 0.4 and r[3] is not None:
            adj = r[3] - bias
            if adj < -1.0:
                r[7] = f'자막이 {-adj:.1f}초 늦게 넘어감'
            elif adj > 1.0:
                r[7] = f'자막이 {adj:.1f}초 일찍 넘어감'
    # 11-23: 장 전체 받아쓰기가 수십 초를 빠뜨리면 멀쩡한 쪽도 걸린다 → 걸린 쪽만 앞뒤를 잘라 다시 받아써서 확인
    R.SLICE_AUDIO = V / 'out' / 'vb_sc' / f'ch{ch:02d}.mp4'
    for r in rows:
        if not r[7]:
            continue
        p = pages[r[0]]
        a, b = max(0.0, p.start - 8), p.show + 2
        sw = R.slice_words(a, b)
        sc, stt = [], []
        for w in sw:
            s = norm(w['w'])
            for i, ch_ in enumerate(s):
                sc.append(ch_); stt.append(w['s'] + (w['e'] - w['s']) * i / max(1, len(s)))
        pt = norm(' '.join(p.lines))
        sm2 = difflib.SequenceMatcher(None, pt, ''.join(sc), autojunk=False)
        hits = [(aa, stt[bb] - aa * 0.12) for aa, bb, nn in sm2.get_matching_blocks() if nn >= 2 and aa < 12]
        if hits:
            adj = min(hits)[1] - p.start - bias   # 쪽 첫머리에 가장 가까운 맞춘 글자(앞 글자 수 × 0.12초만큼 당겨 잡음)
            if abs(adj) <= 1.0:
                r[7] = ''
            else:
                r[7] = f'자막이 {-adj:.1f}초 늦게 넘어감(재확인)' if adj < 0 else f'자막이 {adj:.1f}초 일찍 넘어감(재확인)'
    bad = [r for r in rows if r[7]]
    f = OUT / f'ch{ch:02d}_{mode}.tsv'
    f.write_text('쪽\t뜸\t내려감\t말시작-뜸\t말끝-내려감\t맞춘비율\t종류\t문제\t자막\n' + '\n'.join(
        f'{k}\t{R.fmt(s)}\t{R.fmt(e)}\t{"" if d0 is None else f"{d0:+.2f}"}\t{"" if d1 is None else f"{d1:+.2f}"}\t{cv:.0%}\t{kd}\t{fl}\t{t}'
        for k, s, e, d0, d1, cv, kd, fl, t, _ in rows))
    nc = sum(1 for r in rows if r[9])
    print(f'{ch}장 [{mode}]: 쪽 {len(pages)}개(이어지는 쪽 {nc}개), 받아쓰기 치우침 {bias:+.2f}초, 어긋난 쪽 {len(bad)}개')
    for k, s, e, d0, d1, cv, kd, fl, t, _ in bad:
        print(f'   {R.fmt(s)}  {fl:24} {kd:5} {t[:40]}')
    return len(bad)


if __name__ == '__main__':
    mode = 'fixed' if '--fixed' in sys.argv else 'now'
    for a in sys.argv[1:]:
        if a.isdigit():
            audit(int(a), mode)
