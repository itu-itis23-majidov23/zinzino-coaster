"""Tiny numpy z-buffer renderer (flat shading) for STL previews."""
import numpy as np, trimesh
from PIL import Image

def look(eye, target, up=(0, 1, 0)):
    f = np.array(target, float) - eye; f /= np.linalg.norm(f)
    r = np.cross(f, up); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return r, u, f

def render(meshes, eye, target, size=900, scale=None, bg=(255, 255, 255)):
    """meshes: list of (trimesh, rgb). Orthographic projection."""
    eye = np.array(eye, float)
    r, u, f = look(eye, target)
    allv = np.vstack([m.vertices for m, _ in meshes])
    P = np.c_[(allv - eye) @ r, (allv - eye) @ u]
    lo, hi = P.min(0), P.max(0)
    span = (hi - lo).max() * 1.08
    c = (lo + hi) / 2
    s = size / span if scale is None else scale
    zbuf = np.full((size, size), np.inf)
    img = np.zeros((size, size, 3)); img[:] = bg
    light = -f * 0.55 + u * 0.6 + r * 0.35; light /= np.linalg.norm(light)
    for m, rgb in meshes:
        V = m.vertices
        X = ((V - eye) @ r - c[0]) * s + size / 2
        Y = size / 2 - ((V - eye) @ u - c[1]) * s
        Z = (V - eye) @ f
        N = m.face_normals
        shade = 0.30 + 0.70 * np.clip(N @ light, 0, 1)
        facing = (N @ f) < 0
        for fi in np.nonzero(facing)[0]:
            a, b, cc = m.faces[fi]
            xs = np.array([X[a], X[b], X[cc]]); ys = np.array([Y[a], Y[b], Y[cc]]); zs = np.array([Z[a], Z[b], Z[cc]])
            x0, x1 = int(max(np.floor(xs.min()), 0)), int(min(np.ceil(xs.max()), size - 1))
            y0, y1 = int(max(np.floor(ys.min()), 0)), int(min(np.ceil(ys.max()), size - 1))
            if x1 < x0 or y1 < y0: continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
            if abs(d) < 1e-12: continue
            w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
            w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
            w2 = 1 - w0 - w1
            inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not inside.any(): continue
            zz = w0 * zs[0] + w1 * zs[1] + w2 * zs[2]
            sub = zbuf[y0:y1 + 1, x0:x1 + 1]
            upd = inside & (zz < sub)
            sub[upd] = zz[upd]
            img[y0:y1 + 1, x0:x1 + 1][upd] = np.array(rgb) * shade[fi]
    # simple edge darkening from depth discontinuities
    zb = np.where(np.isinf(zbuf), np.nan, zbuf)
    gy_, gx_ = np.gradient(np.nan_to_num(zb, nan=np.nanmax(zb) + 50))
    edge = np.hypot(gx_, gy_) > 0.8
    img[edge] *= 0.35
    return Image.fromarray(img.clip(0, 255).astype(np.uint8))
