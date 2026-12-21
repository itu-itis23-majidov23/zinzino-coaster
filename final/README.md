# Zinzino Coaster — modül versiyonu (özel PCB yok)

Kutu, hazır modüllerle yapılır: modüller lehim, kablo, bant, sıcak silikon ve yapıştırıcı ile bağlanır. Bu klasörde basılacak 3 STL, yerleşim ve kablolama çizimi, montaj sırası ve testler var.

| Dosya | Ne |
|---|---|
| `3d_baski/alt_kisim_modul.stl` | Taban: modül yuvaları, mikroswitch tablası, kablo kanalları, yay direkleri (aynı zamanda dayama) |
| `3d_baski/plaka_modul.stl` | Üst plaka: kenarlardan 0,45 mm küçültüldü, altına Ø14 mm itici eklendi |
| `3d_baski/ust_kisim_modul.stl` | Kapak: USB-C açıklığı büyütüldü, LED deliği Ø3,2 mm oldu |
| `gorseller/yerlesim_ve_kablolama.png` | **Ana çizim:** her parçanın yeri ve her kablonun güzergâhı |
| `gorseller/lehim_sablonu_1e1.pdf` | **1:1 A4 şablon:** kablolar üstünde kesilir, parçalar üstünde lehimlenir. %100 ölçekle yazdırın |
| `gorseller/baglanti_semasi.png` | Elektrik bağlantı şeması (kablo numaraları ana çizimle aynı) |
| `gorseller/3d_*.png`, `gorseller/kontrol_*.png` | 3D görünüşler, kesitler, duvar delikleri |

Yönler: **ön** = kapakta ZINZINO / BALANCE HERO yazan yüz. **Arka** = USB-C şarj girişi ve güç anahtarı. Buton ve LED, öne bakarken **sol** yandadır.

![Yerleşim ve kablolama](gorseller/yerlesim_ve_kablolama.png)

---

## 1. Malzemeler

