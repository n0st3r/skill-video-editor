"""Estilo Air-Back: objetos 3D flutuando atrás da pessoa, com luz no rosto, sombra na parede e texto atrás da cabeça.
python estilos.py still  pasta air-back roteiro.json saida.jpg [t1,t2,...]
python estilos.py render pasta air-back roteiro.json saida.mp4 [processos]
Lê cfr.mp4, words.json, audio.wav, track.json (rastrear.py) e alpha.mkv (recortar.py). Formato: referencias/estilos.md"""
import sys, os, json, math, re, shutil, tempfile, subprocess as sp
from functools import lru_cache
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import gaussian_filter1d
import estilos as E, objetos3d as O

W, H, FPS = E.W, E.H, E.FPS
BRANCO, AMARELO, TINTA = (255, 255, 255), (255, 214, 10), (16, 12, 14)
# y e escala (px por unidade) no quadro de 1080x1920, cor da luz (RGB linear), força, brilho e som de cada objeto
OBJ = dict(balao=(400, 172, (.85, .92, 1.), .55, .4, "bolhas"), claquete=(455, 150, (.8, .9, 1.), .35, .4, None), raio=(400, 205, (1., .62, .10), 1.5, .75, "choque"),
           engrenagens=(430, 190, (.42, .66, 1.), .38, 1.1, "dentes"), play=(430, 165, (1., .14, .12), .95, .6, "sino"), estrela=(420, 180, (1., .66, .2), .8, .7, "brilho"),
           ampulheta=(430, 180, (1., .52, .12), 1.05, .7, "relogio"))
cl, io = E.cl, lambda x: E.io(E.cl(x))
pulo = lambda x: E.mola(cl(x))
env = lambda t, a, b, i, o: io((t - a) / i) * io((b - t) / o)
lim = lambda x: np.clip(x, 0, 1)
borra = lambda m, s: cv2.GaussianBlur(m, (0, 0), s)
mini = lambda m: cv2.resize(m, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
cheio = lambda m: cv2.resize(m, (W, H))
RUIDO = np.random.default_rng(2).normal(0, 1, (4096, 2))
r_ = np.random.default_rng(3); PART = [(r_.uniform(0, 6.28), r_.uniform(500, 1500), r_.uniform(3, 8), r_.uniform(.4, .9)) for _ in range(50)]
RISCO = np.random.default_rng(5).uniform((0, .6, .5), (6.283, 1.3, 1), (16, 3))


# ---------- texto e colagem ----------
@lru_cache(64)
def fonte(z): return ImageFont.truetype(f"{E.DIR}/models/Anton.ttf", int(z))


def sombra(im, s, dy, k):
    a = np.asarray(im, np.float32) / 255; q = np.roll(borra(a[..., 3], s), dy, 0) * k; al = a[..., 3] + (1 - a[..., 3]) * q
    return np.dstack([a[..., :3] * a[..., 3:], al])                      # pré-multiplicado


@lru_cache(400)
def palavra(t, z, cor):
    f = fonte(z); l, _, r, _ = f.getbbox(t); p = 36; im = Image.new("RGBA", (r - l + 2 * p, int(z * 1.6) + 2 * p))
    ImageDraw.Draw(im).text((p - l, p), t, font=f, fill=cor + (255,), stroke_width=9, stroke_fill=TINTA + (255,)); return sombra(im, 9, 7, .7), r - l


def letreiro(t, w, h, cor):
    """texto grande que cabe em w x h; devolve (imagem, altura das letras)"""
    l, a, r, b = fonte(200).getbbox(t); z = 200 * min(w / (r - l), h / (b - a)); f = fonte(z); l, a, r, b = f.getbbox(t); p = 60
    im = Image.new("RGBA", (r - l + 2 * p, b - a + 2 * p)); ImageDraw.Draw(im).text((p - l, p - a), t, font=f, fill=cor + (255,)); return sombra(im, 20, 12, .6), b - a


def por(o, im, cx, cy, sc=1., al=1., rot=0.):
    """cola RGBA pré-multiplicado (0..1) com centro em cx,cy; o pode ter 3 ou 4 canais"""
    if al <= .01 or sc <= .01: return
    h, w = im.shape[:2]; r = math.hypot(w, h) * sc / 2 + 2 if rot else 0; hw, hh = (r, r) if rot else (w * sc / 2 + 2, h * sc / 2 + 2)
    x0, y0, x1, y1 = max(0, int(cx - hw)), max(0, int(cy - hh)), min(W, int(cx + hw) + 1), min(H, int(cy + hh) + 1)
    if x1 <= x0 or y1 <= y0: return
    M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, sc); M[0, 2] += cx - w / 2 - x0; M[1, 2] += cy - h / 2 - y0
    q = cv2.warpAffine(im, M, (x1 - x0, y1 - y0), flags=cv2.INTER_AREA if sc < .6 else cv2.INTER_LINEAR) * al; z = o[y0:y1, x0:x1]; z[:] = z * (1 - q[..., 3:]) + q[..., :o.shape[2]]


