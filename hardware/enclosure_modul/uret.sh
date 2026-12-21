#!/usr/bin/env bash
# Kutuyu (STL) ve tüm görselleri yeniden üretir.
# Gerekli: python3 + pip install trimesh manifold3d shapely networkx matplotlib pillow rtree scipy
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}
$PY build_modul.py      # final/3d_baski/*.stl + layout.json
$PY kontrol.py          # çakışma kontrolü + final/gorseller/kontrol_*.png
$PY cizimler.py         # final/gorseller/yerlesim_ve_kablolama.png, baglanti_semasi.png
$PY gorsel_3d.py        # final/gorseller/3d_*.png
