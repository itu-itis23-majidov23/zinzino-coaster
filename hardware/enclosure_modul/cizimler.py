import sys, json, numpy as np, trimesh, matplotlib
import os
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
STL_DIR = os.path.join(REPO, "final", "3d_baski")
IMG_DIR = os.path.join(REPO, "final", "gorseller")
LAYOUT = os.path.join(HERE, "layout.json")
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch
from shapely.geometry import Polygon, LineString

base = trimesh.load(os.path.join(STL_DIR, "alt_kisim_modul.stl"))
L = json.load(open(LAYOUT)); P = L["P"]

def outline(ax, y, **kw):
    s = base.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
    for e in s.discrete:
        ax.plot(e[:, 0], e[:, 2], **kw)

def part(ax, key, label, fc, z=2, alpha=0.85, fs=9, rot=0):
    x0, x1, z0, z1 = P[key]
    ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, fc=fc, ec="k", lw=1.0, alpha=alpha, zorder=z))
    ax.text((x0 + x1) / 2, (z0 + z1) / 2, label, ha="center", va="center", fontsize=fs, zorder=10, rotation=rot,
            fontweight="bold")

# --------------------------------------------------------------------------------------------- wires
# base frame points (X, Z); X axis is drawn inverted (true top view, front at the bottom)
ESP_A = {"5V": (56.8, 15.6), "G": (59.3, 15.6), "4": (64.4, 15.6)}           # edge A (front edge, Z=15)
ESP_B = {"5": (56.8, 32.4), "10": (69.5, 32.4)}                                # edge B (back edge, Z=33)
TP = {"B+": (47.5, 50.2), "B-": (50.5, 50.2), "OUT+": (55.5, 50.2), "OUT-": (44.0, 50.2)}
LATCH = {"C": (63.0, 69.6), "NO": (65.0, 69.6)}
MS = {"COM": (40.0, 40.0), "NO": (40.0, 34.5)}
LED = {"K": (70.0, 48.0), "A": (70.0, 50.0)}
BTN = {"1": (70.2, 58.4), "2": (70.2, 64.6)}
BAT = {"+": (28.0, 64.2), "-": (24.0, 64.2)}

W = [
    # id, from, to, colour, label, polyline
    ("1", "Pil +", "TP4056 B+", "red", [BAT["+"], (28, 66.0), (40.0, 66.0), (40.0, 53.5), (47.5, 53.5), TP["B+"]]),
    ("2", "Pil −", "TP4056 B−", "black", [BAT["-"], (24, 67.0), (41.0, 67.0), (41.0, 54.5), (50.5, 54.5), TP["B-"]]),
    ("3", "TP4056 OUT+", "Anahtar orta", "red", [TP["OUT+"], (61.5, 50.2), (61.8, 66), LATCH["C"]]),
    ("4", "Anahtar yan", "ESP 5V", "red", [LATCH["NO"], (63.2, 66), (63.0, 46.5), (52.6, 40.0), (52.6, 16.0), ESP_A["5V"]]),
    ("5", "TP4056 OUT−", "Mikroswitch COM", "black", [TP["OUT-"], (44.0, 47.5), (41.5, 44.5), MS["COM"]]),
    ("6", "Mikroswitch COM", "ESP G", "black", [MS["COM"], (47.5, 32.0), (51.6, 26.0), (51.6, 14.0), (59.3, 14.0), ESP_A["G"]]),
    ("7", "Mikroswitch NO", "ESP GPIO4", "gold", [MS["NO"], (46.5, 30.5), (50.6, 24.5), (50.6, 13.2), (64.4, 13.2), ESP_A["4"]]),
    ("8", "TP4056 OUT−", "LED − → Buton", "black", [TP["OUT-"], (44.0, 47.8), (60.5, 47.8), (68.4, 46.6), LED["K"], (68.6, 53.5), BTN["1"]]),
    ("9", "ESP GPIO10", "220Ω → LED +", "green", [ESP_B["10"], (69.5, 35.0), (75.6, 36.5), (75.6, 44.0), (71.5, 45.2), LED["A"]]),
    ("10", "ESP GPIO5", "Buton", "royalblue", [ESP_B["5"], (56.8, 34.6), (66.6, 35.2), (66.6, 63.0), BTN["2"]]),
]

