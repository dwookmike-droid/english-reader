"""12-05 대본판 검수: out_vb/chNN_sc1.qa.tsv에서 대본으로 바뀐 서술 조각 중 의심 토막만."""
import csv, sys
sys.path.insert(0, '.')
import voicebox_book as V
for ch in map(int, sys.argv[1:]):
    scr = V.script_ko(ch)
    rows = list(csv.DictReader(open(f'out_vb/ch{ch:02d}_sc1.qa.tsv'), delimiter='\t'))
    for r in rows:
        if int(r['seg']) not in scr or r['who'] != 'narr':
            continue
        s = float(r['score'])
        if (r['lang'] == 'ko' and s < 0.975) or (r['lang'] == 'es' and s < 0.9) or r['pass'] != 'True':
            print(f"{ch}-{r['seg']}-{r['piece']} {r['lang']} {s} | {r['text'][:90]} | {r['heard'][:90]}")
