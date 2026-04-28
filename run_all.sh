#!/usr/bin/env bash
# Run all Task 3-9 download scripts in sequence, logging each.
# Usage: bash run_all.sh
set -u

HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE"

mkdir -p logs

TASKS=(
  "03_gutenberg"
  "04_direct_downloads"
  "05_ccel"
  "07_latin_and_franciscan"
  "08_liturgical_and_hymns"
  "09_archive_and_misc"
)

echo "=========================================================="
echo "CatholicCorpus — running all download scripts"
echo "=========================================================="

for dir in "${TASKS[@]}"; do
  if [[ ! -f "$dir/download_script.py" ]]; then
    echo "⚠  $dir: no download_script.py, skipping"
    continue
  fi
  echo
  echo "▶ $dir"
  logfile="logs/${dir}.log"
  (cd "$dir" && python3 download_script.py) 2>&1 | tee "$logfile"
  echo "  → log: $logfile"
done

echo
echo "=========================================================="
echo "Task 6 (Catholic Encyclopedia) is ~3 hours — run it separately:"
echo "  cd 06_catholic_encyclopedia && nohup python3 download_script.py > crawl.log 2>&1 &"
echo "=========================================================="
