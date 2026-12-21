# Kutu üreticisi (modül versiyonu)

`final/3d_baski/*.stl` ve `final/gorseller/*.png` buradaki script'lerle üretilir. Girdi, depo kökündeki orijinal `alt_kisim.STL`, `plata.STL`, `üst_kisim.STL`.

```bash
python3 -m venv .venv && .venv/bin/pip install trimesh manifold3d shapely networkx matplotlib pillow rtree scipy
PY=.venv/bin/python ./uret.sh
```

| Script | Ne yapar |
|---|---|
| `build_modul.py` | Orijinal mesh'leri düzenler: iç parçaları siler, yuvaları, yay dayamalarını, mikroswitch tablasını ve plaka iticisini ekler, delikleri açar. Tüm ölçüler dosyanın başında (`P` sözlüğü ve sabitler) |
| `kontrol.py` | Plaka 0 / 2,0 / 2,05 mm basılıyken taban, plaka ve kapak çakışmasını hesaplar; kesit ve plan görselleri |
| `cizimler.py` | Yerleşim + kablo güzergâhı çizimi ve bağlantı şeması |
| `gorsel_3d.py`, `render.py` | Gölgeli 3D önizlemeler |

Koordinatlar `alt_kisim.STL` ile aynı: X 0–78,5, Z 0–78,5, Y yukarı, taban üstü Y=3, duvar üstü Y=22,5. Z=0 ön yüz (yazı), Z=78,5 arka (USB-C). Kapak koordinatı = taban + (0,75, 0,2, 0,75).
