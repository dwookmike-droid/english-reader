#!/bin/bash
# 11-18 Mike "이처럼 10장까지 수정해줘, 내가 듣고 각 장마다 업데이트": _v4 + --hangul(조사 붙은 낱말 한글) → 검수 → 믹스(out/vb_v6h).
# 최종본(out/vb_final)·영상·스포티파이·유튜브는 건드리지 않는다. 교체는 Mike가 장마다 듣고 정한다.
export PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH
cd "$(dirname "$0")/.."; P=/opt/homebrew/bin/python3.14
for c in $(seq ${1:-3} ${2:-10}); do
  echo "=== $c장 $(date '+%m-%d %H:%M')"
  $P voicebox_book.py $c --pace --narr narr1 --engine-narr cosy --engine-dlg index --hangul --tag _v6h | tail -1 || { echo "FAIL build $c"; continue; }
  $P voicebox_audit.py $c --tag=_v6h 2>&1 | grep -E "^[0-9]+장:|^   " || echo "FAIL audit $c"
  $P pilot_mix.py $c --vb --tag _v6h --out out/vb_v6h 2>&1 | tail -1 || echo "FAIL mix $c"
done
echo ALL_V6H_DONE