# cut lengths (mm): drawn route + ~25 mm for height changes and stripping, rounded up to 5 mm; same table as final/README.md
CUT = {"1": "65", "2": "75", "3": "70", "4": "90", "5": "50", "6": "65", "7": "70", "8": "55 + 30", "9": "55", "10": "70"}

def L_mm(pts):
    return LineString(pts).length

# --------------------------------------------------------------------------------------------- drawing 1: layout + wiring
fig, ax = plt.subplots(figsize=(15, 15))
outline(ax, 4.0, color="0.55", lw=0.8)
outline(ax, 12.5, color="0.2", lw=1.2)
for (x, z) in L["SPRING_POSTS"]:
    ax.add_patch(Circle((x, z), 3.3, fc="none", ec="0.4", ls="--", lw=0.8))
    ax.text(x, z, "yay", ha="center", va="center", fontsize=7, color="0.35")
part(ax, "battery", "LiPo 603450\n(6×34×50)\nçift taraflı köpük bant", "#f6d6a8", fs=11)
part(ax, "esp", "ESP32-C3\nSuperMini\n(antenin ucu duvara)", "#b9d7f0", fs=9)
part(ax, "tp4056", "TP4056\nType-C\n(2 mm raylar üstünde)", "#c9e8c3", fs=9)
part(ax, "latch", "Güç\nanahtarı", "#e5c6ef", fs=7)
part(ax, "led", "LED", "#ffb3b3", fs=7)
part(ax, "button", "Buton", "#d8d8d8", fs=7, rot=90)
part(ax, "ms_body", "Mikro-\nswitch", "#ffd27f", fs=7)
ax.add_patch(Circle((39.25, 39.25), 7, fc="none", ec="tab:blue", lw=1.2, ls=":"))
ax.text(31.6, 40.5, "plaka itici\nØ14 (merkez)", fontsize=8, color="tab:blue")
ax.annotate("", xy=(51.0, 24.0), xytext=(54.4, 24.0), arrowprops=dict(arrowstyle="->", color="0.3"))
ax.text(53.0, 25.2, "ESP USB-C", fontsize=7, color="0.3", ha="center")

