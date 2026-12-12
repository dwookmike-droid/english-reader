"""12-05 음성용 대본 점검: 점검/대본_1205/chNN_ko.tsv (없으면 voicebox/script/chNN_ko.tsv)."""
import re, sys
from pathlib import Path
for ch in map(int, sys.argv[1:]):
    f = Path(f'점검/대본_1205/ch{ch:02d}_ko.tsv')
    if not f.exists():
        f = Path(f'voicebox/script/ch{ch:02d}_ko.tsv')
    segs = {int(l.split('\t')[0]): l.split('\t') for l in Path(f'점검/대본_1205/segs_ch{ch:02d}.tsv').read_text().splitlines()[1:]}
    bad = 0
    for l in f.read_text().splitlines():
        if not l.strip() or l.startswith('#'):
            continue
        n, t = l.split('\t', 1)
        n = int(n)
        def p(msg):
            global bad
            bad += 1
            print(f'{ch}장 {n}: {msg}')
        s = segs.get(n)
        if not s or s[2] != 'narr' or s[1] == 'title':
            p(f'대상이 아닌 조각 ({s[1:3] if s else "없음"})')
        outside = re.sub(r'⟦es:[^⟧]*⟧', ' ', t)
        if re.search(r'[A-Za-zÀ-ÿ]', outside):
            p('⟦es⟧ 밖에 라틴 글자: ' + ' '.join(re.findall(r'[A-Za-zÀ-ÿ]+', outside))[:60])
        if re.search(r'\d', outside):
            p('⟦es⟧ 밖에 숫자: ' + ' '.join(re.findall(r'\d+', outside)))
        if re.search(r'⟦(?!es:)', t) or t.count('⟦') != t.count('⟧'):
            p('표시 오류(⟦ko:… 또는 짝 안 맞음)')
        for m in re.finditer(r'⟧\s*([가-힣])', t):
            nxt = t[m.end(1) - 1:m.end(1) + 3]
            if re.match(r'(은|는|이|가|을|를|와|과|의|도|로|에|라|였|이었)(\s|[.,])', nxt + ' '):
                p('⟦es⟧ 바로 뒤 조사: ' + t[max(0, m.start() - 15):m.end() + 4])
        for m in re.finditer(r'⟦es:([^⟧]*)⟧', t):
            if re.search(r'\d', m.group(1)):
                p('⟦es⟧ 안에 숫자: ' + m.group(1))
        for part in re.split(r'⟦es:[^⟧]*⟧|‖', t):
            if 0 < len(re.sub(r'\W', '', part)) < 8:
                p('짧은 한국어 토막(8자 미만): ' + part.strip())
        for x in re.split(r'⟦es:[^⟧]*⟧|‖', t):
            if len(x) > 260:
                p(f'긴 한국어 토막 {len(x)}자')
        if re.search(r'(까|따|빠|싸|짜)[예베레]|께소|또마|뻬|떼\b', outside):
            p('된소리 스페인어 표기 의심')
    print(f'{ch}장: {f} 점검 {bad}건')
