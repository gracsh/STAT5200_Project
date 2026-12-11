#!/usr/bin/env bash
# Reproduce analysis. See REPRODUCIBILITY.md for prerequisites and limitations.
set -euo pipefail
cd "$(dirname "$0")/src"

case "${1:-}" in
  "")
    python 01_download.py
    python 02_build_exposure.py
    python 03_build_panel.py
    ;;
  --skip-download)
    python 02_build_exposure.py
    python 03_build_panel.py
    ;;
  --from-processed)
    ;;
  *)
    echo "Usage: bash run_all.sh [--skip-download | --from-processed]" >&2
    exit 2
    ;;
esac
python 04_models.py
python 05_figures.py
python 06_data_stats.py
