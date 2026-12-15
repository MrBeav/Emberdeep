import numpy as np, json
from sdf import ell, cap, smin, vnoise, build
A = np.array
def mirror(fn): return lambda p: np.minimum(fn(p), fn(p * A([-1, 1, 1])))
body = [
 ("fur",  lambda p: ell(p, A([0, .22, -.03]), A([.165, .14, .2]))),
 ("fur",  lambda p: ell(p, A([0, .27, -.07]), A([.14, .115, .15]))),
 ("belly",lambda p: ell(p, A([0, .17, .06]), A([.125, .095, .12]))),
 ("fur",  lambda p: ell(p, A([0, .34, .15]), A([.125, .115, .125]))),
 ("snout",lambda p: ell(p, A([0, .305, .26]), A([.068, .058, .085]))),
 ("snout",mirror(lambda p: ell(p, A([.068, .295, .215]), A([.05, .045, .05])))),
 ("nose", lambda p: ell(p, A([0, .325, .34]), A([.032, .026, .024]))),
 ("brow", mirror(lambda p: ell(p, A([.058, .402, .235]), A([.052, .019, .032])))),
 ("ear",  mirror(lambda p: ell(p, A([.135, .455, .11]), A([.07, .095, .022])))),
 ("fur",  lambda p: ell(p, A([0, .36, .04]), A([.08, .08, .08]))),
]
def colour(v, n, lab):
    base = {"fur": (.6, .45, .55), "belly": (.8, .66, .7), "snout": (.78, .62, .66), "nose": (1, .62, .68), "brow": (.32, .22, .28), "ear": (.6, .45, .55)}
    c = np.array([base[l] for l in lab], dtype=float)
    fur = (lab == "fur") | (lab == "ear")
    nz = vnoise(v, 38, 1) * 0.6 + vnoise(v, 90, 2) * 0.4
    c *= (0.78 + 0.4 * nz)[:, None]
    back = fur & (n[:, 1] > 0.35)
    c[back] *= 0.8
    stripe = fur & (np.sin(v[:, 2] * 70 + vnoise(v, 12, 3) * 4) > 0.55) & (v[:, 1] > 0.26)
    c[stripe] *= 0.82
    inner = (lab == "ear") & (n[:, 2] > 0.4)
    c[inner] = np.array([.85, .5, .55]) * (0.9 + 0.2 * nz[inner, None])
    ao = np.clip(0.55 + v[:, 1] * 1.6, 0.6, 1.0)
    return np.clip(c * ao[:, None] * 1.35, 0, 1)
detail = lambda p: (vnoise(p, 70, 5) - 0.5) * 0.004
out = {"body": build(body, 0.045, ((-.26, .03, -.3), (.26, .58, .4)), 0.0105, colour, detail)}
def limb_colour(tone, paw):
    def f(v, n, lab):
        c = np.array([paw if l == "paw" else tone for l in lab], dtype=float)
        c *= (0.82 + 0.3 * vnoise(v, 50, 7))[:, None]; return np.clip(c * 1.3, 0, 1)
    return f
fur = (.52, .38, .47); pink = (.95, .62, .66)
arm = [("fur", lambda p: ell(p, A([0, -.01, 0]), A([.05, .07, .055]))), ("fur", lambda p: cap(p, A([0, -.03, 0]), A([0, -.12, .03]), .032, .026)), ("paw", lambda p: ell(p, A([0, -.14, .05]), A([.045, .022, .06])))]
leg = [("fur", lambda p: ell(p, A([0, 0, 0]), A([.06, .075, .07]))), ("fur", lambda p: cap(p, A([0, -.03, -.01]), A([0, -.12, -.03]), .03, .024)), ("paw", lambda p: ell(p, A([0, -.14, .01]), A([.038, .02, .055])))]
out["arm"] = build(arm, 0.03, ((-.08, -.18, -.08), (.08, .07, .13)), 0.009, limb_colour(fur, pink))
out["leg"] = build(leg, 0.03, ((-.08, -.18, -.1), (.08, .08, .1)), 0.009, limb_colour(fur, (.3, .21, .27)))
json.dump(out, open("scuttler.json", "w"))
print({k: v["tris"] for k, v in out.items()}, sum(len(v["v"]) + len(v["n"]) + len(v["c"]) + len(v["f"]) for v in out.values()) // 1024, "KB")
