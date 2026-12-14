#!/usr/bin/env sh
# Teste ponta a ponta do SFX v3: motion-scan -> sfx-place (visualEvents + auto-cues) -> mux -> audio-qa (cobertura no vídeo).
# Clip/voz de teste (trecho curto da referência @curiio.lab) só para validação local.
cd "$(dirname "$0")/../.."
if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY="$(command -v python3)"; fi
T=qa-tests/sfx-v3
$PY tools/motion-scan.py $T/clip.mp4 --out $T/motion-events.json 2>&1 | grep -v -i warn
$PY tools/sfx-place.py ${1:-$T/timeline.json} --out $T/out --motion-events $T/motion-events.json 2>&1 | grep -v -i warn | cut -c1-600
ffmpeg -nostdin -v error -y -i $T/clip.mp4 -i $T/out/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest $T/final.mp4
$PY tools/audio-qa.py critique $T/final.mp4 --plan $T/out/plan.json --video $T/clip.mp4 --voice $T/voice.wav --no-asr --out $T/qa 2>&1 | grep -v -i warn | cut -c1-300
