# Devre kontrol raporu — Rev A

Tarih: 2026-09-23. Yöntem: şematik netlist'i (kicad-cli) her entegrenin datasheet uygulama devresiyle pin pin karşılaştırıldı, tasarım değerleri hesaplandı, kart üstünde dekuplaj kondansatörlerinin pin uzaklıkları ölçüldü. Simülasyon yapılmadı (BQ24074 ve TPS63031 için SPICE modeli yok).

## 1. Pin / net denetimi — 103 kontrol, 0 hata

| Blok | Kontrol edilen | Sonuç |
|---|---|---|
| BQ24074 (U3) | 16 pin: TS, BAT×2, CE, EN1/EN2, PGOOD, VSS, CHG, OUT×2, ILIM, IN, TMR, ISET, EP | datasheet pin tablosuyla birebir |
| TPS63031 (U5) | 11 pin: VOUT, L1/L2, PGND, VIN, EN, PS/SYNC, VINA, GND, FB, EP | FB→VOUT (sabit 3,3 V), PS/SYNC=GND, VINA=VIN |
| BQ29700 (U4) + YJQ3622A (Q1) | COUT→şarj FET gate, DOUT→deşarj FET gate, VSS=hücre−, V−→2,2 k→PACK−, BAT→330 Ω, 0,1 µF | TI uygulama devresiyle aynı; FET'ler ortak drain, S1 hücre−, S2 PACK− |
| ESP32-C3-MINI-1 (U1) | 3V3, EN, USB D−/D+ (IO18/IO19), IO4/IO5/IO10/IO1/IO3/IO6/IO7, strapping IO2/IO8/IO9, UART, 22 GND pini, 14 NC pini | doğru |
| USB-C (J2) + USBLC6 (U2) + TVS (D2) | CC1/CC2 5,1 k, VBUS→IN, D±→ESD dizisi, kılıf GND | doğru |
| Pasifler | 24 direnç, 13 kondansatör, bobin, LED'ler, anahtarlar, soketler | hepsi beklenen netlerde |
| Güç netleri | VBUS, VSYS, BAT+, CELL−, +3V3, GND, FET_MID | birbirinden ayrı, kısa devre yok; tek pinli net yok |

## 2. Hesaplanan değerler

| Büyüklük | Değer | Kaynak |
|---|---|---|
| Şarj akımı | 494 mA (R<sub>ISET</sub> 1,8 k) | K<sub>ISET</sub> = 890 AΩ |
| USB giriş akım sınırı | 1,03 A (R<sub>ILIM</sub> 1,5 k, EN2=1 / EN1=0) | K<sub>ILIM</sub> = 1550 AΩ |
| Sonlandırma akımı | ≈49 mA (ITERM boş, %10 varsayılan) | datasheet |
| Güvenlik zamanlayıcı | 6,3 saat (R<sub>TMR</sub> 47 k) | 10 × 48 s/kΩ × 47 |
| EN2 gerilimi | 3,70 V (100 k, dahili 285 k pull-down), eşik 1,3 V | datasheet |
| TS | 10 k sabit = termistör devre dışı, geçerli seviye | datasheet |
| Harici LED (D3) | 6,4 mA (220 Ω) | (3,3 − 1,9) / 220 |
| Durum LED'i (D1) | 3,0 mA (470 Ω) | (3,3 − 1,9) / 470 |
| Pil ölçümü (IO3) | 2,10 V @ 4,2 V, ADC 11 dB aralığında; bölücü 4,5 µA | 470 k / 470 k |
| TPS63031 EN | VSYS (≤4,4 V) ile sürülüyor, mutlak sınır 7 V | datasheet |
| BQ24074 çıkışı | 4,4 V USB'de, pil gerilimi pilde; TPS63031 girişi 1,8–5,5 V | datasheet |

## 3. Kart yerleşimi — dekuplaj mesafeleri

İlk yönlendirmede ölçülen pad–pin uzaklıkları (mm) ve düzeltme sonrası:

| Kondansatör → pin | Önce | Sonra |
|---|---|---|
| C2 100 nF → U1 3V3 | 13,8 | 2,9 |
| C1 10 µF → U1 3V3 | 15,4 | 4,3 |
| C10 10 µF → U5 VOUT | 5,0 | 2,3 |
| C11 10 µF → U5 VOUT | 5,3 | 2,6 |
| C9 10 µF → U5 VIN | 1,9 | 2,6 |
| C4 1 µF → U3 IN | 9,7 | 1,3 |
| C5 10 µF → U3 OUT | 6,3 | 2,2 |
| C6 4,7 µF → U3 BAT | 7,6 | 2,3 |
| C7 100 nF → U4 BAT | 2,5 | 2,5 |

Yeniden yönlendirme sonrası DRC: 0 kopuk bağlantı, 0 boşluk/kısa devre hatası. USB-C'nin ikinci VBUS pedi (A9B4) otoyönlendiricide açıkta kalmıştı; ped sırasının üstünden geçen 0,3 mm'lik bir üst katman iziyle diğer VBUS pedine bağlandı (her iki fiş yönünde de VBUS sağlanır).

Bulgu: bağlantılar doğru ama kondansatörler otomatik yerleşimde pinlerden uzak kalmıştı. ESP32 ve buck-boost için bu, besleme gürültüsü ve WiFi anında ani akımda gerilim çökmesi riski demek. Düzeltme: kondansatörler pinlerin 1–3 mm yakınına taşındı ve kart yeniden yönlendirildi.

## 4. Kalan riskler (tasarım kararı, hata değil)

- Mikroswitch ayak izi D2F/KW10 desenine göre; farklı bir switch alınırsa uymayabilir.
- Güç anahtarının ortak pini SSSS811101'de 2 numaralı pin varsayıldı; pin 1 ortak olsa bile devre pull-down sayesinde çalışır (analiz edildi).
- USB'den 1 A çekilebilir; 500 mA'lık eski PC portlarında BQ24074'ün DPPM döngüsü şarj akımını otomatik düşürür, kart çökmez.
- İlk prototipte ölçülmesi gerekenler: TPS63031 çıkış dalgalanması (≤50 mV beklenir), şarj akımı (≈0,5 A), pil ADC okuması, deep-sleep akımı.
