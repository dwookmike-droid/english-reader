#!/usr/bin/env python3
"""원고 기계 점검: python3 tools/check.py src/ch04.txt [src/ch05.txt ...]
- 서술 속 영어 비율(대사·블록·제목·장면 구분 빼고, 공백 단위 낱말 중 라틴 문자가 든 것의 비율)
- 말줄임표 수, {들리는|원래} 수
- 대사 줄 형식(@화자 —대사 :: 뜻), 블록 짝(@letter/@address/@note ... @end)
- 대사 속 아라비아 숫자(소리 규칙 1: 대사 숫자는 글로)
"""
import re, sys

BLOCKS = ("@letter", "@address", "@note")

def check(path):
    lines = open(path, encoding="utf-8").read().splitlines()
    tok_all = tok_en = 0
    ell = 0; braces = 0
    problems = []
    in_block = None
    n_dialog = n_gloss = 0
    for i, ln in enumerate(lines, 1):
        s = ln.strip()
        ell += s.count("…") + s.count("...")
        braces += len(re.findall(r"\{[^{}|]+\|[^{}]+\}", s))
        if in_block:
            if s == "@end":
                in_block = None
            continue
        if s in BLOCKS:
            in_block = s; continue
        if s == "@end":
            problems.append(f"{i}: 짝 없는 @end"); continue
        if not s or s.startswith("#"):
            continue
        if s.startswith("@"):
            n_dialog += 1
            m = re.match(r"^@([a-z_0-9]+) —(.+)$", s)
            if not m:
                problems.append(f"{i}: 대사 형식 이상: {s[:60]}"); continue
            body = m.group(2)
            eng = body.split(" :: ")[0]
            if " :: " in body: n_gloss += 1
            if re.search(r"\d", re.sub(r"\{[^}]*\}", "", eng)):
                problems.append(f"{i}: 대사 속 숫자: {eng[:60]}")
            continue
        toks = s.split()
        tok_all += len(toks)
        tok_en += sum(1 for t in toks if re.search(r"[A-Za-z]", t))
    if in_block:
        problems.append(f"블록 {in_block}가 @end 없이 끝남")
    ratio = 100 * tok_en / tok_all if tok_all else 0
    print(f"{path}: {len(lines)}줄, 서술 영어 {ratio:.1f}% ({tok_en}/{tok_all}), "
          f"대사 {n_dialog}(뜻 {n_gloss}), 말줄임 {ell}, 들리는말 {braces}")
    for p in problems:
        print("  -", p)
    return not problems

if __name__ == "__main__":
    ok = all([check(p) for p in sys.argv[1:]])
    sys.exit(0 if ok else 1)
