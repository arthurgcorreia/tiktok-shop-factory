#!/bin/bash
# extratora-wap-3d-v1: compose -> motion-scan -> SFX v3 (sfx-place) -> mux -> audio-qa -> web/cover/compare
set -e
V=/workspace/tiktok-shop-videos/extratora-wap-3d-v1; PY=/workspace/tiktok-shop-pipeline/pyenv/bin/python; P=/workspace/tiktok-shop-pipeline; APY=$P/audio-venv/bin/python
cd $V/scripts
[ "$1" = "skipvideo" ] || $PY compose.py video
$PY make_sfx_timeline.py
cd $P
$APY tools/motion-scan.py $V/build-tmp/video_noaudio.mp4 --out $V/audio/motion-events.json 2>&1 | grep -v -i warn | tail -3
$APY tools/sfx-place.py $V/audio/sfx_timeline.json --out $V/audio/out --motion-events $V/audio/motion-events.json --video $V/build-tmp/video_noaudio.mp4 2>&1 | grep -v -i warn | tail -4 | cut -c1-900 || true
ffmpeg -loglevel error -y -i $V/build-tmp/video_noaudio.mp4 -i $V/audio/out/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart $V/video.mp4
($APY tools/audio-qa.py critique $V/video.mp4 --plan $V/audio/out/plan.json --deliverable $V/deliverable.json --voice $V/audio/vo_offset.wav --video $V/build-tmp/video_noaudio.mp4 --fps 30 --out $V/qa/audio 2>&1 | grep -v -i warn | tail -25 | cut -c1-300) || true
ffmpeg -loglevel error -y -i $V/video.mp4 -c:v libx264 -preset slow -crf 24 -maxrate 950k -bufsize 1900k -profile:v high -pix_fmt yuv420p -c:a aac -b:a 112k -movflags +faststart $V/video-web.mp4
cd $V/scripts; $PY compose.py cover 24.6
mkdir -p $V/qa/frames && rm -f $V/qa/frames/*.png
ffmpeg -loglevel error -y -i $V/video.mp4 -vf "fps=1/2,scale=180:-1,tile=6x5" $V/qa/our_sheet.png
args=""; i=0
for pct in 2 12 22 33 45 55 65 76 88 97; do
  rt=$(awk "BEGIN{print 60*$pct/100}"); ot=$(awk "BEGIN{print 59.1*$pct/100}")
  ffmpeg -loglevel error -y -ss $rt -i /workspace/ref-3d/ref.mp4 -frames:v 1 -vf scale=216:384 $V/qa/cmp_r$i.png
  ffmpeg -loglevel error -y -ss $ot -i $V/video.mp4 -frames:v 1 -vf scale=216:384 $V/qa/cmp_o$i.png
  i=$((i+1))
done
ffmpeg -loglevel error -y $(for j in 0 1 2 3 4 5 6 7 8 9; do echo -n "-i $V/qa/cmp_r$j.png "; done) $(for j in 0 1 2 3 4 5 6 7 8 9; do echo -n "-i $V/qa/cmp_o$j.png "; done) -filter_complex "[0][1][2][3][4][5][6][7][8][9]hstack=10[a];[10][11][12][13][14][15][16][17][18][19]hstack=10[b];[a][b]vstack" $V/qa/compare.png
rm -f $V/qa/cmp_*.png
mkdir -p $V/qa/best && for t in 1.0 6.8 13.8 20.5 24.6 27.0 31.0 37.6 44.0 46.5 56.5; do ffmpeg -loglevel error -y -ss $t -i $V/video.mp4 -frames:v 1 -q:v 3 $V/qa/best/t$t.jpg; done
ls -la $V/video.mp4 $V/video-web.mp4 $V/cover.jpg $V/qa/compare.png