# ---------- roteiro ----------
def quando(v, apos=0., pad=None):
    """segundo do original ou palavra falada -> tempo de saída; procura a partir de 'apos'"""
    if v is None: return pad
    if isinstance(v, (int, float)): return E.saida_t(v)
    alvo = [E.norm(x) for x in v.split()]; N = [E.norm(p[0]) for p in E.PALO]
    for i in range(len(N)):
        if N[i:i + len(alvo)] == alvo and E.PALO[i][1] >= apos - .02: return E.PALO[i][1]
    raise SystemExit(f"'{v}' não foi falado depois de {apos:.2f} s (tempo de saída); use o segundo em número")


def carrega(d, rot):
    global OB, DE, ZO, GR, FACE, TR, w0, h0, S0, G
    for f, s in (("cfr.mp4", "preparar.py"), ("words.json", "transcrever.py"), ("track.json", "rastrear.py"), ("alpha.mkv", "recortar.py"), ("models/Anton.ttf", "modelos.py")):
        if not os.path.exists(f"{d}/{f}"): raise SystemExit(f"falta {d}/{f}: rode {s}")
    R = json.load(open(rot, encoding="utf8")); P = json.load(open(f"{d}/words.json", encoding="utf8")); a, b = R.get("ini", max(0, P[0][1] - .1)), R.get("fim", P[-1][2] + .6)
    c = cv2.VideoCapture(f"{d}/cfr.mp4"); w0, h0 = int(c.get(3)), int(c.get(4)); b = min(b, c.get(7) / c.get(5)); c.release()
    E.DIR, E.EST, E.ROT = d, "air-back", R; E.SEG = [[max(x, a), min(y, b)] for x, y in R.get("trechos") or (json.load(open(f"{d}/seg.json")) if R.get("cortar") else [[a, b]]) if y > a and x < b]
    E.PAL = [w for w in P if a - .1 <= w[1] and (w[1] + w[2]) / 2 < b]; E.PALO = [(w, E.saida_t(x), E.saida_t(y)) for w, x, y in E.PAL]; E.DUR = round(sum(y - x for x, y in E.SEG) * FPS) / FPS
    S0 = max(W / w0, H / h0); G = 240 * S0 / W                           # G: escala da malha de luz (240 colunas visíveis)
    # rosto suavizado por quadro de origem
    T_ = json.load(open(f"{d}/track.json")); TR = [np.array(f["f"], np.float32) if f["f"] else None for f in T_]; X = np.array([p[:, :2].mean(0) if p is not None else (np.nan,) * 2 for p in TR], float); ok = ~np.isnan(X[:, 0])
    if not ok.any(): raise SystemExit("nenhum rosto encontrado em track.json: o estilo air-back precisa de uma pessoa de frente")
    FACE = np.stack([gaussian_filter1d(np.interp(np.arange(len(X)), np.flatnonzero(ok), X[ok, k]), 8) for k in (0, 1)], 1)
    # texto atrás da pessoa
    DE = []; grandes = set()
    for q in R.get("destaques", []):
        L = [dict(texto=l) if isinstance(l, str) else l for l in q["linhas"]]; ap = quando(q.get("em"), 0, 0.); y = 70; I = []
        for i, l in enumerate(L):
            u = i == len(L) - 1; t0 = quando(l.get("em", l["texto"]), ap); ap = t0; im, h = letreiro(l["texto"].upper(), 940 if u else 560, 390 if u else 220, AMARELO if u else BRANCO); I.append((im, y + h / 2, t0, 1 if u else -1)); y += h + 30
            n = len(l["texto"].split()); k = next((k for k, p in enumerate(E.PALO) if abs(p[1] - t0) < .02), None)
            if k is not None: grandes |= set(range(k, k + n))
        t0 = I[0][2]; DE.append(dict(ini=t0 - .06, fim=quando(q.get("fim"), ap, min(E.DUR, ap + 1.)), linhas=I, base=y - 30, topo=y - 30 - h * .48, estrelas=q.get("estrelas", True)))
    # objetos
    OB = []; ap = 0.; L = R.get("objetos", [])
    for q in L:
        if q["tipo"] not in OBJ: raise SystemExit(f"objeto desconhecido: {q['tipo']}. Opções: {', '.join(OBJ)}")
        t0 = quando(q["em"], ap); ap = t0; OB.append(dict(q, ini=max(0, t0 - .06), dir=q.get("lado", "direita") != "esquerda"))
    for i, q in enumerate(OB):
        px = min([OB[i + 1]["ini"] + .02] if i + 1 < len(OB) else [E.DUR + 9]); px = min([px] + [e["ini"] - .05 for e in DE if e["ini"] > q["ini"]])
        q["fim"] = min(px, quando(q.get("fim"), q["ini"], q["ini"] + 2.2)); q["bate"] = quando(q.get("bate"), q["ini"], q["ini"] + .32) - q["ini"]
        if q["fim"] - q["ini"] < .35: raise SystemExit(f"objeto {i + 1} ({q['tipo']}) fica menos de 0,35 s na tela")
        y, u, cor, f, br, som = OBJ[q["tipo"]]; q.update(x=q.get("x", W * (.80 if q["dir"] else .20)), y=q.get("y", y), u=u * q.get("escala", 1), cor=np.array([(v / 255) ** 2.2 for v in E.hexa(q["luz"])] if q.get("luz") else cor, np.float32), forca=f * q.get("forca", 1), br=br, som=som)
    ZO = []; ap = 0.
    for q in R.get("zooms", []): ap = quando(q["em"], ap); ZO.append((ap, q.get("dura", .9), q.get("forca", .06)))
    # legendas: 'quebras' fixa os grupos; sem ela, divisão automática
    P = [p for i, p in enumerate(E.PALO) if i not in grandes]; GR = []
    if R.get("legenda", True):
        todas = E.PALO; E.PALO = P
        if R.get("quebras"):
            i = 0
            for q in R["quebras"]: n = len(q.split()); GR.append(P[i:i + n]); i += n
            if i != len(P) or any([E.norm(x) for x in q.split()] != [E.norm(p[0]) for p in g] for q, g in zip(R["quebras"], GR)): raise SystemExit("'quebras' deve conter todas as palavras faladas, na ordem, menos as dos destaques: " + " ".join(p[0] for p in P))
        else: GR = E.grupos(17)
        E.PALO = todas
    if TMP is None: globals()["RD"] = O.Render(f"{d}/models/Anton.ttf")


