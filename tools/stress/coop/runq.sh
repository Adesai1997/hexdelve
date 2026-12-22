#!/bin/bash
# The long co-op run: every line of queue.txt (or of the file named) is one stress.py run, two at a time for two cores, about 20 minutes in all.
# Usage: bash runq.sh [queue file]   Logs go to out/q<line>.log (or $OUT); the DONE and VIOLATION lines are printed at the end
cd "$(dirname "$0")" || exit 1
Q="${1:-queue.txt}"; O="${OUT:-out}"; mkdir -p "$O"; export O
n=0
while IFS= read -r line || [ -n "$line" ]; do n=$((n+1)); echo "$n $line"; done < "$Q" | xargs -P 2 -L 1 bash -c 'i=$0; timeout 900 python3 stress.py "$@" > "$O/q$i.log" 2>&1; echo "done $i $(date +%T)" >> "$O/queue.done"'
grep -h "DONE\|VIOLATION" "$O"/q*.log | cut -c1-400
