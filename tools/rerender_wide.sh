#!/bin/sh
# Redo, on a wider canvas, any frame where the pose ran into the edge of the normal one.
# Run after render_wizard.py has finished.
cd "$(dirname "$0")/.." || exit 1
for size in 256 288 320; do
  for p in 0 1; do BIG=$size python3 tools/render_wizard.py "$PWD/renders/wizard_big" $p 2 > renders/wizard_big_$p.log 2>&1 & done
  wait
done
