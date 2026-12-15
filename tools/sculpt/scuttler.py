"""Scuttler: a small raccoon-like digger standing upright."""
import numpy as np, json
from sdf import ell, cap, vnoise, build
A = np.array
def mirror(fn): return lambda p: np.minimum(fn(p), fn(p * A([-1, 1, 1])))
body = [
 ("belly", lambda p: ell(p, A([0, .165, 0]), A([.098, .095, .085]))),
 ("fur",   lambda p: ell(p, A([0, .265, -.012]), A([.09, .1, .078]))),
 ("belly", lambda p: ell(p, A([0, .26, .03]), A([.066, .072, .05]))),
 ("fur",   lambda p: ell(p, A([0, .335, -.005]), A([.06, .045, .055]))),
 ("fur",   lambda p: ell(p, A([0, .405, .012]), A([.088, .082, .082]))),
 ("cheek", mirror(lambda p: ell(p, A([.062, .382, .026]), A([.05, .042, .048])))),
 ("muzzle",lambda p: ell(p, A([0, .382, .078]), A([.04, .034, .05]))),
 ("nose",  lambda p: ell(p, A([0, .392, .126]), A([.018, .015, .014]))),
 ("ear",   mirror(lambda p: ell(p, A([.06, .485, -.005]), A([.033, .046, .017])))),
]
def colour(v, n, lab):
    base = {"fur": (.44, .42, .41), "belly": (.62, .59, .56), "cheek": (.82, .8, .76), "muzzle": (.84, .82, .78), "nose": (.1, .09, .09), "ear": (.5, .48, .47)}
    c = np.array([base[l] for l in lab], dtype=float)
    nz = vnoise(v, 40, 1) * 0.6 + vnoise(v, 95, 2) * 0.4
    furry = (lab == "fur") | (lab == "ear") | (lab == "belly")
    c[furry] *= (0.8 + 0.35 * nz[furry])[:, None]
    head = (v[:, 1] > .35)
    mask = head & (v[:, 2] > .035) & (v[:, 1] > .39) & (v[:, 1] < .436) & (np.abs(v[:, 0]) > .012) & (np.abs(v[:, 0]) < .088) & (lab != "nose")
    c[mask] = (.13, .11, .11)
    brow = head & (v[:, 2] > .03) & (v[:, 1] >= .436) & (v[:, 1] < .452) & (np.abs(v[:, 0]) < .075)
    c[brow] = (.8, .78, .74)
    stripe = (lab == "fur") & head & (np.abs(v[:, 0]) < .012) & (v[:, 2] > .02) & (v[:, 1] > .42)
    c[stripe] = (.2, .18, .18)
    rim = (lab == "ear") & (v[:, 1] > .51)
    c[rim] = (.9, .88, .85)
    inner = (lab == "ear") & (n[:, 2] > .5) & ~rim
    c[inner] = (.22, .18, .18)
    back = (lab == "fur") & (n[:, 2] < -0.3) & (v[:, 1] < .33)
    c[back] *= 0.82
    return np.clip(c, 0, 1)
detail = lambda p: (vnoise(p, 80, 5) - 0.5) * 0.003
out = {"body": build(body, 0.035, ((-.17, .05, -.12), (.17, .56, .16)), 0.0072, colour, detail)}
def lc(tone, paw):
    def f(v, n, lab):
        c = np.array([paw if l == "paw" else tone for l in lab], dtype=float)
        c *= (0.84 + 0.3 * vnoise(v, 55, 7))[:, None]; return np.clip(c, 0, 1)
    return f
grey = (.42, .4, .39); dark = (.2, .18, .18)
arm = [("fur", lambda p: cap(p, A([0, 0, 0]), A([0, -.075, .03]), .026, .022)), ("fur", lambda p: cap(p, A([0, -.075, .03]), A([0, -.12, .085]), .022, .019)), ("paw", lambda p: ell(p, A([0, -.128, .1]), A([.026, .024, .026])))]
leg = [("fur", lambda p: ell(p, A([0, 0, .005]), A([.042, .05, .045]))), ("fur", lambda p: cap(p, A([0, -.03, 0]), A([0, -.09, -.005]), .028, .022)), ("paw", lambda p: ell(p, A([0, -.1, .02]), A([.028, .016, .045])))]
out["arm"] = build(arm, 0.02, ((-.05, -.17, -.04), (.05, .04, .14)), 0.0055, lc(grey, dark))
out["leg"] = build(leg, 0.025, ((-.06, -.13, -.06), (.06, .06, .08)), 0.0055, lc(grey, dark))
def tail_parts():
    pts = []; 
    for i in range(9):
        t = i / 8.0
        pts.append(("tail", (lambda c, r: (lambda p: ell(p, c, A([r, r, r * 1.15]))))(A([0, .02 - .06 * np.sin(t * 2.4) + .08 * t * t, -.03 - .2 * t]), .045 - .012 * t)))
    return pts
def tail_col(v, n, lab):
    ring = np.sin(-v[:, 2] * 52) > 0.15
    c = np.where(ring[:, None], np.array([.18, .16, .16]), np.array([.5, .48, .46]))
    c = c * (0.85 + 0.3 * vnoise(v, 60, 9))[:, None]
    tip = v[:, 2] < -.21; c[tip] = (.14, .12, .12)
    return np.clip(c, 0, 1)
out["tail"] = build(tail_parts(), 0.03, ((-.07, -.08, -.3), (.07, .12, .03)), 0.0065, tail_col)
json.dump(out, open("../../assets/models/sculpt/scuttler.json", "w"))
print({k: v["tris"] for k, v in out.items()}, sum(len(v["v"]) + len(v["n"]) + len(v["c"]) + len(v["f"]) for v in out.values()) // 1024, "KB")