for wid, a, b, col, pts in W:
    pts = np.array(pts)
    ax.plot(pts[:, 0], pts[:, 1], "-", color=col, lw=2.4, zorder=6, solid_capstyle="round")
    ax.plot(*pts[0], "o", color=col, ms=5, zorder=7, mec="k"); ax.plot(*pts[-1], "o", color=col, ms=5, zorder=7, mec="k")
    mid = pts[len(pts) // 2]
    ax.text(mid[0], mid[1], wid, fontsize=9, zorder=9, ha="center", va="center",
            bbox=dict(boxstyle="circle,pad=0.15", fc="white", ec=col, lw=1.2))
# pad labels
for d, kk in [(ESP_A, "A"), (ESP_B, "B")]:
    for k, (x, z) in d.items():
        ax.text(x, z + (-1.6 if kk == "A" else 1.6), k, fontsize=7, ha="center", va="center", zorder=9)
for k, (x, z) in TP.items():
    ax.text(x, z + 1.6, k, fontsize=6.5, ha="center", zorder=9)

# wall labels
ax.text(39, -4.5, "ÖN (ZINZINO yazısı)", ha="center", fontsize=12, fontweight="bold")
ax.text(39, 82.0, "ARKA: USB-C şarj (TP4056) + güç anahtarı", ha="center", fontsize=12, fontweight="bold")
ax.text(82.5, 39, "SOL YAN: buton + LED", rotation=90, va="center", ha="center", fontsize=12, fontweight="bold")
ax.text(-4.0, 39, "SAĞ YAN", rotation=90, va="center", ha="center", fontsize=12, fontweight="bold")
ax.set_xlim(85, -7); ax.set_ylim(-7, 85); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("Taban — yerleşim ve kablolama (ÜSTTEN bakış, yazılı ön yüz aşağıda)", fontsize=14)
# legend table
rows = [f"{wid:>2}  {a} → {b}  ({CUT[wid]} mm)" for wid, a, b, col, pts in W]
ax.text(84, -6.5, "Kablolar (kesim boyu, yükseklik + soyma payı dahil):\n" + "\n".join(rows), fontsize=8.5, family="monospace",
        va="bottom", ha="left", bbox=dict(fc="white", ec="0.6"))
plt.tight_layout()
plt.savefig(os.path.join(IMG_DIR, "yerlesim_ve_kablolama.png"), dpi=110)
plt.close()

# --------------------------------------------------------------------------------------------- drawing 2: wiring schematic
fig, ax = plt.subplots(figsize=(14, 8.5))
ax.set_xlim(0, 140); ax.set_ylim(-4, 84); ax.axis("off")
def box(x, y, w, h, title, fc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4", fc=fc, ec="k"))
    ax.text(x + w / 2, y + h + 1.8, title, ha="center", fontsize=11, fontweight="bold")
def pin(x, y, name, side):
    ax.plot(x, y, "ko", ms=4, zorder=5)
    ax.text(x + (1.2 if side == "l" else -1.2), y, name, ha="left" if side == "l" else "right", va="center", fontsize=10)
    return (x, y)
def wire(pts, col, lab=None, at=None):
    pts = np.array(pts, float); ax.plot(pts[:, 0], pts[:, 1], "-", color=col, lw=2.2, zorder=3)
    if lab:
        p = pts[at] if at is not None else pts[len(pts) // 2]
        ax.text(p[0], p[1], lab, fontsize=9, ha="center", va="center", zorder=6,
                bbox=dict(boxstyle="circle,pad=0.2", fc="white", ec=col, lw=1.2))
box(4, 58, 16, 16, "LiPo 603450", "#f6d6a8"); bp = pin(20, 70, "+", "r"); bm = pin(20, 62, "−", "r")
box(32, 48, 22, 30, "TP4056 Type-C", "#c9e8c3")
tbp = pin(32, 70, "B+", "l"); tbm = pin(32, 62, "B−", "l"); top_ = pin(54, 70, "OUT+", "r"); tom = pin(54, 56, "OUT−", "r")
box(68, 64, 16, 12, "Güç anahtarı (çıt çıt)", "#e5c6ef"); sc = pin(68, 70, "orta", "l"); sy = pin(84, 70, "yan", "r")
box(110, 6, 24, 70, "ESP32-C3 SuperMini", "#b9d7f0")
e5 = pin(110, 70, "5V", "l"); eg = pin(110, 56, "G", "l"); e4 = pin(110, 40, "GPIO4", "l"); e5_ = pin(110, 26, "GPIO5", "l"); e10 = pin(110, 12, "GPIO10", "l")
box(76, 32, 14, 14, "Mikroswitch", "#ffd27f"); mc = pin(76, 42, "COM", "l"); mn = pin(90, 38, "NO", "r")
box(76, 18, 14, 8, "Buton 6×6", "#d8d8d8"); b1 = pin(76, 22, "1", "l"); b2 = pin(90, 22, "2", "r")
box(76, 2, 14, 10, "LED 5 mm", "#ffb3b3"); lk = pin(76, 5, "− kısa", "l"); la = pin(90, 9, "+ uzun", "r")
wire([bp, tbp], "red", "1"); wire([bm, tbm], "black", "2")
wire([top_, sc], "red", "3"); wire([sy, (98, 70), e5], "red", "4", at=1)
wire([tom, (62, 56), (62, 42), mc], "black", "5", at=2)
wire([(70, 42), (70, 50), (100, 50), (100, 56), eg], "black", "6", at=2); ax.plot(70, 42, "ko", ms=5)
wire([mn, (102, 38), (102, 40), e4], "gold", "7", at=1)
wire([(62, 42), (60, 42), (60, 5), lk], "black", "8", at=2); ax.plot(62, 42, "ko", ms=5)
wire([(66, 5), (66, 22), b1], "black"); ax.plot(66, 5, "ko", ms=5)
wire([b2, (102, 22), (102, 26), e5_], "royalblue", "10", at=1)
wire([e10, (100, 12), (100, 9), la], "green", "9", at=2)
ax.add_patch(Rectangle((94, 7.9), 4.5, 2.2, fc="w", ec="k", zorder=6)); ax.text(96.2, 12.3, "220 Ω", fontsize=8.5, ha="center")
ax.text(2, -3, "• TP4056'da B− ile OUT− aynı değildir: tüm toprak (GND) kabloları OUT−'tan çıkar. 5 ve 8 aynı OUT− padine gelir.\n"
               "• Buton 4 bacaklı: çapraz iki bacağı kullan. Anahtar 6 bacaklı: aynı sıradaki orta + bir yan bacak (ölçerek doğrula).\n"
               "• Mikroswitch: COM + NO (normalde açık). NC kullanılmaz.",
        fontsize=9.5, va="bottom")
ax.set_title("Bağlantı şeması (numaralar yerleşim çizimindeki kablo numaralarıyla aynı)", fontsize=13)
plt.tight_layout(); plt.savefig(os.path.join(IMG_DIR, "baglanti_semasi.png"), dpi=110); plt.close()

# --------------------------------------------------------------------------------------------- drawing 3: 1:1 A4 soldering template
MM = 1 / 25.4
fig = plt.figure(figsize=(210 * MM, 297 * MM))
def mm_axes(left, bottom, w, h, xlim, ylim):
    """Axes whose data unit is exactly 1 mm on paper (left/bottom/w/h in mm on an A4 page)."""
    a = fig.add_axes([left / 210, bottom / 297, w / 210, h / 297]); a.set_xlim(*xlim); a.set_ylim(*ylim); a.axis("off"); return a
fig.text(0.5, 0.972, "Zinzino Coaster — lehim ve kablo şablonu (1:1)", ha="center", fontsize=13, fontweight="bold")
fig.text(0.5, 0.956, "A4, ölçek %100 (\"sayfaya sığdır\" KAPALI) yazdır. Önce aşağıdaki 50 mm çizgiyi cetvelle kontrol et.", ha="center", fontsize=8.5)
ax = mm_axes(14, 188, 90, 90, (84.25, -5.75), (-5.75, 84.25))
outline(ax, 12.5, color="0.3", lw=0.8); outline(ax, 4.0, color="0.75", lw=0.4)
for key, lab, rot in [("battery", "PİL", 0), ("esp", "ESP32-C3\n(USB ortaya →)", 0), ("tp4056", "TP4056\n(USB arkaya ↑)", 0), ("latch", "GÜÇ", 0), ("led", "LED", 0), ("button", "BTN", 90), ("ms_body", "SWITCH", 90)]:
    x0, x1, z0, z1 = P[key]
    ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, fc="#f4f4f4", ec="k", lw=0.8, zorder=2))
    ax.text((x0 + x1) / 2, (z0 + z1) / 2 + (4 if key == "tp4056" else 0), lab, ha="center", va="center", fontsize=5.5, rotation=rot, zorder=3, color="0.35")
for wid, a, b, col, pts in W:
    q = np.array(pts); ax.plot(q[:, 0], q[:, 1], "-", color=col, lw=1.3, zorder=6)
    ax.plot(q[[0, -1], 0], q[[0, -1], 1], "o", color=col, ms=2.6, mec="k", mew=0.4, zorder=7)
    m = q[len(q) // 2]; ax.text(m[0], m[1], wid, fontsize=5, ha="center", va="center", zorder=9, bbox=dict(boxstyle="circle,pad=0.12", fc="white", ec=col, lw=0.8))
for d, dz in [(ESP_A, -3.4), (ESP_B, -1.8), (TP, 2.0)]:
    for k, (x, z) in d.items():
        ax.text(x, z + (1.9 if d is ESP_A else dz), k, fontsize=4.6, ha="center", va="center", zorder=10)
ax.text(39, -4.3, "ÖN (yazılı yüz)", ha="center", fontsize=7, fontweight="bold"); ax.text(39, 80.6, "ARKA", ha="center", fontsize=7, fontweight="bold")

t = mm_axes(108, 188, 92, 90, (0, 92), (0, 90))
t.text(0, 87, "Lehim sırası (kutunun DIŞINDA, bu kâğıt üstünde)", fontsize=8.5, fontweight="bold", va="top")
t.text(0, 81, "\n".join([
    "1. ESP'ye yazılımı yükle. Pin header takma.",
    "2. ESP: kırmızı (4)→5V, siyah (6)→G, sarı (7)→pin 4,\n     mavi (10)→pin 5, yeşil (9)→pin 10",
    "3. TP4056: kırmızı (3)→OUT+, siyah (5) ve (8)→OUT−",
    "4. Mikroswitch: siyah (5) ve (6)→COM, sarı (7)→NO",
    "5. LED: yeşil (9)→220 Ω→uzun bacak,\n     siyah (8) ve (8b)→kısa bacak",
    "6. Buton: siyah (8b) ve mavi (10)→çapraz iki bacak",
    "7. Güç anahtarı: kırmızı (3)→orta, kırmızı (4)→yan bacak",
    "8. Pil YOKKEN, anahtar KAPALI, ESP'nin USB'siyle test et.",
    "9. USB'yi çıkar. Pil: önce siyah (2)→B−, sonra kırmızı (1)→B+",
    "10. TP4056'ya şarj kablosu tak: koruma devresi uyanır.",
    "11. Kabloyu çıkar, anahtarı aç: mavi LED yanıp söner.",
    "", "Pedleri konuma göre değil, kart üstündeki yazıya göre bağla.",
    "Makaronu lehimden ÖNCE kabloya geçir."]), fontsize=7.6, va="top", linespacing=1.55)

c = mm_axes(10, 82, 190, 100, (0, 190), (0, 100))
c.plot([0, 50], [96, 96], "k-", lw=1.2)
for v in (0, 50): c.plot([v, v], [94.5, 97.5], "k-", lw=1.2)
c.text(52, 96, "= 50 mm (kontrol çizgisi)", fontsize=7.5, va="center")
c.text(0, 90, "Kablo kesim boyları — kabloyu çizginin üstüne koy, iki ucundan kes (her uçtan 3 mm soy)", fontsize=8.5, fontweight="bold", va="center")
bars = [("1", "Pil + → B+", 65, "red"), ("2", "Pil − → B−", 75, "black"), ("3", "OUT+ → güç anahtarı orta", 70, "red"), ("4", "güç anahtarı yan → ESP 5V", 90, "red"),
        ("5", "OUT− → switch COM", 50, "black"), ("6", "switch COM → ESP G", 65, "black"), ("7", "switch NO → ESP 4", 70, "gold"), ("8", "OUT− → LED kısa bacak", 55, "black"),
        ("8b", "LED kısa bacak → buton", 30, "black"), ("9", "ESP 10 → 220 Ω → LED uzun bacak", 55, "green"), ("10", "ESP 5 → buton (çapraz bacak)", 70, "royalblue")]
for i, (n, lab, mm, col) in enumerate(bars):
    x = 0 if i < 6 else 98; y = 80 - (i if i < 6 else i - 6) * 13.5
    c.plot([x, x + mm], [y, y], "-", color=col, lw=3, solid_capstyle="butt")
    for v in (x, x + mm): c.plot([v, v], [y - 2, y + 2], "k-", lw=0.7)
    c.text(x, y + 3.2, f"{n})  {lab}  —  {mm} mm", fontsize=7.5, va="bottom")

n = mm_axes(10, 12, 190, 66, (0, 190), (0, 66))
n.text(0, 64, "Baskıda elle yapılacak düzeltmeler (parçaları takmadan önce)", fontsize=8.5, fontweight="bold", va="top")
n.text(0, 58, "\n".join([
    "• Buton: Ø7 deliğin tam arkasındaki dik bloğu yan keskiyle dipten kes. Bu blok dururken buton yuvasına girmez.",
    "   Butonu deliğe tak, kestiğin parçayı butonun arkasına geri yapıştır.",
    "• Kapak: arkadaki kare deliğin altında kalan ~4 mm'lik duvarı, delik genişliğinde (6 mm) kes. Delik aşağı açık bir çentik olur;",
    "   yoksa dışarı çıkan güç anahtarı ucu kapağın aşağı inmesini engeller.",
    "• LED yuvası tam 5,0 mm: LED girmezse iki yanağı eğeyle biraz aç. LED'in ucu taban duvarının dışına taşmamalı.",
    "• Mikroswitch'i M2 vidayla TAKMA: vida başı pile değer. İnce çift taraflı bant + iki yanına yapıştırıcı kullan. Bacaklarını ~2 mm'ye kısalt.",
    "   Başlangıç yüksekliği: switch gövdesinin üstü, tablanın üst kenarıyla aynı hizada.",
    "• Pili sağ duvara tam yasla; switch'e bakan kenarına bir kat kapton bant çek."]), fontsize=7.4, va="top", linespacing=1.6)
fig.savefig(os.path.join(IMG_DIR, "lehim_sablonu_1e1.pdf")); fig.savefig(os.path.join(IMG_DIR, "lehim_sablonu_1e1.png"), dpi=150); plt.close()

for wid, a, b, col, pts in W:
    print(wid, a, "->", b, round(L_mm(pts)), "mm route")
