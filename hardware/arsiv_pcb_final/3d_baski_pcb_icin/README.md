# 3D baskı — Zinzino Coaster kutusu v2

Bu klasördeki STL'ler senin orijinal `alt_kisim.STL`, `plata.STL`, `üst_kisim.STL` dosyalarının Rev A PCB'ye uyarlanmış halidir. Değişiklikler orijinal mesh üzerinde boolean işlemlerle yapıldı; dış ölçüler, kapak üstündeki yazı ve genel form korundu. Sayısal spesifikasyon `KUTU_DEGISIKLIKLERI.md`, çizim `kontrol/layout_final.png`.

## Dosyalar

| Dosya | Parça | Değişiklik |
|---|---|---|
| `alt_kisim_v2.stl` | taban | pil braketleri, ön direkler ve modül yuvaları kaldırıldı; 4 yay direği korundu; 4 dayama kaburgası (Y=19,5) eklendi; 4 adet Ø1,6 vida pilot deliği açıldı; USB-C, anahtar, buton ve LED açıklıkları yeni konuma taşındı |
| `plata_v2.stl` | plaka | 75,5 → 74,5 mm; altında 4 yay çıkıntısı (Ø5 × 2) ve Ø6 × 8,6 mm itici pim |
| `ust_kisim_v2.stl` | kapak | duvar açıklıkları tabanla aynı yeni konumlara taşındı, geri kalanı aynı |
| `kontrol/*.png` | — | Kesit görüntüleri: STL'lerin PCB ile hizası, açıklıkların yeri |

## Baskı ayarları

| Parça | Yön | Destek | Notlar |
|---|---|---|---|
| Taban | açık tarafı yukarı, taban tablaya | gerekmez (duvar delikleri küçük, köprüleme yeter) | 0,2 mm katman, 3–4 çevre, %20 dolgu |
| Plaka | düz yüzü tablaya, çıkıntılar ve pim yukarı | gerekmez | 0,2 mm katman, %30 dolgu; pim tepesine yük geliyor, 4+ çevre |
| Kapak | üst halka tablaya (ters) | gerekmez | 0,2 mm katman; yazı tablaya bakar, temiz çıkar |

Malzeme: PETG önerilir (PLA da olur). Kaburgalar ve pim yük taşıdığı için dolguyu düşük tutma.

## Montaj

1. PCB'yi tabana oturt: köşe kesikleri yay direklerine, kenar çentikleri kaburgalara gelir; USB-C, anahtar, buton ve LED kendi deliklerine bakar. 4 adet M2 × 4 kendinden dişli vida ile pilot deliklere vidala.
2. Pili kartın alt yarısına (boş bölge) 1 mm köpük çift taraflı bantla yapıştır, JST fişini "BAT" soketine tak.
3. Yayları direklere geçir. Yay: tel 0,4 mm, dış çap 6 mm, serbest boy 16–17 mm, sertlik ≤ 0,15 N/mm, ön yüksüz.
4. Plakayı yay çıkıntıları aşağı, pim aşağı olacak şekilde yayların üstüne koy; pim mikroswitch'in tam üstüne gelir.
5. Kapağı geçir. Şişeyi koyunca plaka 1,3 mm inip switch'i tetikler, 1,7 mm'de kaburgalara oturur.

Not: (70,25, 14,25) konumundaki pilot delik tabanın altındaki 1 mm'lik girintiye denk geldiği için alttan açık çıkar; M2 × 4 vida kullanıldığında vida ucu tabanın dış yüzeyini geçmez, tutuş için yeterlidir.

## Kontrol edilecekler (ilk baskıdan sonra)

- Boş şişe (≈250 g) switch'i tetikliyor mu; tetiklemiyorsa yaylar sert, daha ince telli yay kullan.
- Plaka kaburgalara oturduğunda switch'e yük binmiyor olmalı (plaka altı ile switch arası 0,4 mm ek yol).
- Kollu mikroswitch kullanırsan pim boyunu kol ucu yüksekliğine göre kısalt; STL'deki 8,6 mm plunger tipi (D2F-01F) içindir.