TMP = None
def objeto(i, tipo, t, dur, bate=O.BATE, texto="VÍDEO"):
    """quadro do objeto: do disco (render) ou desenhado na hora (still)"""
    if TMP is None: q = RD(tipo, t, dur, bate, texto)
    else: a = disco(i); q = a[min(len(a) - 1, max(0, int(t * FPS + .5)))]
    return q.astype(np.float32) / 255


@lru_cache(None)
def disco(i): return np.load(f"{TMP}/{i}.npy", mmap_mode="r")


def origem(T): s, _ = E.origem_t(T); return s, min(int(s * FPS + 1e-3), len(FACE) - 1)
def alfa(s): return E.quadro(f"{E.DIR}/alpha.mkv", s)[..., 0]


@lru_cache(None)
def cabeca(k):
    """topo do cabelo, em px de origem, suavizado durante o destaque k"""
    e = DE[k]; a, b = int(e["ini"] * FPS) - 1, int((e["fim"] + .3) * FPS) + 2; o = []
    for n in range(a, b):
        s, i = origem(cl(n / FPS, 0, E.DUR - .01)); x = int(FACE[i, 0]); m = (alfa(s)[:, max(0, x - w0 // 12):x + w0 // 12] > 128).mean(1) > .5
        p = TR[i]; o.append(int(m.argmax()) if m.any() else FACE[i, 1] - (np.ptp(p[:, 1]) * .8 if p is not None else h0 * .2))
    return a, gaussian_filter1d(np.array(o, float), 3)


# ---------- luz ----------
def luz(i, a, lx, ly):
    """luz do objeto em cada ponto: malha 3D do rosto, volume do corpo e parede (unidade = 1/480 da largura visível)"""
    gh, gw = a.shape; yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32) * 2; sb = lambda m, x, y, k: cv2.Sobel(m, -1, x, y, scale=k)
    z = borra(a, 14) * 75 + borra(a, 4) * 14; dx, dy = sb(z, 1, 0, .0625), sb(z, 0, 1, .0625)
    q = [(TR[k], w) for k, w in ((max(0, i - 1), .25), (i, .5), (min(len(TR) - 1, i + 1), .25)) if TR[k] is not None]
    if q:
        p = sum(f * w for f, w in q) / sum(w for _, w in q) * G; x0, y0 = np.maximum(np.floor(p[:, :2].min(0)).astype(int), 0); x1, y1 = np.minimum(np.ceil(p[:, :2].max(0)).astype(int), (gw, gh))
        if x1 - x0 > 8 and y1 - y0 > 8:
            f = -LinearNDInterpolator(p[:, :2], p[:, 2])(*np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))); ok = (~np.isnan(f)).astype(np.float32); f = np.where(ok > 0, f, 0).astype(np.float32)
            f = borra(f * ok, 2.8) / np.maximum(borra(ok, 2.8), 1e-3); w = borra(cv2.erode(ok, np.ones((5, 5))), 3)
            for D, g in ((dx, sb(f, 1, 0, .125)), (dy, sb(f, 0, 1, .125))): D[y0:y1, x0:x1] = D[y0:y1, x0:x1] * (1 - w) + np.clip(g, -1.2, 1.2) * w
    nz = 1 / np.sqrt(dx * dx + dy * dy + 1); vx, vy, vz = lx - xx, ly - yy, 75.; d = np.sqrt(vx * vx + vy * vy + vz * vz); lam = lim((-dx * nz * vx - dy * nz * vy + nz * vz) / d * .72 + .28)
    corpo = lam ** 1.3 * np.minimum((190 / d) ** 1.5, 1.5); parede = .42 * np.minimum((130 / np.sqrt(vx * vx + vy * vy + 4900)) ** 2, 1.6); return borra(corpo * lim(a * 1.5 - .5) + parede * (1 - a), 1.6)


