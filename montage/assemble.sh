#!/bin/bash
# intro + montage + outro, continuous music bed (seamless loop, silence trimmed) + logo sound
set -e
ffmpeg -y -loglevel error -i logo_intro.mp4 -vf "scale=-2:1080,pad=1920:1080:(ow-iw)/2:0:white,fps=25,setsar=1,format=yuv420p" \
  -c:v libx264 -crf 16 -preset fast -c:a aac -ar 48000 -ac 2 intro_land.mp4
LI=$(ffprobe -v error -show_entries format=duration -of csv=p=0 intro_land.mp4)
LM=$(ffprobe -v error -show_entries format=duration -of csv=p=0 main.mp4)
TOT=$(python3 -c "print($LI*2+$LM)")
# music: drop leading/trailing silence, loop with 1.5 s crossfades, lower volume
ffmpeg -y -loglevel error -ss 0.22 -to 23.17 -i music2.mp3 -ar 48000 -ac 2 seg.wav
N=$(python3 -c "import math;print(math.ceil($TOT/(22.95-1.5))+1)")
IN=""; FC=""; prev="0"
for i in $(seq 0 $((N-1))); do IN="$IN -i seg.wav"; done
for i in $(seq 1 $((N-1))); do FC="$FC[$prev][$i]acrossfade=d=1.5:c1=qsin:c2=qsin[x$i];"; prev="x$i"; done
ffmpeg -y -loglevel error $IN -filter_complex "${FC}[$prev]atrim=0:$TOT,volume=0.18,afade=t=in:d=1,afade=t=out:st=$(python3 -c "print($TOT-4)"):d=4[o]" -map "[o]" bed_full.wav
OFF=$(python3 -c "print(int(($LI+$LM)*1000))")
ffmpeg -y -loglevel error -i intro_land.mp4 -i main.mp4 -i intro_land.mp4 -i bed_full.wav -filter_complex \
 "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v];[0:a]volume=0.8[la];[2:a]volume=0.8,adelay=$OFF|$OFF[lb];[3:a][la][lb]amix=inputs=3:normalize=0:duration=first[a]" \
 -map "[v]" -map "[a]" -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart ibrahim_ould_sidaty_montage.mp4
ffmpeg -y -loglevel error -i ibrahim_ould_sidaty_montage.mp4 -an -c:v copy ibrahim_ould_sidaty_no_music.mp4
rm -f seg.wav intro_land.mp4
