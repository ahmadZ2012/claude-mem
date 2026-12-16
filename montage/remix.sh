#!/bin/bash
# remix.sh <video_without_music> <output> [cover_seconds] [music_volume]  — music3 looped seamlessly at 20% + logo sound on intro/outro
set -e
V=$1; OUT=$2; PRE=${3:-0}; VOL=${4:-0.20}
LI=$(ffprobe -v error -show_entries format=duration -of csv=p=0 logo_intro.mp4)
TOT=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V")
SEG=$(ffprobe -v error -show_entries format=duration -of csv=p=0 music3.mp3)
N=$(python3 -c "import math;print(math.ceil($TOT/($SEG-2))+1)")
IN=""; FC=""; prev="0"
for i in $(seq 0 $((N-1))); do IN="$IN -i music3.mp3"; done
for i in $(seq 1 $((N-1))); do FC="$FC[$prev][$i]acrossfade=d=2:c1=qsin:c2=qsin[x$i];"; prev="x$i"; done
ffmpeg -y -loglevel error $IN -filter_complex "${FC}[$prev]aresample=48000,atrim=0:$TOT,volume=$VOL,afade=t=in:d=1,afade=t=out:st=$(python3 -c "print($TOT-4)"):d=4[o]" -map "[o]" -ac 2 bed3.wav
OFF=$(python3 -c "print(int(($TOT-$LI)*1000))")
ffmpeg -y -loglevel error -i "$V" -i logo_intro.mp4 -i bed3.wav -filter_complex \
 "[1:a]aresample=48000,volume=0.8,asplit[la0][lb0];[la0]adelay=$(python3 -c "print(int($PRE*1000))")|$(python3 -c "print(int($PRE*1000))")[la];[lb0]adelay=$OFF|$OFF[lb];[2:a][la][lb]amix=inputs=3:normalize=0:duration=first[a]" \
 -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 256k -movflags +faststart "$OUT"
rm -f bed3.wav