def raios(u, cx, cy, n, k):
    """descargas elétricas fractais em volta do objeto"""
    l = np.zeros((H // 2, W // 2, 3), np.float32); r = np.random.default_rng(900 + n // 2)
    for _ in range(5):
        a = r.uniform(0, 6.283); L = r.uniform(230, 400); P = np.array([[cx + 60 * math.cos(a), cy + 90 * math.sin(a)], [cx + L * math.cos(a), cy + L * math.sin(a)]]); s = L * .2
        for _ in range(5): m = (P[1:] + P[:-1]) / 2 + r.normal(0, s, (len(P) - 1, 2)); q = np.empty((len(P) * 2 - 1, 2)); q[::2] = P; q[1::2] = m; P = q; s *= .5
        cv2.polylines(l, [(P * 4).astype(np.int32)], False, (1., .95, .75), 2, cv2.LINE_AA, 3)
    u += cheio(l + borra(l, 4) * np.array([2.4, 1.6, .4], np.float32) + borra(l, 16) * np.array([3.2, 1.8, .3], np.float32)) * k


# ---------- quadro ----------
def legendas(o, T):
    for i, g in enumerate(GR):
        a = g[0][1]; b = min(GR[i + 1][0][1] if i + 1 < len(GR) else 1e9, g[-1][2] + .6); D = next((e for e in DE if e["ini"] - .1 <= a < e["fim"]), None)
        b = min([b] + [e["ini"] + .06 for e in DE if e["ini"] > a])
        if not a - 1e-6 <= T < b: continue
        w_ = [re.sub(r"[.,;:]+$", "", p[0]).upper() for p in g]; z = 132
        while sum(fonte(z).getlength(w) for w in w_) + 30 * (len(g) - 1) > 900: z -= 4
        L = [palavra(w, z, BRANCO)[1] for w in w_]; X = W / 2 - (sum(L) + 30 * (len(g) - 1)) / 2; some = io((b - T) / .12) if i + 1 == len(GR) or GR[i + 1][0][1] > b + .05 else 1
        for k, (w, p, l) in enumerate(zip(w_, g, L)):
            if T >= p[1] - 1e-6: e = (T - p[1] + 1 / FPS) / .17; ativa = k + 1 == len(g) or T < g[k + 1][1]; por(o, palavra(w, z, AMARELO if ativa else BRANCO)[0], X + l / 2, (1430 if D else 1235) + 16 * (1 - cl(e)), max(.35, pulo(e)), cl(e * 2) * some)
            X += l + 30


def quadro(n):
    T = n / FPS; s0, i = origem(T); src = E.quadro(f"{E.DIR}/cfr.mp4", s0); x, y = FACE[i]; kd, D = max([(io((T - e["ini"]) / .22) * io((e["fim"] + .2 - T) / .28), j) for j, e in enumerate(DE)] or [(0, None)]); D = DE[D] if kd > 0 else None
    # câmera: a pessoa vai para o lado oposto ao objeto e desce quando há texto atrás
    q = {l: max([env(T, o["ini"] - .1, o["fim"] + .35, .3, .35) for o in OB if o["dir"] == l] + [min(1, io((T - a["ini"]) / .3)) for a, b in zip(OB, OB[1:]) if a["dir"] == b["dir"] == l and b["ini"] - a["fim"] < .6 and a["ini"] <= T <= b["ini"] + .3] or [0]) for l in (True, False)}
    p = max(q.values()); lado = q[True] >= q[False]; z = 1 + .03 * T / max(4, E.DUR) + .07 * p + sum(f * .7 * env(T, a, a + d, .2, .4) for a, d, f in ZO); tr = 0
    for h in [l[2] for e in DE for l in e["linhas"]] + [o["ini"] + o["bate"] for o in OB if o["tipo"] == "claquete"]:
        d = T - h
        if 0 <= d < .8: z += .035 * math.exp(-d / .2) * io(d / .05); tr += 8 * math.exp(-d / .1)
    s = S0 * z; bx = cl(W / 2 - x * S0, W - w0 * S0, 0) + x * S0 - x * s; by = cl(H * .38 - y * S0, H - h0 * S0, 0) + y * S0 - y * s; ox = float(cl(bx * (1 - p) + (W * (.36 if lado else .64) - x * s) * p + RUIDO[n % 4096, 0] * tr, W - w0 * s, 0)); oy = float(cl(by + RUIDO[n % 4096, 1] * tr, H - h0 * s, 0))
    if D: a0, tp = cabeca(DE.index(D)); oy += kd * max(0, D["topo"] - (tp[min(len(tp) - 1, max(0, n - a0))] * s + oy))
    M = np.float32([[s, 0, ox], [0, s, oy]]); vivos = []
    for j, o in enumerate(OB):
        t = T - o["ini"]
        if 0 <= t < o["fim"] - o["ini"]: f = io((o["fim"] - T) / .16); vivos.append((j, o, t, f, o["x"] + (260 if o["dir"] else -260) * (1 - f) ** 2, o["y"] + 9 * math.sin(t * 4.2), o["u"] * max(.05, pulo((t + .03) / .26)) * (.35 + .65 * f), cl(t / .06) * f))
    dim = max([v[7] for v in vivos] + [0]); f = src.astype(np.float32) / 255; a = alfa(s0) if vivos or D else None
    if vivos:                                                             # a luz multiplica os pixels reais, em espaço linear
        lin = f ** 2.2 * (1 - .22 * dim); ah = cv2.resize(a, (round(w0 * G), round(h0 * G)), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        for j, o, t, sai, px, py, u1, al in vivos:
            fk = o["forca"] * cl(t / .12) * sai
            if o["tipo"] == "raio": fk *= .72 + .28 * math.sin(n * 2.4) + .9 * math.exp(-t / .07)
            if o["tipo"] == "claquete" and t >= o["bate"]: fk += 2.2 * math.exp(-(t - o["bate"]) / .07)
            L = cv2.resize(luz(i, ah, (px - ox) / s * G * 2, (py - oy) / s * G * 2), (w0, h0)); c = lim(lin.max(2, keepdims=True) / .6); c = c * c * (3 - 2 * c)
            lin += (lin * 2.3 * (1 - .75 * c) + .004) * L[..., None] * o["cor"] * fk          # poupa a pele já clara de estourar
        mx = lin.max(2, keepdims=True) + 1e-5; f = lim(lin * np.where(mx > .7, .7 + .3 * np.tanh((mx - .7) / .3), mx) / mx) ** (1 / 2.2)
    o_ = lim(cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)); o_ = lim(o_ + .35 * (o_ - borra(o_, 2))); g = o_.mean(2, keepdims=True); o_ = lim((g + (o_ - g) * 1.08) * 1.06)
    if vivos or D:
        m = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT if D else cv2.BORDER_REPLICATE).astype(np.float32) / 255; m = lim((m - .06) / .86); m = (m * m * (3 - 2 * m))[..., None]; u = o_.copy()
        if vivos: u = u * (1 - .8 * dim) + cheio(borra(mini(o_), 2.2)) * .8 * dim              # fundo perde foco
        for j, o, t, sai, px, py, u1, al in vivos:
            im = objeto(j, o["tipo"], t, o["fim"] - o["ini"], o["bate"], o.get("texto", "VÍDEO").upper()); c = np.zeros((H, W, 4), np.float32); por(c, im, px, py, u1 * 2 * O.VISTA[O.CENA[o["tipo"]]] / O.SIZE, al)
            u *= 1 - .55 * cheio(cv2.warpAffine(borra(mini(c[..., 3]), 9), np.float32([[1, 0, -13], [0, 1, 17]]), (W // 4, H // 4), borderMode=cv2.BORDER_REPLICATE))[..., None]
            if o["tipo"] == "raio": raios(u, px, py, n, al)
            d = (t - o["bate"]) / .22
            if o["tipo"] == "claquete" and 0 <= d < 1:
                l = np.zeros((H, W, 3), np.float32)
                for A, R, k in RISCO: r0 = 250 * R + 210 * d; r1 = r0 + 95 * (1 - d); cv2.line(l, (int(px + r0 * math.cos(A)), int(py + r0 * math.sin(A) * .85)), (int(px + r1 * math.cos(A)), int(py + r1 * math.sin(A) * .85)), (k, k, k), max(1, int(9 * (1 - d))), cv2.LINE_AA)
                u += l * (1 - d)
            u = u * (1 - c[..., 3:]) + c[..., :3]; b = lim(mini(c[..., :3]) - .72); u += cheio(borra(b, 3) * .9 + borra(b, 13) * .8) * o["br"]
        if D:
            u = u * (1 - kd) + cheio(borra(mini(u), 7)) * kd; g = u.mean(2, keepdims=True); u = (u * (1 - .5 * kd) + g * .5 * kd) * (1 - .6 * kd); u += cheio(borra(mini(m[..., 0]), 11) * lim(np.linspace(3.2, -.8, H // 4, dtype=np.float32))[:, None])[..., None] * np.array([.5, .35, .05], np.float32) * kd
            out = io((T - D["fim"]) / .2); tu = D["linhas"][-1][2]; d = T - tu
            for im, cy, t0, sg in D["linhas"]:
                t = T - t0 + 1 / FPS
                if t > 0: por(u, im, W / 2 + sg * (1 - io(t / .16)) * 420 + sg * out * 900, cy, 1 + .25 * (1 - io(t / .18)) + .02 * t, cl(t / .07) * (1 - out))
            if D["estrelas"]:
                for px, dy, u1, at, sg in ((135, 123, 78, 0, 1), (965, 93, 100, .06, -1), (900, 303, 52, .12, 1)):
                    t = d - at
                    if t >= 0: por(u, objeto("estrela", "estrela", t, 99), px - sg * 60 * (1 - io(t / .3)), D["base"] + dy - 22 * t, max(.05, pulo((t + .03) / .28)) * u1 * 2 * O.VISTA[6] / O.SIZE * (1 - .7 * out), 1 - out, sg * 14 * math.sin(t * 3))
            if 0 <= d < .9:
                for A, v, r, l in PART:
                    if d < l: R = v * (1 - math.exp(-d * 3)) / 2 + 150; cv2.circle(u, (int((W / 2 + R * math.cos(A)) * 8), int((640 + R * math.sin(A) + 300 * d * d) * 8)), int(r * 8 * (1 - d / l) + 4), (1., .84, .04), -1, cv2.LINE_AA, 3)
        o_ = lim(u) * (1 - m) + o_ * m
    for h, k in [(e["linhas"][-1][2], .22) for e in DE] + [(o["ini"] + o["bate"], .12) for o in OB if o["tipo"] == "claquete"] + [(o["ini"], .20) for o in OB if o["tipo"] == "raio"]:
        if 0 <= T - h < .4: o_ = o_ + (1 - o_) * k * math.exp(-(T - h) / .05)
    legendas(o_, T); return (lim(o_) * 255 + .5).astype(np.uint8)


# ---------- som (sintetizado) ----------
def efeito(k, sr=48000):
    r = np.random.default_rng(5); n = lambda d: np.arange(int(d * sr)) / sr; ru = lambda t: r.normal(0, 1, len(t)); agudo = lambda x: np.diff(x, prepend=0)
    if k in ("grave", "sopro"): return E.efeito(k)
    if k == "bate": t = n(.09); return (agudo(ru(t)) * .5 + np.sin(2 * np.pi * 310 * t) * .5) * np.exp(-t * 65) * 1.1
    if k == "choque": t = n(.6); return agudo(ru(t)) * (np.sin(2 * np.pi * 57 * t) > .2) * np.exp(-t * 5) * .3
    if k == "sino": t = n(.3); return (np.sin(2 * np.pi * 660 * t) + .5 * np.sin(2 * np.pi * 990 * t)) * np.exp(-t * 13) * np.minimum(1, t * 600) * .2
    seq = dict(bolhas=[(i * .09, 520 + 130 * i, 40, .3) for i in range(3)], brilho=[(i * .06, f, 9, .12) for i, f in enumerate((1568, 2093, 2637))], dentes=[(i * .092, 0, 520, .35) for i in range(9)], relogio=[(.24 + i * .38, 0, 560 - 160 * (i % 2), .45) for i in range(4)])[k]
    x = np.zeros(int((seq[-1][0] + .6) * sr))
    for a, f, dec, g in seq: t = n(.5 if f else .03); i = int(a * sr); x[i:i + len(t)] += (np.sin(2 * np.pi * f * t) * np.minimum(1, t * 600) if f else agudo(ru(t))) * np.exp(-t * dec) * g
    return x


def sons():
    L = [(e["linhas"][-1][2], "grave") for e in DE] + [(l[2] - .25, "sopro") for e in DE for l in e["linhas"]] + [(e["linhas"][-1][2] + .05, "brilho") for e in DE if e["estrelas"]]
    for o in OB: L += [(max(0, o["ini"] - .1), "sopro")] + ([(o["ini"] + .06, o["som"])] if o["som"] else []) + ([(o["ini"] + o["bate"], "bate")] if o["tipo"] == "claquete" else [])
    return [(max(0, t), k) for t, k in L]


def main():
    global TMP
    modo, d, est, rot, out = sys.argv[1:6]; cv2.setNumThreads(1 if modo == "parte" else 0); N = lambda: round(E.DUR * FPS)
    if modo == "parte":
        TMP = sys.argv[8]; carrega(d, rot); a, b = int(sys.argv[6]), int(sys.argv[7])
        p = sp.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-threads", "2", "-preset", "fast", "-crf", "18",
                      "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", out], stdin=sp.PIPE)
        for n in range(a, b): p.stdin.write(quadro(n).tobytes())
        p.stdin.close(); sys.exit(p.wait())
    carrega(d, rot)
    if modo == "still":
        T = [float(x) for x in sys.argv[6].split(",")] if len(sys.argv) > 6 else sorted([(o["ini"] + o["fim"]) / 2 for o in OB] + [(e["linhas"][-1][2] + e["fim"]) / 2 for e in DE]) or [E.DUR / 2]
        I = [cv2.resize(quadro(min(N() - 1, int(t * FPS + .5))), (360, 640), interpolation=cv2.INTER_AREA) for t in T]; n = min(8, len(I)); I += [np.zeros_like(I[0])] * (-len(I) % n)
        Image.fromarray(np.vstack([np.hstack(I[k:k + n]) for k in range(0, len(I), n)])).save(out, quality=90); print("tempos", [round(t, 2) for t in T]); return
    if modo != "render": raise SystemExit("modo deve ser still ou render")
    n = N(); k = max(1, min(n, int(sys.argv[6]) if len(sys.argv) > 6 else 4)); q = [n * i // k for i in range(k + 1)]; tmp = tempfile.mkdtemp(prefix="airback_", dir=d)      # temporários só aqui; nada ao lado da saída é tocado
    try:
        for j, o in enumerate(OB): dur = o["fim"] - o["ini"]; np.save(f"{tmp}/{j}.npy", np.stack([RD(o["tipo"], i / FPS, dur, o["bate"], o.get("texto", "VÍDEO").upper()) for i in range(int(dur * FPS) + 2)]))
        if any(e["estrelas"] for e in DE): np.save(f"{tmp}/estrela.npy", np.stack([RD("estrela", i / FPS, 99) for i in range(int(max(e["fim"] + .3 - e["linhas"][-1][2] for e in DE) * FPS) + 2)]))
        F = [f"{tmp}/p{i}.mp4" for i in range(k)]; J = [sp.Popen([sys.executable, os.path.abspath(__file__), "parte", d, est, rot, f, str(q[i]), str(q[i + 1]), tmp]) for i, f in enumerate(F)]; ns = E.trilha(f"{tmp}/a.wav", sons(), efeito)
        if any([j.wait() for j in J]): raise SystemExit("uma parte falhou")
        open(f"{tmp}/l.txt", "w", encoding="utf8").write("".join(f"file 'p{i}.mp4'\n" for i in range(k))); r = sp.run(["ffmpeg", "-hide_banner", "-i", f"{tmp}/a.wav", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr; I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
        sp.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{tmp}/l.txt", "-i", f"{tmp}/a.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", f"volume={-14 - I:.2f}dB,alimiter=limit=0.8:level=false", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)
        print("ok", out, n, "quadros,", ns, "efeitos")
    finally: shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__": main()
