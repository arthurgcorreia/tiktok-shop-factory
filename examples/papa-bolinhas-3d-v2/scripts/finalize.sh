#!/bin/bash
set -e
V=/workspace/tiktok-shop-videos/papa-bolinhas-3d-v2; PY=/workspace/tiktok-shop-pipeline/pyenv/bin/python
cd $V/scripts
$PY compose.py video
# mix v2: SFX encaixados por frame a partir da timeline + ducking (tools/sfx-place.py)
cd /workspace/tiktok-shop-pipeline && audio-venv/bin/python tools/sfx-place.py $V/audio/sfx_timeline.json --out $V/audio/mix --video $V/build-tmp/video_noaudio.mp4 | tail -2; cd $V/scripts
ffmpeg -loglevel error -y -i $V/build-tmp/video_noaudio.mp4 -i $V/audio/mix/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart $V/video.mp4
# QA de áudio (ouvido do pipeline)
cd /workspace/tiktok-shop-pipeline && (audio-venv/bin/python tools/audio-qa.py critique $V/video.mp4 --plan $V/audio/mix/plan.json --deliverable $V/deliverable.json --voice $V/audio/vo_offset.wav --music $V/audio/music_loop.wav --video $V/video.mp4 --fps 30 --out $V/qa/audio | tail -5 || true); cd $V/scripts
ffmpeg -loglevel error -y -i $V/video.mp4 -c:v libx264 -preset slow -crf 22 -maxrate 1100k -bufsize 2200k -profile:v high -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart $V/video-web.mp4
$PY compose.py cover 19.5
# QA: frames a cada 2 s + comparação com a referência
mkdir -p $V/qa/frames && rm -f $V/qa/frames/*.png
ffmpeg -loglevel error -y -i $V/video.mp4 -vf "fps=1/2,scale=270:-1" $V/qa/frames/o_%02d.png
ffmpeg -loglevel error -y -i $V/video.mp4 -vf "fps=1/2,scale=180:-1,tile=7x4" $V/qa/our_sheet.png
# compare: linha de cima = referência, linha de baixo = nosso, nos mesmos beats (% do vídeo)
args=""; i=0
for pct in 2 12 22 33 45 55 65 76 88 97; do
  rt=$(awk "BEGIN{print 60*$pct/100}"); ot=$(awk "BEGIN{print 54.7*$pct/100}")
  ffmpeg -loglevel error -y -ss $rt -i /workspace/ref-3d/ref.mp4 -frames:v 1 -vf scale=216:384 $V/qa/cmp_r$i.png
  ffmpeg -loglevel error -y -ss $ot -i $V/video.mp4 -frames:v 1 -vf scale=216:384 $V/qa/cmp_o$i.png
  i=$((i+1))
done
ffmpeg -loglevel error -y $(for j in 0 1 2 3 4 5 6 7 8 9; do echo -n "-i $V/qa/cmp_r$j.png "; done) $(for j in 0 1 2 3 4 5 6 7 8 9; do echo -n "-i $V/qa/cmp_o$j.png "; done) -filter_complex "[0][1][2][3][4][5][6][7][8][9]hstack=10[a];[10][11][12][13][14][15][16][17][18][19]hstack=10[b];[a][b]vstack" $V/qa/compare.png
rm -f $V/qa/cmp_*.png
ls -la $V/video.mp4 $V/video-web.mp4 $V/cover.jpg $V/qa/compare.png
