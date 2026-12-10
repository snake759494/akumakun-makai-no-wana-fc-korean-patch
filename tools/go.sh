#!/bin/bash
# go.sh "cmd1;cmd2;..." [shotname]  -> appends commands, waits, takes shot
cd /y
IFS=';' read -ra C <<< "$1"
for c in "${C[@]}"; do echo "$c" | sed 's/^ *//' >> cmd.txt; done
S=${2:-g.png}; echo "shot $S" >> cmd.txt
n=$(wc -l < cmd.txt)
timeout 300 bash -c "until grep -q \"^done $n \" log.txt 2>/dev/null; do sleep 0.3; done"
grep ERR log.txt | tail -3
