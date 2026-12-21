# PCB baskı ve dizgi — Zinzino Coaster Rev A

## Dosyalar

| Dosya | Ne için |
|---|---|
| `zinzino_coaster_gerbers.zip` | Kart üretimi. Bakır, maske, pasta, serigrafi, kenar, delik ve delik haritası tek zip. Üreticiye bu yüklenir. |
| `bom_jlcpcb.csv` | Dizgi (SMT) için malzeme listesi. JLCPCB formatı: Comment, Designator, Footprint, LCSC Part #. |
| `cpl_jlcpcb.csv` | Dizgi için yerleşim dosyası (pick & place). |
| `schematic.pdf` | Şematik, referans için. |
| `top.pdf`, `bottom.pdf`, `top.png`, `bottom.png` | Kartın üst ve alt görünümü, kontrol için. |

## Sipariş (JLCPCB, jlcpcb.com → Order now)

1. **Gerber yükle:** `zinzino_coaster_gerbers.zip`. Önizlemede 74 × 74 mm, 2 katman görünmeli; köşelerdeki 4 kare kesik ve kenarlardaki 4 çentik doğrudur.
2. **Kart ayarları:**

   | Alan | Değer |
   |---|---|
   | Layers | 2 |
   | Dimensions | 74 × 74 mm (otomatik gelir) |
   | PCB Thickness | 1.6 mm |
   | Material | FR-4, TG 130–140 yeterli |
   | Surface Finish | **ENIG** (0,5 mm pitch QFN/WSON için; HASL de çalışır ama ENIG daha güvenli) |
   | Outer Copper Weight | 1 oz |
   | Solder Mask / Silkscreen | yeşil / beyaz (fark etmez) |
   | Min via hole / diameter | 0.3 mm / 0.5 mm (standart) |
   | Remove Order Number | "Specify a location" seç; kartın alt yüzüne basılır |
   | Quantity | 5 |

3. **Remarks / not alanına:** `Corner cut-outs and edge notches are intentional. NPTH holes in the USB-C footprint are alignment pegs. Please place the order number on the bottom side.`
4. **PCB Assembly** kutusunu işaretle: **Economic**, **Top side**, adet 5 (veya 2). Sonra:
   - BOM olarak `bom_jlcpcb.csv`, CPL olarak `cpl_jlcpcb.csv` yükle.
   - Parça eşleştirme ekranında LCSC kodlu 14 kalem otomatik gelir. Direnç ve kondansatörler için önerilen "Basic" parçaları seç (değer ve kılıf zaten dosyada).
   - Eşleşmeyen / dizgiye girmeyen parçaları "Do not place" bırak: SW1, SW2 (BOOT/RST tact, istersen LCSC eşdeğeri seç), SW4 mikroswitch, SW5 provisioning butonu, D3 3 mm LED, J1/J3/J4 JST soketler, H1–H4 delikler.
   - Yerleşim önizlemesinde U1 (ESP32 modülü), U3, U4, U5, Q1, U2 için **pin 1 yönünü** kontrol et; JLC bazı kılıfları döndürür, oradaki "Rotate" ile düzelt.
5. Siparişi onayla. Kartlar SMD parçaları takılı, delikli parçalar takılmamış gelir.

## Kart geldikten sonra elle takılacak parçalar

| Ref | Parça | Not |
|---|---|---|
| SW4 | Mikroswitch, Omron D2F-01F veya KW10 eşdeğeri (12,8 × 5,8 mm, 3 pin 5,08 mm) | Serigrafideki COM/NO yönüne göre tak; pad 1–2 COM tarafı, pad 3 NO |
| SW5 | 6 × 6 mm yandan basmalı tact (Alps SKHHLWA010 tipi, 2 pin + 2 sabitleme pimi) | Buton kart kenarından dışarı bakar |
| D3 | 3 mm kırmızı LED | Uzun bacak (anot) serigrafideki işaretli pede; yatay, ışık kart kenarına bakar |
| J3 | JST-PH 2 pin soket, pil için | Serigrafide "BAT + −" |
| J4 | JST-PH 2 pin soket (isteğe bağlı, mikroswitch'i kabloyla bağlamak için) | SW4 takılıysa gerekmez |
| J1 | JST-PH 4 pin soket (isteğe bağlı, UART: G 3V TX RX) | Sadece hata ayıklama için |
| SW1, SW2 | PTS810 tipi SMD tact (dizgide seçilmediyse) | BOOT ve RESET |
| — | LiPo 603450 1000 mAh, JST-PH fişli | Kutuplamayı sokete takmadan multimetreyle doğrula |

## İlk çalıştırma

1. Pil takmadan USB-C'yi bağla: U3 yanında CHG davranışı yerine kart üstündeki durum LED'i (D1) firmware'e göre yanıp söner.
2. Firmware'i USB-C üzerinden yükle: `pio run --target upload`. Kart doğrudan USB Serial/JTAG ile programlanır, harici USB-seri çevirici gerekmez. İlk yüklemede BOOT basılı tutup RST'ye basmak gerekebilir.
3. Firmware'de bu kart için değişecek pinler: `LED_STATUS_PIN` 8 → 1; pil ölçümü GPIO 3 (ADC); şarj durumu GPIO 6 (~CHG) ve GPIO 7 (~PGOOD). Buton GPIO 5, mikroswitch GPIO 4, harici LED GPIO 10 aynı kaldı.
4. Pili tak, güç anahtarını ON tarafına it, kutuyu kapat.
