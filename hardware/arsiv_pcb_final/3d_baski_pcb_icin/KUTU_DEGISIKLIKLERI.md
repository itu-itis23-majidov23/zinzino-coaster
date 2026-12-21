# Kutu değişiklikleri — Rev A PCB'ye göre

Koordinat sistemi: `alt_kisim.STL` ile aynı (X sağa, Z ileri, Y yukarı; mm). Taban dış yüzeyi Y=0, taban üstü Y=3,0, iç boşluk 75,5 × 75,5.
PCB koordinatından kutu koordinatına dönüşüm: `X = x + 2,25`, `Z = 76,25 − y` (PCB sol üst köşesi kutuda X=2,25, Z=76,25).

## 1. PCB (değişmez, kutu buna uyar)

| Özellik | Değer |
|---|---|
| Dış ölçü | 74 × 74 mm, kalınlık 1,6 mm |
| Köşe kesikleri | 4 köşede 9 × 9 mm kare kesik (yay direkleri ve yaylar bu boşluktan geçer) |
| Kaburga çentikleri | arka duvar X 36,75–41,75; ön duvar X 36,75–41,75; sol duvar Z 17,5–22,5; sağ duvar Z 36,75–41,75; hepsi 2,5 mm derin |
| Vida delikleri | Ø2,2, merkezleri kutu koordinatında (14,25, 62,75), (65,25, 52,25), (14,25, 14,25), (70,25, 14,25) |
| Oturma | Doğrudan taban üstüne (Y=3,0), PCB üst yüzü Y=4,6 |

## 2. Tabanda yapılacaklar

- **Kaldır:** pil braketleri (X≈11,85 ve 61,15, Z≈51) ve ön duvardaki dört küçük direk (X 11,1 / 18,9 / 54,1 / 61,9). Kartla çakışıyor.
- **Yay direkleri kalsın:** Ø5, merkezler (7,36, 7,36), (71,14, 7,36), (7,36, 71,14), (71,14, 71,14), yükseklik Y=5.
- **Vida pilot delikleri:** yukarıdaki 4 merkezde Ø1,6, derinlik 2,5 (M2×4 kendinden dişli vida, kart üstten vidalanır).
- **Dayama kaburgaları ×4:** 3 mm geniş, 2,5 mm derin, tabandan **Y=19,5**'e kadar. Konumlar: arka duvar X 37,75–40,75; ön duvar X 37,75–40,75; sol duvar Z 18,5–21,5; sağ duvar Z 37,75–40,75.
- **Pil cebi yok:** pil kartın üstünde durur (bölge X 20–70, Z 5,25–39,25, üst yüzü Y≈10,6). Karta 1 mm köpük çift taraflı bant ile yapıştırılır.

## 3. Duvar açıklıkları (yeni yükseklikler)

| Açıklık | Duvar | Konum | Boyut |
|---|---|---|---|
| USB-C | arka (Z=77) | X 45,5–55,0, Y 4,3–8,3 | 9,5 × 4,0, köşeler R1 |
| Güç anahtarı (SSSS811101) | arka | X 59,75–65,75, Y 4,2–9,2 | 6 × 5 |
| Buton (SKHH yandan) | sağ (X=77) | Z 61,5, Y 8,1 | Ø7 |
| LED 3 mm | sağ | Z 49,0, Y 6,6 | Ø3,5 |

Kapak (`üst_kisim.STL`) açıklıkları aynı X/Z'de, +0,75 mm dış kabuk ofsetiyle; Y değerleri aynı.

## 4. Plaka (`plata.STL`)

- Boyut 75,5 → **74,5 mm** (boşlukla sürtünmesin).
- Altına **itici pim**: Ø6, merkez kutu koordinatında **(39,25, 43,25)**. Mikroswitch plunger tipi (D2F-01F, 0,74 N) ise pim boyu ≈ **8,6 mm** (plaka altı Y=21,2'den plunger üstü Y≈12,1'e, 0,5 mm ön boşluk). Kollu tip kullanılırsa kol ucu yüksekliğine göre yeniden hesaplanır.
- Yay yuvaları (Ø5 çıkıntılar) aynı kalır.

## 5. Yay ve kuvvet

- Ürün: BalanceOil+ 300 ml şişe, boş ≈250–300 g, dolu ≈550–600 g.
- Tetiklenme noktasında toplam direnç < 1,8 N olmalı: switch 0,74 N + 4 yay × k × 1,3 mm. Bu yüzden **k ≤ 0,15 N/mm**, ön yük sıfır (yay serbest boyu ≈ dinlenme boyu).
- Yol: dinlenme Y=21,2 → tetik ≈19,9 → dayama 19,5. Dayamalar tüm yükü alır, switch aşırı yola girmez.

## 6. Mikroswitch seçimi

Kart üstünde D2F/KW10 deseni: 12,8 × 5,8 × 6,5 mm gövde, 3 pin 5,08 mm aralık. Önerilen: Omron D2F-01F (0,74 N, plunger) veya eşdeğer KW10. Elinizdeki kollu switch'i kullanacaksanız J4 (2 pinli JST) üzerinden kablo ile de bağlanabilir.
