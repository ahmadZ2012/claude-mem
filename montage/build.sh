#!/bin/bash
# build.sh 16x9|9x16 — full pipeline: render montage, logo intro/outro, cover card, music, thumbnail
set -e
O=$1
if [ "$O" = 16x9 ]; then R=render.cjs; M=main.mp4; L=logo_h.mp4; VF="fps=25,setsar=1,format=yuv420p";
else R=render_v.cjs; M=main_v.mp4; L=logo_intro.mp4; VF="fps=25,setsar=1,format=yuv420p"; fi
node $R
ffmpeg -y -loglevel error -i $L -an -vf "$VF" -c:v libx264 -crf 16 -preset fast intro_$O.mp4
ffmpeg -y -loglevel error -i intro_$O.mp4 -i $M -i intro_$O.mp4 -filter_complex "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]" -map "[v]" -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p body_$O.mp4
./withcover.sh cover_$O.jpg body_$O.mp4 ibrahim_ould_sidaty_${O}_no_music.mp4
./remix.sh ibrahim_ould_sidaty_${O}_no_music.mp4 mix_$O.mp4 1.5 0.14
ffmpeg -y -loglevel error -i mix_$O.mp4 -i cover_$O.jpg -map 0 -map 1 -c copy -disposition:v:1 attached_pic -movflags +faststart ibrahim_ould_sidaty_$O.mp4
rm -f intro_$O.mp4 body_$O.mp4 mix_$O.mp4 $M
