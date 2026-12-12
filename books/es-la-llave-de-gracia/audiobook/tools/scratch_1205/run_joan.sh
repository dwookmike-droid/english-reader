#!/bin/zsh
# 12-07 Mike: Joan "호안"(스페인어 기준). 서술 "조안" → 소리 "호안". 바뀐 토막만 새로 만들고 믹스·영상 다시.
cd /Users/dongwookkang/Developer/english-reader/.claude/worktrees/audiobook-0749d8/books/es-la-llave-de-gracia/audiobook
PY=/opt/homebrew/bin/python3.14
D=점검/대본_1205
log() { echo "$(date '+%m-%d %H:%M:%S') [joan] $*" >> $D/run.log }
for ch in 19 20 21 22 23 24 25 26 28 30; do
  nn=$(printf %02d $ch)
  log "$ch장 생성"
  $PY voicebox_book.py $ch --pace --narr narr1 --engine-narr cosy --engine-dlg index --tag _sc1 --script > out_vb/ch${nn}_sc1.log 2>&1 || { log "$ch장 생성 실패"; touch $D/fail_ch$nn; continue }
  $PY pilot_mix.py $ch --vb --tag _sc1 --intro --out out/vb_final_sc >> $D/mix.log 2>&1 || { log "$ch장 믹스 실패"; touch $D/fail_ch$nn; continue }
  (cd video && $PY render.py $ch --src ../out/vb_final_sc --out out/vb_sc >> ../$D/render.log 2>&1) || { log "$ch장 영상 실패"; touch $D/fail_ch$nn; continue }
  log "$ch장 끝"
done
log "전부 끝"
