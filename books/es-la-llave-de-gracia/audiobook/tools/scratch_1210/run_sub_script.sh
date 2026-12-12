#!/bin/zsh
# 12-10 Mike "대본 글로 바꿔": 장마다 새 자막(SUB_SCRIPT=1)으로 렌더 → 길이 대조 → 유튜브 교체(예약 그대로) → 썸네일. 실패한 장은 건너뛴다.
#   zsh tools/scratch_1210/run_sub_script.sh 10 11 ... > 점검/자막대본_1210/run.log
cd "$(dirname "$0")/../.."; AB=$PWD; L=$AB/점검/자막대본_1210; mkdir -p $L
PY=/opt/homebrew/bin/python3.14
for c in "$@"; do
  n=$(printf %02d $c)
  if [ ! -f $L/render_$n ]; then
    (cd video && SUB_SCRIPT=1 $PY render.py $c --src ../out/vb_final_sc --out out/vb_sc2 > $L/render_$n.log 2>&1) || { echo "$c장 렌더 실패"; continue; }
    touch $L/render_$n
  fi
  da=$(ffprobe -v error -show_entries format=duration -of csv=p=0 out/vb_final_sc/ch$n.m4a); dv=$(ffprobe -v error -show_entries format=duration -of csv=p=0 video/out/vb_sc2/ch$n.mp4)
  ok=$($PY -c "print(int(abs($da-$dv)<0.2))")
  [ "$ok" = 1 ] || { echo "$c장 길이 다름 음원 $da 영상 $dv"; continue; }
  if [ ! -f $L/yt_$n ]; then
    YT_VDIR=vb_sc2 YT_ADIR=vb_final_sc $PY tools/yt_swap.py $c > $L/yt_$n.log 2>&1 || { echo "$c장 유튜브 교체 실패: $(tail -2 $L/yt_$n.log | cut -c1-200)"; continue; }
    touch $L/yt_$n
  fi
  echo "$c장 OK 길이 $dv | $(grep '새 영상' $L/yt_$n.log | cut -c1-150)"
done
echo 끝
