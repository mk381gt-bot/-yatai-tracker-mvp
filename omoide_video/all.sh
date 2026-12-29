xargs -P4 -L1 python3 render.py < jobs.txt 2> render.err || { echo FAIL; tail -5 render.err; exit 1; }
for k in long short{1,2,3}_{youtube,insta}; do ls seg/${k}_*.mp4 | sed "s/.*/file '&'/" > $k.txt; ffmpeg -v error -y -f concat -i $k.txt -i mix_$k.m4a -c copy -shortest -movflags +faststart fin/$k.mp4 || exit 1; done
echo ALLDONE; ls -la fin
