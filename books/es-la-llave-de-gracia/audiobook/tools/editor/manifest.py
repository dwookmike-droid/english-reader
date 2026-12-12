"""통합 편집기용 장별 manifest(11-20 Mike "통합 편집기").
최종본 timeline(조각 시각) + 그 판의 qa.tsv(토막: 글·목소리·시드·받아쓰기) + 캐시 wav 길이로 토막 시각을 계산한다.
  python3.14 tools/editor/manifest.py            # 1–30장 → tools/editor/data/chNN.json, book.json
  python3.14 tools/editor/manifest.py 4 --src ed  # 편집 미리보기 판(out/vb_ed, tag는 data/preview.json)
토막 시각: 조각 안에서 토막 길이(캐시 wav, 서술은 1.08배 빠르게)와 이음 쉼(문장 끝 0.4초, 가운데 0.1초)을 더해
조각 길이에 맞게 비례로 늘인다. 비율이 0.97–1.03을 벗어나면 sync_warn."""
import csv, json, re, sys, wave
from pathlib import Path
AB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(AB)); sys.path.insert(0, str(AB.parent))
import voicebox_book as V  # noqa: E402
import audiobook as A      # noqa: E402
ED = AB / 'tools' / 'editor'
DATA = ED / 'data'


def wav_len(p):
    try:
        with wave.open(str(p)) as w:
            return w.getnframes() / w.getframerate()
    except Exception:
        return None


def sub_rules():
    out = {}
    f = AB / 'video' / 'sub_text.tsv'
    for l in (f.read_text().splitlines() if f.exists() else []):
        if l.strip() and not l.startswith('#'):
            c, a, b = l.split('\t')[:3]
            out.setdefault(int(c), []).append((a, b))
    return out


def gloss_extra():
    out = {}
    f = AB / 'video' / 'gloss_extra.tsv'
    for l in (f.read_text().splitlines() if f.exists() else []):
        if l.strip() and not l.startswith('#'):
            c, a, b = l.split('\t')[:3]
            out[(int(c), a.strip())] = b
    return out


def notes_by_text(ch):
    """지금 원고 기준 조각 글 → 지시(note). 원고가 바뀐 조각은 없을 수 있다."""
    try:
        return {s['text']: s.get('note', '') for s in A.segments(ch)}
    except Exception:
        return {}


def src_lines(ch):
    p = AB.parent / 'src' / f'ch{ch:02d}.txt'
    return p.read_text().split('\n') if p.exists() else []


def find_line(lines, text):
    key = re.sub(r'\s+', ' ', text)[:24]
    for i, l in enumerate(lines, 1):
        if key and key in re.sub(r'\{([^|}]*)\|[^}]*\}', r'\1', l):
            return i
    return None


