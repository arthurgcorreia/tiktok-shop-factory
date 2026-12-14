#!/bin/bash
# v2: Cycles CPU 4 amostras + OIDN, 720x1280, 30 fps (passo 1). Retomável: frames prontos não são refeitos.
# 2 processos x 4 threads = 8 núcleos. Jobs de até 42 frames (jobs.txt).
cd /workspace/tiktok-shop-videos/papa-bolinhas-3d-v2/blender; B=/workspace/tools-blender/blender-4.5.17-linux-x64/blender; mkdir -p logs
one() { t0=$(date +%s); set -- $1; nice -n 5 $B -b -P papa_bolinhas_3d.py -- $1 $2 $3 $4 --final --samples 4 --threads 4 > logs/$1_$3.log 2>&1; echo "$1 $3-$4 $(( $(date +%s) - t0 ))s rc=$?" >> logs/times.txt; }
export -f one; export B
echo "start $(date +%T)" >> logs/times.txt
cat jobs.txt | xargs -P 2 -I{} bash -c 'one "{}"'
echo "end $(date +%T)" >> logs/times.txt
