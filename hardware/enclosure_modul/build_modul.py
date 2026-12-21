"""Module-build (no custom PCB) enclosure for the Zinzino coaster.

Edits the team's original meshes (alt_kisim / plata / üst_kisim) with manifold booleans.
Frame = alt_kisim.STL: X 0..78.5, Z 0..78.5, Y up. Floor top Y=3, wall top Y=22.5.
Z=0 face is the FRONT (cap text), Z=78.5 the BACK (USB-C + power switch).
X=78.5 wall carries button + LED (it is the LEFT side seen from the front).
Cap frame = base frame + (0.75, 0.2, 0.75).
"""
import sys, json
import os
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
STL_DIR = os.path.join(REPO, "final", "3d_baski")
IMG_DIR = os.path.join(REPO, "final", "gorseller")
LAYOUT = os.path.join(HERE, "layout.json")
import numpy as np, trimesh
from shapely.geometry import Polygon, box as sbox, Point
from shapely.ops import unary_union

ROOT = REPO + os.sep
ENG = "manifold"

def prism(poly_xz, y0, y1):
    """Extrude a shapely polygon in the (X, Z) plane between heights y0..y1 (Y up)."""
    m = trimesh.creation.extrude_polygon(poly_xz, height=y1 - y0)
    # (px, py, h) -> (X=px, Y=y0+h, Z=py)
    T = np.array([[1, 0, 0, 0], [0, 0, 1, y0], [0, 1, 0, 0], [0, 0, 0, 1]], float)
    m.apply_transform(T)
    if m.volume < 0:
        m.invert()
    return m

def bx(x0, x1, y0, y1, z0, z1):
    return prism(sbox(x0, z0, x1, z1), y0, y1)