def build(ch, tag, offset, tl_final, qa_path, tl_tag):
    rows = list(csv.DictReader(open(qa_path), delimiter='\t'))
    by_seg = {}
    for r in rows:
        by_seg.setdefault(int(r['seg']), {}).setdefault(int(r['piece']), []).append(r)
    audit = {}
    ap = qa_path.with_name(qa_path.name.replace('.qa.tsv', '.audit.tsv'))
    if ap.exists():
        for r in csv.DictReader(open(ap), delimiter='\t'):
            audit.setdefault((int(r['seg']), int(r['piece'])), []).append(r['problem'])
    subs, gx, notes, lines = sub_rules().get(ch, []), gloss_extra(), notes_by_text(ch), src_lines(ch)
    segs, warns = [], []
    for i, (sf, st) in enumerate(zip(tl_final, tl_tag), 1):
        pieces = by_seg.get(i, {})
        lens, texts = [], []
        for j in sorted(pieces):
            L = 0.0
            for k, r in enumerate(pieces[j]):
                if r['voice'] == 'fixed':
                    w = V.LINE_FIXED.get((ch, r['text']))
                else:
                    w = V.CACHE / f"{r['key']}.wav"
                x = wav_len(w) if w else None
                if x is None:
                    x = float(r['sec'] or 0)
                if sf['who'] == 'narr':
                    x /= V.PACE_COSY['narr_speed']
                if (ch, r['text']) in V.LINE_TEMPO and sf['who'] != 'narr':
                    x /= V.LINE_TEMPO[(ch, r['text'])]
                L = max(L, x + k * 0.12)
            lens.append(L); texts.append(pieces[j][0]['text'])
        gaps = [0.0] + [V.PACE_COSY['join']['stop'] if re.search(r'[.?!…:]$', t) else V.PACE_COSY['join']['mid'] for t in texts[:-1]]
        raw = sum(lens) + sum(gaps)
        dur = sf['end'] - sf['start']
        scale = dur / raw if raw > 0 else 1.0
        if pieces and not 0.97 <= scale <= 1.03:
            warns.append(f'{i}번 조각 시각 비율 {scale:.3f}')
        t = sf['start']
        plist = []
        for j, (L, g) in enumerate(zip(lens, gaps)):
            t += g * scale
            rs = pieces[sorted(pieces)[j]]
            r0 = rs[0]
            note = notes.get(sf['text'], '')
            emo, alpha = (None, 0.0)
            if sf['who'] != 'narr' and r0['lang'] == 'es':
                emo, alpha = V.LINE_TONE.get((ch, r0['text']), V.emotion_of(note))
            plist.append(dict(
                n=sorted(pieces)[j], start=round(t, 2), end=round(t + L * scale, 2), lang=r0['lang'], text=r0['text'],
                voices=[r['voice'] for r in rs], engine=('녹음' if r0['voice'] == 'fixed' else
                                                       'CosyVoice' if (sf['who'] == 'narr' or r0['lang'] == 'ko') else 'IndexTTS'),
                emotion=emo, alpha=alpha, mode=r0['mode'], seed=r0['seed'], tries=r0.get('tries', ''),
                score=r0['score'], passed=r0['pass'] == 'True', heard=r0['heard'], key=r0.get('key', ''),
                audit=audit.get((i, sorted(pieces)[j]), []), fixed=r0['voice'] == 'fixed'))
            t += L * scale
        sub, gloss = sf['text'], sf.get('gloss') or gx.get((ch, sf['text'].strip()), '')
        for a, b in subs:
            sub = sub.replace(a, b); gloss = gloss.replace(a, b)
        ln = find_line(lines, sf['text'])
        segs.append(dict(i=i, start=sf['start'], end=sf['end'], scene=sf['scene'], kind=sf['kind'], who=sf['who'],
                         text=sf['text'], sub=sub, gloss=gloss, note=notes.get(sf['text'], ''),
                         src_line=ln, src_changed=ln is None and sf['kind'] != 'title', pieces=plist))
    return dict(ch=ch, tag=tag, offset=offset, segs=segs, warns=warns)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src = sys.argv[sys.argv.index('--src') + 1] if '--src' in sys.argv else 'final'
    if src in args:
        args.remove(src)
    DATA.mkdir(parents=True, exist_ok=True)
    tags = json.loads((ED / 'final_tags.json').read_text())
    prev = json.loads((DATA / 'preview.json').read_text()) if (DATA / 'preview.json').exists() else {}
    chs = [int(a) for a in args] or list(range(1, 31))
    for ch in chs:
        if src == 'ed':
            tag = prev[str(ch)]['tag']
            fin = AB / 'out' / 'vb_ed' / f'ch{ch:02d}.timeline.json'
            outp = DATA / f'ch{ch:02d}_ed.json'
        else:
            tag = tags[str(ch)]['tag']
            fin = AB / 'out' / 'vb_final' / f'ch{ch:02d}.timeline.json'
            outp = DATA / f'ch{ch:02d}.json'
        tl_final = json.loads(fin.read_text())
        tl_tag = json.loads((AB / 'out_vb' / f'ch{ch:02d}{tag}.timeline.json').read_text())
        offset = round(tl_final[0]['start'] - tl_tag[0]['start'], 3)
        m = build(ch, tag, offset, tl_final, AB / 'out_vb' / f'ch{ch:02d}{tag}.qa.tsv', tl_tag)
        outp.write_text(json.dumps(m, ensure_ascii=False))
        np_ = sum(len(s['pieces']) for s in m['segs'])
        print(f'{ch}장 {tag}: 조각 {len(m["segs"])}, 토막 {np_}, 경고 {len(m["warns"])} {m["warns"][:3]}', flush=True)
    if src == 'final':                       # 장 이어 보기용: 장마다 영상 길이
        import subprocess
        book = []
        for ch in range(1, 31):
            v = AB / 'video' / 'out' / 'vb' / f'ch{ch:02d}.mp4'
            d = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(v)],
                               capture_output=True, text=True).stdout.strip()
            title = json.loads((DATA / f'ch{ch:02d}.json').read_text())['segs'][0]['text']
            book.append(dict(ch=ch, dur=float(d or 0), title=title, tag=tags[str(ch)]['tag']))
        (DATA / 'book.json').write_text(json.dumps(book, ensure_ascii=False))


if __name__ == '__main__':
    main()
