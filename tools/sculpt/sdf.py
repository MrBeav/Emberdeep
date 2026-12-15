"""Tiny SDF sculptor: smooth-blended primitives -> marching cubes -> quantised base64 mesh for the game."""
import numpy as np, base64, json
from skimage.measure import marching_cubes

def ell(p, c, r):
    q = (p - c) / r
    k0 = np.linalg.norm(q, axis=-1); k1 = np.linalg.norm(q / r, axis=-1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)
def cap(p, a, b, r, r2=None):
    pa = p - a; ba = np.array(b) - np.array(a)
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    rr = r if r2 is None else r + (r2 - r) * h
    return np.linalg.norm(pa - h[..., None] * ba, axis=-1) - rr
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)

def vnoise(p, f, seed=0):
    rng = np.random.default_rng(seed); g = rng.random((32, 32, 32))
    q = p * f; i = np.floor(q).astype(int); t = q - i; t = t * t * (3 - 2 * t)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (t[..., 0] if dx else 1 - t[..., 0]) * (t[..., 1] if dy else 1 - t[..., 1]) * (t[..., 2] if dz else 1 - t[..., 2])
                out = out + w * g[(i[..., 0] + dx) % 32, (i[..., 1] + dy) % 32, (i[..., 2] + dz) % 32]
    return out

def build(parts, k, bounds, res, colour, detail=None):
    """parts: list of (label, fn(p)->d). Returns dict of encoded mesh."""
    (x0, y0, z0), (x1, y1, z1) = bounds
    nx = int((x1 - x0) / res) + 1; ny = int((y1 - y0) / res) + 1; nz = int((z1 - z0) / res) + 1
    xs = np.linspace(x0, x1, nx); ys = np.linspace(y0, y1, ny); zs = np.linspace(z0, z1, nz)
    P = np.stack(np.meshgrid(xs, ys, zs, indexing="ij"), -1)
    def field(p):
        d = None
        for _, fn in parts:
            di = fn(p); d = di if d is None else smin(d, di, k)
        if detail is not None: d = d + detail(p)
        return d
    D = field(P)
    verts, faces, _, _ = marching_cubes(D, 0.0, spacing=(xs[1] - xs[0], ys[1] - ys[0], zs[1] - zs[0]))
    verts = verts + np.array([x0, y0, z0])
    e = 1e-3; grads = []
    for ax in range(3):
        o = np.zeros(3); o[ax] = e
        grads.append(field(verts + o) - field(verts - o))
    nrm = np.stack(grads, -1); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True) + 1e-9
    # label = nearest part
    ds = np.stack([fn(verts) for _, fn in parts], -1); lab = ds.argmin(-1)
    cols = colour(verts, nrm, np.array([parts[i][0] for i in lab]))
    faces = faces[:, ::-1]
    return encode(verts, nrm, cols, faces)

def encode(v, n, c, f):
    lo = v.min(0); hi = v.max(0); sc = np.maximum(hi - lo, 1e-6)
    qv = np.round((v - lo) / sc * 65535).astype(np.uint16)
    qn = np.round(n * 127).astype(np.int8)
    qc = np.round(np.clip(c, 0, 1) * 255).astype(np.uint8)
    qf = f.astype(np.uint16 if len(v) < 65536 else np.uint32)
    b = lambda a: base64.b64encode(a.tobytes()).decode()
    return {"lo": [round(float(x), 5) for x in lo], "sc": [round(float(x), 5) for x in sc], "v": b(qv), "n": b(qn), "c": b(qc), "f": b(qf), "i32": int(len(v) >= 65536), "tris": int(len(f))}
