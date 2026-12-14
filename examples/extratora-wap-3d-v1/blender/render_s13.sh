#!/bin/bash
# Cycles CPU 6 amostras + OIDN, 720x1280, 30 fps. Retomável (use_overwrite False). 2 processos x 4 threads.
cd /workspace/tiktok-shop-videos/extratora-wap-3d-v1/blender; B=/workspace/tools-blender/blender-4.5.17-linux-x64/blender; mkdir -p logs
one() { t0=$(date +%s); nice -n 5 $B -b -P extratora_3d.py -- $1 --samples 6 --threads 4 > logs/$(echo $1 | tr ' ' '_' | cut -c1-20).log 2>&1; echo "$1 $(( $(date +%s) - t0 ))s" >> logs/times.txt; }
export -f one; export B
echo "start $(date +%T)" >> logs/times.txt
cat jobs_s13.txt | xargs -P 2 -I{} bash -c 'one "{}"'
echo "end $(date +%T)" >> logs/times.txt