| Parça | Adet | Not |
|---|---|---|
| ESP32-C3 SuperMini | 1 | Pilden 5V pininden beslenir (kart üstündeki regülatör 3,3 V'a düşürür) |
| TP4056 Type-C şarj modülü, **korumalı** (B+, B−, OUT+, OUT− olan 6 pedli tip) | 1 | 4 pedli korumasız tip kullanılırsa pilin kendi koruma devresi olmalı |
| LiPo 603450, 3,7 V 1000 mAh | 1 | 6 × 34 × 50 mm, kendi koruma kartı olan |
| IC162 mini kollu mikroswitch | 1 | Yaklaşık 12,8 × 5,8 × 6,5 mm gövde, 2 montaj deliği 6,5 mm aralıklı; COM + NO kullanılır |
| 6×6×5 mm 4 bacaklı buton | 1 | Kurulum (provisioning) ve fabrika ayarı için |
| IC-192B kilitli ("çıt çıt") güç anahtarı | 1 | Delik 6 × 6 mm, 5,8 × 5,8 mm gövdeye göre |
| 5 mm kırmızı LED | 1 | Bardak değişiminde 3 sn yanar (GPIO 10) |
| 220 Ω direnç | 1 | 150–330 Ω arası da olur |
| Baskı yayı | 4 | Dış çap 6–7 mm, **iç çap ≥ 5,2 mm**, serbest boy 19–20 mm, tel 0,3 mm (yumuşak) |
| Silikon kablo 26–28 AWG | ~1 m | Kırmızı, siyah, sarı, yeşil, mavi |
| Daralan makaron 1,5–2 mm ve 3 mm | biraz | Direnç ve LED bacakları için |
| Çift taraflı köpük bant (~1 mm) | 1 rulo | Pil, ESP, TP4056 için |
| Kapton ya da izole bant | | Kabloları tabana yatırmak için |
| Sıcak silikon | | Anahtar, LED, buton yuvaları |
| İnce çift taraflı bant + hızlı yapıştırıcı | biraz | Mikroswitch'i tablaya sabitlemek için. **M2 vida kullanmayın**, vida başı pile değiyor (bölüm 4) |

Artık gerekmeyenler: özel PCB, JLCPCB siparişi, BQ24074 / TPS63031 vb. (Arşiv: `hardware/arsiv_pcb_final/`.)

### Malzeme analizinden çıkan noktalar

1. **Plakanın bastığı mikroswitch'in yeri yoktu.** Eski tabanda ne mikroswitch yuvası ne de plakada basan bir çıkıntı vardı. Şimdi plakanın ortasında Ø14 mm itici, tabanda da switch'in yapıştırıldığı bir tabla var (ayarı bölüm 5'te).
2. **Şişe switch'i ezmesin.** Yay direkleri uzatıldı. Plaka 2,0 mm inince direklere oturur ve yük switch'e değil direklere biner. Kesitler: `gorseller/kontrol_kesit_merkez.png`.
3. **ESP'nin USB-C'si takılıyken güç anahtarı KAPALI olmalı.** SuperMini kartlarında USB 5V'u ile 5V pini arasında diyot olduğuna güvenmeyin. Diyot yoksa, anahtar açıkken takılan USB 5V'u doğrudan pile basar. Yazılım yüklerken anahtar her zaman kapalı olmalı.
4. **TP4056: B− ile OUT− aynı şey değil.** Tüm GND kabloları OUT−'tan çıkar, B−'ye sadece pilin eksi ucu bağlanır.
5. **TP4056 1 A ile şarj ederken ısınır.** Modül 2 mm rayların üstünde durur (altında hava boşluğu), ama kutuyu **PETG** basmak daha güvenli. PLA'da şarj sırasında modülün değdiği yer yumuşayabilir.
6. **USB-C açıklığı büyütüldü (13 × 7,5 mm).** Eski 9 × 3 mm yarıkta taban duvarı ve kapak birlikte 2,2 mm kalınlık ediyordu. Bu kalınlık yüzünden kablo fişi sokete tam oturmuyordu. Artık fişin plastik başı da deliğe girebiliyor.
7. **Kapak oturması.** Eskiden taban ile kapak arasında kenar başına 0,05 mm boşluk vardı, bu baskıda sıkışır. Taban dıştan 0,15 mm inceltildi.
8. **Plaka 75,5 mm idi, iç boşluk da 75,5 mm.** Sürtmesin diye plaka 74,6 mm'ye indirildi.
9. **LED deliği.** Kapaktaki Ø1,5 mm delik LED'in eksenine göre 0,75 mm kaymıştı. Delik ortalandı ve Ø3,2 mm'ye büyütüldü, ışık daha iyi görünür.
10. **Güç anahtarı ölçüsü.** Delik 5,8 × 5,8 mm gövdeye göre. Elinizdeki 7 × 7 mm ya da daha büyükse delik eğe ile genişletilebilir; STL'yi de `hardware/enclosure_modul/` içinden yeniden üretebiliriz.
11. **Pil ömrü ölçülmedi.** Wi-Fi sürekli bağlı kalıyor. İlk prototipte tam şarjdan kapanmaya kadar geçen süreyi not edin.

---

## 2. 3D baskı

| Parça | Dosya | Tablaya yön | Destek | Ayar |
|---|---|---|---|---|
| Taban | `alt_kisim_modul.stl` | açık tarafı yukarı | yok | 0,2 mm katman, 3 duvar, %20 dolgu. Yay direkleri ince (Ø4,4 × 12 mm): minimum katman süresi açık olsun |
| Plaka | `plaka_modul.stl` | düz yüz tablaya, itici ve çıkıntılar yukarı | yok | 4 duvar, %30 dolgu |
| Kapak | `ust_kisim_modul.stl` | üst halka tablaya (ters çevir) | yok | Yan duvar 0,7 mm: ince duvar algılama (Arachne) açık, 2 çevre |

Malzeme: **PETG** önerilir, PLA da olur (bkz. analiz 5).

İlk baskıdan sonra kontrol:
- Kapak tabana elle geçiyor mu? Çok sıkıysa tabanın dışını hafif zımparala; gevşekse içine bir kat kâğıt bant yapıştır.
- Plaka tabanın içinde sürtmeden 2 mm inip çıkıyor mu?
- USB-C kablosu kapak takılıyken TP4056'ya tam oturuyor mu?

---

## 3. Kablolama

![Bağlantı şeması](gorseller/baglanti_semasi.png)

| No | Nereden | Nereye | Renk | Kesim boyu |
|---|---|---|---|---|
| 1 | Pil + | TP4056 **B+** | kırmızı | 65 mm (pilin kendi kablosu yetiyorsa onu kısalt) |
| 2 | Pil − | TP4056 **B−** | siyah | 75 mm |
| 3 | TP4056 **OUT+** | güç anahtarı orta bacak | kırmızı | 70 mm |
| 4 | güç anahtarı yan bacak | ESP **5V** | kırmızı | 90 mm |
| 5 | TP4056 **OUT−** | mikroswitch **COM** | siyah | 50 mm |
| 6 | mikroswitch **COM** | ESP **G** | siyah | 65 mm |
| 7 | mikroswitch **NO** | ESP **4** (GPIO4) | sarı | 70 mm |
| 8 | TP4056 **OUT−** | LED − (kısa bacak), oradan butonun 1. bacağı | siyah | 55 mm + 30 mm |
| 9 | ESP **10** (GPIO10) | 220 Ω → LED + (uzun bacak) | yeşil | 55 mm (direnç arada, makaronlu) |
| 10 | ESP **5** (GPIO5) | butonun 2. bacağı (1. bacağın çaprazı) | mavi | 70 mm |

Düzenli kablolama kuralları:
- **Kabloları `lehim_sablonu_1e1.pdf` üstünde kesin ve lehimleyin.** Tablodaki boylara yükseklik ve soyma payı dahildir, daha uzunu kutuda kabarıklık yapar.
- Her uca en fazla 2 kablo gelir. OUT− padine 5 ve 8, mikroswitch COM'una 5 ve 6 bağlanır.
- 1–2 numaraları birbirine sar (bükümlü çift). 4, 6 ve 7 aynı yoldan ESP'nin USB tarafına gider, bunları yan yana bantla.
- 9 numara (yeşil) sol duvardaki kanaldan geçer. 3 ve 4 numaralar TP4056 ile ara bölme arasından gider.
- Kablolar tabana yatık gitsin, havaya kalkmasın. Plaka dayamadayken tabanla arasında yaklaşık 16 mm var, ama yayların ve ortadaki iticinin altına kablo girmemeli.
- Direnç ve LED bacaklarını makaronla kapat. TP4056 OUT+ ile OUT− arasında çıplak tel kalmasın.

Kart üstündeki yazıya göre bağla:
- ESP'de 5V / G / 3.3 / 4 sırası bir kenarda, 5 / 6 / 7 / 8 / 9 / 10 sırası diğer kenarda. Çizimde 5V sırası öne bakıyor. Senin kartında tersse kablolar aynı pinlere gider, sadece ESP'nin öbür kenarından bağlanır.
- TP4056'daki ped sırası (OUT+, B+, B−, OUT−) üreticiye göre değişir, çizimdeki sıra temsilîdir.
- Güç anahtarı 6 bacaklı: aynı sıradaki **orta** bacak ile bir **yan** bacağı kullan. Multimetreyle kontrol et: basılıyken kısa devre, açıkken açık devre.
- Buton 4 bacaklı: **çapraz** iki bacağı kullan.

---

## 4. Montaj sırası

### 4a. Önce baskıda elle düzeltmeler

3 Aralık tarihli STL'lerde aşağıdaki noktalar elle düzeltilmeli. Yeniden baskı gerekmez.

1. **Buton bloğu.** Sol duvardaki Ø7 mm deliğin tam arkasındaki dik bloğu yan keskiyle dipten kesin, parçayı atmayın. Blokla duvar arası 3,8 mm, buton ise ucuyla birlikte 5 mm; blok dururken buton yuvasına girmiyor.
2. **Kapaktaki güç anahtarı deliği.** Kapağın arkasındaki 6 × 6 mm kare deliğin altında kalan ~4 mm'lik duvarı delik genişliğinde kesin, delik aşağı açık bir çentik olsun. Kapak yukarıdan aşağı kayarak takılıyor; kesmezseniz dışarı çıkan anahtar ucu kapağı durdurur.
3. **LED yuvası.** İki yanak arası tam 5,0 mm. LED girmezse yanakları eğeyle biraz açın.

### 4b. Lehim (kutunun dışında, 1:1 şablonun üstünde)

1. **Yazılımı yükleyin.** ESP'yi tek başına USB'ye takın, `pio run -t upload` (bölüm 7). Pin header takmayın.
2. Kabloları şablondaki çizgilere göre kesin, uçlarını 3 mm soyup lehimleyin. Makaronu lehimden **önce** kabloya geçirin.
3. Mikroswitch bacaklarını ~2 mm kalacak şekilde kısaltın, yoksa tabana değer.
4. Sırayla lehimleyin: ESP → TP4056 (OUT+, OUT−) → mikroswitch → LED ve direnç → buton → güç anahtarı. Pil bu aşamada bağlı değil.
5. **Pilsiz test:** güç anahtarı kapalıyken ESP'yi kendi USB'sinden besleyin, bölüm 6'daki 1–4. maddeleri yapın.
6. USB'yi çıkarın. Pili en son bağlayın: önce siyah → B−, sonra kırmızı → B+. Pilin iki ucunu aynı anda soymayın, birini lehimleyip izole etmeden diğerine geçmeyin. Kutupları multimetreyle doğrulayın.
7. TP4056'ya bir kez şarj kablosu takın. Koruma devresi pil ilk bağlandığında kapalı kalabilir ve OUT+/OUT−'ta gerilim görünmez; şarj onu uyandırır.

### 4c. Kutuya yerleştirme

1. **TP4056:** arkaya, iki rayın üstüne, köpük bantla. USB-C'si arka duvardaki büyük deliğe tam yaslanır.
2. **Güç anahtarı:** arkadaki kare deliğe, rafın üstüne. Ucu dışarı baksın, gövdeyi sıcak silikonla sabitleyin.
3. **Buton:** ucu Ø7 mm deliğe. Kestiğiniz bloğu bacakların arasından butonun arkasına geri yapıştırın.
4. **LED:** iki yanak arasına. Ucu taban duvarının dışına taşmasın, kapak takılırken çarpar.
5. **ESP:** sol ön köşeye, köpük bantla. Anten ucu sol duvara, USB-C'si ortaya bakar.
6. **Mikroswitch:** tablanın pile bakan yüzüne, kolu yukarıda. Gövdenin üstü tablanın üst kenarıyla aynı hizada olsun. Şimdilik ince çift taraflı bantla tutturun, yapıştırıcı ayardan sonra.
7. **Pil:** sağ duvara tam yaslayın, kabloları arkaya baksın, köpük bantla yapıştırın. Switch'e bakan kenarına bir kat kapton çekin. Pilin yanında vida, kesik tel ucu ya da sivri lehim kalmamalı.
8. Kabloları çizimdeki yollara yatırıp kapton bantla tabana tutturun.
9. **Yaylar ve plaka**, sonra mikroswitch ayarı (bölüm 5).
10. **Kapak.** Sürtünmeyle durur. Yapıştırmayın, yazılım güncellemesi için açılması gerekiyor.

---

## 5. Mikroswitch ayarı (plaka basınca tık)

Rakamlar:
- Plaka boştayken iticinin alt yüzü tabandan 16,0 mm yukarıda durur.
- Plaka 2,0 mm inince yay direklerine oturur, itici 14,0 mm'ye iner.
- Mikroswitch tablasının üstü 13,0 mm'dedir. Switch gövdesi tablayı en fazla 0,5 mm geçebilir, yoksa plaka gövdeye basar.

Ayar adımları:
1. Yayları direklere geçir. Plakayı, çıkıntıları yaylara gelecek şekilde üstüne koy. İtici ortada olduğu için plakanın hangi yöne çevrildiği önemli değil.
2. Cihazı aç. Plakayı ortadan parmakla yavaşça bastır.
   - **İstenen:** dayamaya oturmadan önce tık sesi gelir ve kırmızı LED 3 sn yanar. Bırakınca yine tık gelir ve LED yine 3 sn yanar.
   - **Plaka dayamaya oturuyor ama tık yok:** switch'i 0,5 mm yukarı al.
   - **Plaka hiç basılmadan switch basılı (LED bırakınca yanıyor):** switch'i 0,5 mm aşağı al.
   - **Kural:** plaka dayamadayken switch'in gövdesi iticiye değmemeli, sadece kolu basılmalı.
3. Ayar bitince switch'i iki yanından hızlı yapıştırıcı ya da sıcak silikonla tablaya sabitle. Yapıştırıcı kolun dibine ve gövdenin içine kaçmasın.
4. **Yay testi:** plaka ortasına bir telefon (~200 g) konunca plaka dayamaya kadar inmeli. Boş BalanceOil şişesi yaklaşık 250 g. İnmiyorsa yaylar sert ya da fazla uzun: tel kalınlığı 0,3 mm'den fazla olmasın, boyu 19 mm'ye kısalt.

---

## 6. Test listesi

Kapak takılmadan:
1. Güç anahtarı kapalıyken: TP4056 OUT+ ile OUT− arası kısa devre değil (multimetre, ohm).
2. ESP'ye güç verilince (pilsiz testte ESP'nin USB'si, sonra pil + anahtar) üstündeki mavi LED yanıp söner, telefonda `Zinzino_…` Wi-Fi ağı görünür (kurulum modu).
3. Mikroswitch'e elle basınca kırmızı LED 3 sn yanar, bırakınca yine yanar.
4. Buton: 10 sn basılı tutunca fabrika ayarına döner ve cihaz yeniden başlar. (Kısa basış, Wi-Fi'ye bağlıyken kurulum modunu açar; kurulum modundayken görünür bir etkisi yoktur.)
5. Arka USB-C'den şarj: TP4056'nın kırmızı LED'i yanar. Kutu kapalıyken LED pek görünmez, delikten hafif ışık sızabilir.

Kapak takılıyken:
6. Kurulumda Wi-Fi şifresini gir. Şişeyi koy ve kaldır, sunucuya `ON`/`OFF` gidiyor mu kontrol et (`https://zinzino.vcamp.tech/device-events/glass`).
7. Buton kapaktaki Ø4 mm delikten kalem ucuyla basılabiliyor mu?
8. Şarj kablosu kapak takılıyken tam oturuyor mu?

---

## 7. Yazılım yükleme (kutu monteliyken)

1. **Güç anahtarını KAPAT** (bkz. analiz 3).
2. Kapağı ve plakayı kaldır. USB-C kablosunu ESP'ye tak. Kablo sığmazsa ESP'yi bandından hafifçe kaldır, kablolarda pay var.
3. Repo kökünde `pio run -t upload`.
   - Port görünmezse: ESP'deki **BOOT** düğmesini basılı tut, **RESET**'e bas-bırak, sonra BOOT'u bırak, tekrar yükle.
4. Kabloyu çıkar, ESP'yi yerine bastır, plakayı ve kapağı tak, anahtarı aç.

Hangi yazılım: `platformio.ini` içindeki `src_dir` hangi klasörü gösteriyorsa o yüklenir (`zinzino_system` ya da `zinzino_endpoint`).

---

## 8. Sorun giderme

| Belirti | Çözüm |
|---|---|
| ESP Wi-Fi'ye bağlanamıyor ya da bağlantı sık kopuyor | Bazı SuperMini kartlarında anten bölgesi zayıf. Yazılımda `WiFi.begin(...)` satırının hemen arkasına `WiFi.setTxPower(WIFI_POWER_8_5dBm);` eklemek genelde çözüyor |
| Seri monitörde hiçbir şey yazmıyor | `platformio.ini`'deki `[env]` altına `build_flags = -DARDUINO_USB_MODE=1 -DARDUINO_USB_CDC_ON_BOOT=1` ekle |
| Boş şişe tetiklemiyor | Bölüm 5: switch'i yukarı al ya da yayları yumuşat |
| Şişe kalkınca LED yanmıyor, switch basılı kalıyor | Switch çok yüksekte ya da kablo plakanın altına sıkışmış |
| Kapak gevşek | İçine bir kat kâğıt bant yapıştır |
| Kapak çok sıkı | Tabanın dış yüzünü 240'lık zımparayla hafifçe al |
| Fiş TP4056'ya tam girmiyor | TP4056'yı arka duvara tam yasla, modülün USB-C'si duvardaki deliğe girmeli |

---

## 9. Kaynak dosyalar

- STL'ler, ekibin orijinal `alt_kisim.STL`, `plata.STL` ve `üst_kisim.STL` dosyalarından türetildi: boolean işlemlerle düzenlendi, dış form ve kapak yazısı aynı kaldı.
- Üretici script'ler `hardware/enclosure_modul/` klasöründe. Ölçüler (yuva yerleri, yay dayaması, itici boyu) `build_modul.py` dosyasının başında. Değiştirip `./uret.sh` çalıştırınca STL'ler ve bu klasördeki görseller yeniden üretilir.
- PCB'li sürümün tüm dosyaları `hardware/arsiv_pcb_final/` ve `hardware/kicad/` klasörlerinde.
