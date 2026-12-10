#!/bin/bash
# usage: play.sh rom [cols] < commands ; S = screenshot
ROM=$1; COLS=${2:-4}
cd /y
taskkill //F //IM EmuHawk.exe >/dev/null 2>&1
rm -f log.txt s*.png
n=0; : > cmd.txt
while read -r l; do
  if [ "$l" = "S" ]; then n=$((n+1)); echo "shot s$n.png" >> cmd.txt; else echo "$l" >> cmd.txt; fi
done
echo "shot sEND.png" >> cmd.txt
echo "exit" >> cmd.txt
(cd bizhawk; ./EmuHawk.exe --lua=Y:/drv.lua "Y:/$ROM" >/dev/null 2>&1 &)
timeout 1500 bash -c "until grep -qE 'shot sEND' log.txt 2>/dev/null; do sleep 1; done"
sleep 1; taskkill //F //IM EmuHawk.exe >/dev/null 2>&1
grep ERR log.txt
python -c "
from PIL import Image
n=$n;C=$COLS;R=max(1,(n+C-1)//C)
if n:
  c=Image.new('RGB',(256*C,240*R))
  for i in range(n): c.paste(Image.open(f's{i+1}.png').resize((256,240)),((i%C)*256,(i//C)*240))
  c.save('sheet.png')"
