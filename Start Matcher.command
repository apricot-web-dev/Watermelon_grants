#!/bin/zsh
cd "${0:A:h}" || exit 1
if curl -fsS http://127.0.0.1:8765/ | grep -q 'Watermelon Grants'; then
  open http://127.0.0.1:8765/
else
  python3 match.py --open
fi
