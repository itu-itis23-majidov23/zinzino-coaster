import sys, json, numpy as np, trimesh, matplotlib
import os
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
STL_DIR = os.path.join(REPO, "final", "3d_baski")
IMG_DIR = os.path.join(REPO, "final", "gorseller")
LAYOUT = os.path.join(HERE, "layout.json")
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from shapely.geometry import Polygon

base = trimesh.load(os.path.join(STL_DIR, "alt_kisim_modul.stl"))
plate = trimesh.load(os.path.join(STL_DIR, "plaka_modul.stl"))
cap = trimesh.load(os.path.join(STL_DIR, "ust_kisim_modul.stl"))
L = json.load(open(LAYOUT))

def plate_at(travel):
    m = plate.copy()
    m.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
    m.apply_translation([1.5, 22.5 - travel, 77.0])
    return m
cap_a = cap.copy(); cap_a.apply_translation([-0.75, -0.2, -0.75])
p0, p2 = plate_at(0.0), plate_at(2.0)
print("plate@rest bounds", np.round(p0.bounds, 2).tolist())

# collision checks (volume of intersection)
def inter(a, b):
    try:
        r = trimesh.boolean.intersection([a, b], engine="manifold")
        return round(r.volume, 3) if r.volume > 0 else 0.0
    except Exception as e:
        return str(e)
print("base∩plate@rest", inter(base, p0))
print("base∩plate@2.0 ", inter(base, p2))
print("base∩plate@2.05", inter(base, plate_at(2.05)), "(should be >0: posts stop the plate)")
print("base∩cap       ", inter(base, cap_a))
print("plate@rest∩cap ", inter(p0, cap_a))

def draw(ax, m, axis, h, color, lw=0.8, flipx=False):
    n = [0, 0, 0]; n[axis] = 1; o = [0, 0, 0]; o[axis] = h
    s = m.section(plane_origin=o, plane_normal=n)
    if s is None: return
    oth = {0: [2, 1], 1: [0, 2], 2: [0, 1]}[axis]   # (horizontal, vertical)
    for e in s.discrete:
        ax.plot(e[:, oth[0]], e[:, oth[1]], "-", color=color, lw=lw)

# --- 1. cross-section through the centre, X-Y (cut at Z = 39.25) and Z-Y (cut at X = 39.25)
fig, axs = plt.subplots(2, 2, figsize=(22, 11))
for row, (t, title) in enumerate([(0.0, "plaka serbest"), (2.0, "plaka dayamada (2,0 mm)")]):
    pm = plate_at(t)
    for col, (axis, h, lab) in enumerate([(2, 39.25, "kesit Z=39,25 (yatay: X)"), (0, 39.25, "kesit X=39,25 (yatay: Z)")]):
        ax = axs[row, col]
        draw(ax, base, axis, h, "k"); draw(ax, pm, axis, h, "tab:blue"); draw(ax, cap_a, axis, h, "tab:gray")
        ax.set_aspect("equal"); ax.grid(True, lw=0.3); ax.set_title(f"{title} — {lab}")
        ax.axhline(L["PUSHER_BOT_REST"] - t, color="tab:red", lw=0.5, ls="--")
        ax.set_ylim(-1, 26)
        # microswitch mock (body 5.8 x 12.8 x 6.5, bottom at 7.0, lever tip ~ 16.0)
        if axis == 2:
            ax.add_patch(Rectangle((37.2, 7.0), 5.8, 6.5, fc="orange", alpha=0.4))
        else:
            ax.add_patch(Rectangle((33.0, 7.0), 12.8, 6.5, fc="orange", alpha=0.4))
            ax.plot([34, 44.5], [13.5, 16.0], color="orange", lw=2)
plt.tight_layout(); plt.savefig(os.path.join(IMG_DIR, "kontrol_kesit_merkez.png"), dpi=65); plt.close()

# --- 2. plan views of the base, TRUE top view (front at bottom, X=78.5 wall on the left)
fig, axs = plt.subplots(1, 3, figsize=(27, 9.5))
for ax, h in zip(axs, [4.5, 8.0, 12.5]):
    draw(ax, base, 1, h, "k")
    ax.set_aspect("equal"); ax.set_xlim(80, -1.5); ax.set_ylim(-1.5, 80); ax.grid(True, lw=0.3)
    ax.set_title(f"taban Y={h} (üstten bakış, ön aşağıda)")
    for k, (x0, x1, z0, z1) in L["P"].items():
        ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, fill=False, ec="tab:red", lw=0.6, ls="--"))
        ax.text((x0 + x1) / 2, (z0 + z1) / 2, k, ha="center", va="center", fontsize=8, color="tab:red")
    ax.add_patch(plt.Circle((39.25, 39.25), 7, fill=False, ec="tab:blue", ls=":"))
plt.tight_layout(); plt.savefig(os.path.join(IMG_DIR, "kontrol_taban_plan.png"), dpi=60); plt.close()

# --- 3. wall elevations: base (black) + cap (gray) holes line up
fig, axs = plt.subplots(2, 1, figsize=(18, 10))
draw(axs[0], base, 2, 77.9, "k"); draw(axs[0], cap_a, 2, 78.6, "tab:gray")
axs[0].set_title("arka duvar (USB-C şarj + güç anahtarı), dışarıdan bakış"); axs[0].set_xlim(80, -1)
draw(axs[1], base, 0, 77.9, "k"); draw(axs[1], cap_a, 0, 78.6, "tab:gray")
axs[1].set_title("buton/LED duvarı (X=78,5), kesit; yatay Z, dikey Y")
for a in axs: a.set_aspect("equal"); a.grid(True, lw=0.3)
plt.tight_layout(); plt.savefig(os.path.join(IMG_DIR, "kontrol_duvar_delikleri.png"), dpi=65); plt.close()

