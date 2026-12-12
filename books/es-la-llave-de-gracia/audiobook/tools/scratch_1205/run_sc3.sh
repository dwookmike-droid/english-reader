#!/bin/zsh
# 12-06 Mike: S·M을 Em·es로. 이미 만든 5·9·10장을 다시 생성(바뀐 조각만 새로, 나머지는 캐시). gen.lock으로 run_sc2와 번갈아 돈다.
cd /Users/dongwookkang/Developer/english-reader/.claude/worktrees/audiobook-0749d8/books/es-la-llave-de-gracia/audiobook
PY=/opt/homebrew/bin/python3.14
D=점검/대본_1205
TAG=_sc1
log() { echo "$(date '+%m-%d %H:%M:%S') $*" >> $D/run.log }
for ch in 5 9 10; do
  nn=$(printf %02d $ch)
  log "$ch장 다시 생성(Em·es)"
  $PY voicebox_book.py $ch --pace --narr narr1 --engine-narr cosy --engine-dlg index --tag $TAG --script > out_vb/ch$nn$TAG.log 2>&1 || { log "$ch장 생성 실패"; touch $D/fail_ch$nn; continue }
  $PY pilot_mix.py $ch --vb --tag $TAG --intro --out out/vb_final_sc >> $D/mix.log 2>&1 || { log "$ch장 믹스 실패"; touch $D/fail_ch$nn; continue }
  (cd video && $PY render.py $ch --src ../out/vb_final_sc --out out/vb_sc >> ../$D/render.log 2>&1) || { log "$ch장 영상 실패"; touch $D/fail_ch$nn; continue }
  touch $D/done_ch$nn
  log "$ch장 끝(Em·es)"
done
