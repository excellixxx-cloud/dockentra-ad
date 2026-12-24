#!/bin/bash
# Final frames 0–568 in chunks. Every finished chunk is saved to git, so a restarted machine loses at most one:
# chunks already in domino/chunks are skipped. Run again to resume.
cd "$(dirname "$0")"; FR=/tmp/claude-0/domino-frames; mkdir -p $FR
BR=$(git branch --show-current)
for a in $(seq 0 40 560); do
  b=$((a + 39)); [ $b -gt 568 ] && b=568; o=chunks/c$(printf %03d $a).mp4
  [ -s $o ] && continue
  SKIP=1 python3.13 scene.py $FR 720 7 $a:$b 2>&1 | grep -E "^FRAME|Error"
  [ "$(for f in $(seq $a $b); do ls $FR/f$(printf %04d $f).png; done 2>/dev/null | wc -l)" = $((b - a + 1)) ] || { echo "CHUNK $a INCOMPLETE"; exit 1; }
  ffmpeg -loglevel error -y -framerate 24 -start_number $a -i $FR/f%04d.png -frames:v $((b - a + 1)) -c:v libx264 -preset slow -crf 6 -pix_fmt yuv444p $o
  git add $o && git commit -qm "Domino render: frames $a-$b" -- $o && git push -q origin $BR; echo "CHUNK $a DONE $(date +%T)"
done
echo ALLDONE
