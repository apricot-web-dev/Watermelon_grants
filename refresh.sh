#!/bin/sh
# Run inside this project. Serialize database writers.
set -eu
cd "$(dirname "$0")"
if [ "$#" -eq 0 ]; then set -- 2025 2026; fi
python3 fetch.py federal "$@"
python3 stage.py
python3 - <<'PY'
from collect import *
ingest(connect(),max(DATA.glob('GrantsDB*.zip')))
PY
python3 get_extra.py
python3 uk.py
python3 sectors.py
python3 monitor.py
python3 report.py
python3 summarize_funders.py