def cyl_y(cx, cz, d, y0, y1, n=64):
    return prism(Point(cx, cz).buffer(d / 2, resolution=n // 4), y0, y1)

def cyl_x(cy, cz, d, x0, x1, n=64):
    c = trimesh.creation.cylinder(radius=d / 2, height=x1 - x0, sections=n)
    c.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
    c.apply_translation([(x0 + x1) / 2, cy, cz])
    return c

def rrect_z(cx, cy, w, h, r, z0, z1):
    """Rounded rectangle in the X-Y plane (a wall cut-out), extruded along Z."""
    p = sbox(cx - w / 2 + r, cy - h / 2 + r, cx + w / 2 - r, cy + h / 2 - r).buffer(r, resolution=16)
    m = trimesh.creation.extrude_polygon(p, height=z1 - z0)
    m.apply_translation([0, 0, z0])
    return m

def section_polys(m, y):
    s = m.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
    return sorted([Polygon(e[:, [0, 2]]) for e in s.discrete], key=lambda p: p.area)

U = lambda *ms: trimesh.boolean.union(list(ms), engine=ENG)
D = lambda a, *bs: trimesh.boolean.difference([a] + list(bs), engine=ENG)
I = lambda a, b: trimesh.boolean.intersection([a, b], engine=ENG)

# ----------------------------------------------------------------------------- numbers
FLOOR = 3.0
WALL_TOP = 22.5
PLATE_T = 1.5
PLATE_TOP_REST = WALL_TOP           # plate is pushed by the springs against the cap ring
PLATE_BOT_REST = PLATE_TOP_REST - PLATE_T           # 21.0
BOSS_BOT_REST = PLATE_BOT_REST - 2.0                 # 19.0
TRAVEL = 2.0                                         # hard stop: plate bosses land on posts
POST_TOP = BOSS_BOT_REST - TRAVEL                    # 17.0
PUSHER_LEN = 5.0
PUSHER_BOT_REST = PLATE_BOT_REST - PUSHER_LEN        # 16.0
PUSHER_BOT_MIN = PUSHER_BOT_REST - TRAVEL            # 14.0
PUSHER_D = 14.0
CENTER = 39.25
SPRING_POSTS = [(7.355, 7.355), (71.145, 7.355), (7.355, 71.145), (71.145, 71.145)]

# component placement (base frame), documented in the layout drawing
P = dict(
    battery=(1.8, 36.3, 13.0, 64.0),          # X0, X1, Z0, Z1   603450 (6x34x50)
    esp=(54.5, 77.0, 15.0, 33.0),             # SuperMini 22.5x18, USB-C toward -X
    tp4056=(41.5, 59.0, 49.0, 77.0),          # 17.5x28, USB-C into back wall
    ms_tab=(43.0, 45.5, 33.0, 46.0),          # microswitch mounting tab
    ms_body=(37.2, 43.0, 33.0, 45.8),         # where the switch body goes (drawing only)
    latch=(60.75, 66.75, 70.0, 77.0),         # IC-192B body behind the 6x6 hole
    led=(69.5, 77.0, 46.5, 51.5),             # 5 mm LED behind the Ø5.2 hole
    button=(73.5, 77.0, 58.5, 64.5),          # 6x6x5 tact behind the Ø7 hole
)

# ============================================================================= BASE
base = trimesh.load(ROOT + "alt_kisim.STL")
inner, outer = section_polys(base, 12.0)[0], section_polys(base, 12.0)[-1]

# 1. clear every old interior feature (battery brackets, posts, side-wall pockets)
base = D(base, prism(inner, FLOOR, WALL_TOP + 1))
# 2. 0.15 mm off the outside so the 0.7 mm cap sleeve slides on (was 0.05 mm per side)
base = I(base, prism(outer.buffer(-0.15, resolution=32), -1, WALL_TOP + 1))
# 3. USB-C (TP4056) opening big enough for the cable's overmold: 13 x 7.5 R2
USB_BASE = (50.25, 7.6)
base = D(base, rrect_z(USB_BASE[0], USB_BASE[1], 13.0, 7.5, 2.0, 75.5, 80.0))

adds = []
# 4. spring posts: Ø5 seat (as before) + Ø4.4 guide that is also the travel stop
for (x, z) in SPRING_POSTS:
    adds.append(cyl_y(x, z, 5.0, FLOOR - 0.5, 5.0))
    adds.append(cyl_y(x, z, 4.4, 4.9, POST_TOP))
# 5. microswitch tab with two vertical M2 slots (6.5 mm pitch) + stiffening rib
x0, x1, z0, z1 = P["ms_tab"]
tab = bx(x0, x1, FLOOR - 0.5, 13.0, z0, z1)
zc = (z0 + z1) / 2
for zs in (zc - 3.25, zc + 3.25):
    slot = unary_union([sbox(zs - 1.15, 6.0, zs + 1.15, 11.5), Point(zs, 6.0).buffer(1.15), Point(zs, 11.5).buffer(1.15)])
    m = trimesh.creation.extrude_polygon(slot, height=6)  # in (Z, Y) plane -> rotate
    m.apply_transform(np.array([[0, 0, 1, x0 - 1], [0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1]], float))
    if m.volume < 0: m.invert()
    tab = D(tab, m)
adds.append(tab)
adds.append(bx(x1 - 0.1, x1 + 3.0, FLOOR - 0.5, 8.0, zc - 1.0, zc + 1.0))   # rib on the nut side
# 6. ESP32-C3 SuperMini: antenna end against the wall, two side guides at that end
ex0, ex1, ez0, ez1 = P["esp"]
adds.append(bx(74.0, 77.2, FLOOR - 0.5, 5.5, ez0 - 1.2, ez0 - 0.2))
adds.append(bx(74.0, 77.2, FLOOR - 0.5, 5.5, ez1 + 0.2, ez1 + 1.2))
# 7. TP4056: two 2 mm rails under the long edges (air gap under the charger IC)
tx0, tx1, tz0, tz1 = P["tp4056"]
adds.append(bx(tx0 + 0.2, tx0 + 1.7, FLOOR - 0.5, 5.0, tz0 + 1.0, 76.8))
adds.append(bx(tx1 - 1.7, tx1 - 0.2, FLOOR - 0.5, 5.0, tz0 + 1.0, 76.8))
# 8. latching power switch: ledge that centres a 5.8 mm body on the 6x6 hole + side wall
adds.append(bx(60.9, 66.6, FLOOR - 0.5, 4.1, 70.0, 77.2))
adds.append(bx(59.4, 60.6, FLOOR - 0.5, 10.0, 70.0, 77.2))
# 9. 5 mm LED: saddle + two cheeks (LED axis Y 7.2, Z 49.0)
adds.append(bx(70.5, 77.2, FLOOR - 0.5, 4.6, 46.6, 51.4))
adds.append(bx(71.0, 77.2, FLOOR - 0.5, 7.5, 45.3, 46.5))
adds.append(bx(71.0, 77.2, FLOOR - 0.5, 7.5, 51.5, 52.7))
# 10. 6x6x5 tact button: ledge under the body + backer between the legs
adds.append(bx(73.4, 77.2, FLOOR - 0.5, 4.1, 58.7, 64.3))
adds.append(bx(69.8, 73.2, FLOOR - 0.5, 10.2, 59.6, 63.4))
# 11. cable guides: wall channel from ESP to LED/button, divider beside the TP4056
adds.append(bx(73.0, 74.2, FLOOR - 0.5, 6.5, 36.0, 43.0))
adds.append(bx(64.6, 65.8, FLOOR - 0.5, 6.5, 52.0, 60.0))
# 12. battery corner guides (left wall is the 4th side; leads leave at the back end)
bx0, bx1, bz0, bz1 = P["battery"]
adds += [
    bx(bx1 + 0.3, bx1 + 1.5, FLOOR - 0.5, 6.0, bz0 - 1.2, bz0 + 6.0),
    bx(bx1 - 6.0, bx1 + 1.5, FLOOR - 0.5, 6.0, bz0 - 1.5, bz0 - 0.3),
    bx(bx1 + 0.3, bx1 + 1.5, FLOOR - 0.5, 6.0, bz1 - 6.0, bz1 + 1.2),
    bx(1.0, 8.0, FLOOR - 0.5, 6.0, bz0 - 1.5, bz0 - 0.3),
    bx(1.0, 8.0, FLOOR - 0.5, 6.0, bz1 + 0.3, bz1 + 1.5),
]
base = U(base, *adds)

# ============================================================================= PLATE
plate = trimesh.load(ROOT + "plata.STL")          # plate frame: X/Z 0..75.5, flat face Y=0
pin = section_polys(plate, 0.75)[-1]
plate = I(plate, prism(pin.buffer(-0.45, resolution=32), -1, 5))   # 75.5 -> 74.6
pc = 75.5 / 2
plate = U(plate, cyl_y(pc, pc, PUSHER_D, PLATE_T - 0.2, PLATE_T + PUSHER_LEN, n=96))

# ============================================================================= CAP
cap = trimesh.load(ROOT + "üst_kisim.STL")
CO = np.array([0.75, 0.2, 0.75])
cap = D(cap, rrect_z(USB_BASE[0] + CO[0], USB_BASE[1] + CO[1], 13.0, 7.5, 2.0, 78.0, 81.0))
cap = D(cap, cyl_x(7.2 + CO[1], 49.0 + CO[2], 3.2, 78.0, 81.5))

for name, m in [("alt_kisim_modul", base), ("plaka_modul", plate), ("ust_kisim_modul", cap)]:
    print(name, "watertight", m.is_watertight, "vol", round(m.volume, 1), "bounds", np.round(m.bounds, 2).tolist())
    m.export(os.path.join(STL_DIR, f"{name}.stl"))

json.dump(dict(P=P, POST_TOP=POST_TOP, PUSHER_BOT_REST=PUSHER_BOT_REST, PUSHER_BOT_MIN=PUSHER_BOT_MIN,
               USB_BASE=USB_BASE, SPRING_POSTS=SPRING_POSTS), open(LAYOUT, "w"), indent=1)
