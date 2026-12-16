#!/bin/bash
# withcover.sh <cover.jpg> <video_without_music> <output_without_music>
# 1.5 s cover card (fades to white over its last 0.5 s, matching the white start of the logo intro), then the video.
set -e
IFS=, read W H < <(ffprobe -v error -select_streams v -show_entries stream=width,height -of csv=p=0 "$2")
ffmpeg -y -loglevel error -loop 1 -t 1.5 -framerate 25 -i "$1" -i "$2" -filter_complex \
 "[0:v]scale=${W}:${H},format=yuv420p,fade=t=out:st=1.0:d=0.5:color=white,setsar=1[c];[1:v]setsar=1,format=yuv420p[m];[c][m]concat=n=2:v=1:a=0[v]" \
 -map "[v]" -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p -movflags +faststart "$3"
