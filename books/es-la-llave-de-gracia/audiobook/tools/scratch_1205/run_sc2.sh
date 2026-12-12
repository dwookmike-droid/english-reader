#!/bin/zsh
# 12-05 Mike 승인: 1–10장 음성용 대본판(_sc1) 생성 → 믹스 → 영상. 이 세션과 따로 돈다(한도에 걸려도 계속).
# 장마다 점검/대본_1205/ok_chNN 표시가 생기면(대본 검토 끝) 그 장을 처리한다. 끝난 장은 점검/대본_1205/done_chNN.
# 최종본 폴더(out/vb_final, video/out/vb)는 건드리지 않는다: out/vb_final_sc, video/out/vb_sc.
cd /Users/dongwookkang/Developer/english-reader/.claude/worktrees/audiobook-0749d8/books/es-la-llave-de-gracia/audiobook
PY=/opt/homebrew/bin/python3.14
D=점검/대본_1205
TAG=${TAG:-_sc1}
log() { echo "$(date '+%m-%d %H:%M:%S') $*" >> $D/run.log }
while pgrep -f "scratch_1205/run_sc.sh" >/dev/null; do sleep 60; done
log "시작(11–30장) pid $$ tag $TAG"
while true; do
  left=0
  for ch in $(seq 11 30); do
    nn=$(printf %02d $ch)
    [[ -f $D/done_ch$nn ]] && continue
    left=1
    [[ -f $D/ok_ch$nn ]] || continue
    log "$ch장 생성"
    $PY voicebox_book.py $ch --pace --narr narr1 --engine-narr cosy --engine-dlg index --tag $TAG --script > out_vb/ch$nn$TAG.log 2>&1 || { log "$ch장 생성 실패"; touch $D/fail_ch$nn; continue }
    log "$ch장 믹스"
    $PY pilot_mix.py $ch --vb --tag $TAG --intro --out out/vb_final_sc >> $D/mix.log 2>&1 || { log "$ch장 믹스 실패"; touch $D/fail_ch$nn; continue }
    log "$ch장 영상"
    (cd video && $PY render.py $ch --src ../out/vb_final_sc --out out/vb_sc >> ../$D/render.log 2>&1) || { log "$ch장 영상 실패"; touch $D/fail_ch$nn; continue }
    touch $D/done_ch$nn
    log "$ch장 끝"
    break
  done
  [[ $left == 0 ]] && { log "전부 끝"; exit 0 }
  sleep 60
done
