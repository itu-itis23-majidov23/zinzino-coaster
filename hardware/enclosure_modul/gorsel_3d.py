import sys, numpy as np, trimesh
import os
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
STL_DIR = os.path.join(REPO, "final", "3d_baski")
IMG_DIR = os.path.join(REPO, "final", "gorseller")
LAYOUT = os.path.join(HERE, "layout.json")
sys.path.insert(0, HERE)
from render import render
base = trimesh.load(os.path.join(STL_DIR, "alt_kisim_modul.stl"))
plate = trimesh.load(os.path.join(STL_DIR, "plaka_modul.stl"))
cap = trimesh.load(os.path.join(STL_DIR, "ust_kisim_modul.stl"))
c = np.array([39.25, 10, 39.25])
# view from above-front-left so the X=78.5 (button/LED) wall and the back wall interior are visible
img = render([(base, (225, 225, 215))], eye=c + np.array([-60, 140, -95]) * 1.0, target=c, size=1000)
img.save(os.path.join(IMG_DIR, "3d_taban.png"))
pc = np.array([37.75, 2, 37.75])
img = render([(plate, (190, 210, 235))], eye=pc + np.array([60, 110, 90]), target=pc, size=800)
img.save(os.path.join(IMG_DIR, "3d_plaka_alt_yuz.png"))
cc = np.array([40, 12, 40])
img = render([(cap, (200, 200, 200))], eye=cc + np.array([80, 70, 140]), target=cc, size=900)
img.save(os.path.join(IMG_DIR, "3d_kapak_arka.png"))
