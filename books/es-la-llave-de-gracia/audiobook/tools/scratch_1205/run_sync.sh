#!/bin/zsh
# 12-06 Mike "싱크 고쳐": 끝난 장의 시간표에 토막 시각(parts)을 넣고(캐시로 다시 조립), 믹스, 싱크 점검(--fixed), 영상 다시 그리기.
# 쓰는 법: run_sync.sh 23 [24 ...]   (RENDER=0이면 영상은 다시 그리지 않음)
cd /Users/dongwookkang/Developer/english-reader/.claude/worktrees/audiobook-0749d8/books/es-la-llave-de-gracia/audiobook
PY=/opt/homebrew/bin/python3.14
D=점검/대본_1205
log() { echo "$(date '+%m-%d %H:%M:%S') [sync] $*" >> $D/run.log }
for ch in "$@"; do
  nn=$(printf %02d $ch)
  [[ -f $D/done_ch$nn ]] || { log "$ch장 done 아님, 건너뜀"; continue }
  log "$ch장 시간표 다시 조립"
  $PY voicebox_book.py $ch --pace --narr narr1 --engine-narr cosy --engine-dlg index --tag _sc1 --script > out_vb/ch${nn}_sc1.sync.log 2>&1 || { log "$ch장 조립 실패"; continue }
  $PY pilot_mix.py $ch --vb --tag _sc1 --intro --out out/vb_final_sc >> $D/mix.log 2>&1 || { log "$ch장 믹스 실패"; continue }
  $PY tools/scratch_1205/sub_sync_audit_sc.py $ch --fixed >> video/out/sync_audit_sc_parts.log 2>&1
  if [[ ${RENDER:-1} == 1 ]]; then
    (cd video && $PY render.py $ch --src ../out/vb_final_sc --out out/vb_sc >> ../$D/render.log 2>&1) || { log "$ch장 영상 실패"; continue }
  fi
  log "$ch장 싱크 끝"
done
