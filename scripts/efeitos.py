"""Efeitos de impacto sobre um vídeo, descritos num JSON.

  python efeitos.py still  pasta fx.json previa.jpg [t1 t2 ...]
  python efeitos.py render pasta fx.json saida.mp4

pasta: saída do preparar.py (cfr.mp4, audio.wav). Opcionais: alpha.mkv (recortar.py),
words.json (transcrever.py), models/ (modelos.py, fontes).
Tempos em segundos; x e y em fração do quadro (0 a 1); tamanhos em px de um quadro 1080x1920.
Formato do fx.json: ver referencias/efeitos.md
"""
import sys, os, re, json, math, random, subprocess as sp
from functools import lru_cache
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

OR, PT, BR = "#D97757", "#17181A", "#FFFFFF"
cl = lambda x, a=0., b=1.: max(a, min(b, x))
sai = lambda p: 1 - (1 - p) ** 3
suave = lambda p: p * p * (3 - 2 * p)
mola = lambda p: 1 + 2.2 * (p - 1) ** 3 + 1.2 * (p - 1) ** 2 if p < 1 else 1.
rgb = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


class Proj:
    def __init__(s, pasta, cfg):
        s.pasta, s.cfg = pasta, cfg
        s.cap = cv2.VideoCapture(f"{pasta}/cfr.mp4")
        s.fps = s.cap.get(5) or 30
        s.n = int(s.cap.get(7))
        s.W = int(cfg.get("largura") or s.cap.get(3))
        s.H = int(cfg.get("altura") or s.cap.get(4))
        s.e = min(s.W / 1080, s.H / 1920) if s.H > s.W else s.H / 1080
        s.alpha = cv2.VideoCapture(f"{pasta}/alpha.mkv") if os.path.exists(f"{pasta}/alpha.mkv") else None
        p = f"{pasta}/words.json"
        s.pal = json.load(open(p, encoding="utf8")) if os.path.exists(p) else []
        s._pos = {}

    def _le(s, cap, i):
        i = int(cl(i, 0, s.n - 1))
        k = id(cap)
        if s._pos.get(k) != i:
            cap.set(1, i)
        ok, f = cap.read()
        if not ok:
            cap.set(1, max(0, i - 1)); ok, f = cap.read()
        s._pos[k] = i + 1
        return f

    def enquadra(s, im, inter=cv2.INTER_CUBIC):
        h, w = im.shape[:2]
        e = max(s.W / w, s.H / h)
        M = np.float32([[e, 0, (s.W - w * e) / 2], [0, e, (s.H - h * e) / 2]])
        return cv2.warpAffine(im, M, (s.W, s.H), flags=inter, borderMode=cv2.BORDER_REPLICATE)

    def quadro(s, i):
        return s.enquadra(cv2.cvtColor(s._le(s.cap, i), cv2.COLOR_BGR2RGB))

    def recorte(s, i):
        if s.alpha is None:
            raise SystemExit("este efeito precisa de alpha.mkv: rode recortar.py no trecho")
        a = s._le(s.alpha, i)[..., 0].astype(np.float32) / 255
        a = np.clip((s.enquadra(a, cv2.INTER_LINEAR) - .06) / .86, 0, 1)
        return (a * a * (3 - 2 * a))[..., None]


# ---------- desenho ----------
def fonte(P, nome, tam):
    for c in (f"{P.pasta}/models/{nome}.ttf", f"C:/Windows/Fonts/{'impact' if nome == 'Anton' else 'arialbd'}.ttf"):
        if os.path.exists(c):
            f = ImageFont.truetype(c, max(8, int(tam)))
            if nome == "InterTight":
                try: f.set_variation_by_axes([800])
                except Exception: pass
            return f
    return ImageFont.load_default(max(8, int(tam)))


def texto(P, s, nome, tam, cor=BR, contorno=None, larg_max=None):
    """RGBA (numpy) com o texto justo; reduz o tamanho se passar de larg_max"""
    f = fonte(P, nome, tam)
    b = f.getbbox(s)
    if larg_max and b[2] - b[0] > larg_max:
        f = fonte(P, nome, tam * larg_max / (b[2] - b[0])); b = f.getbbox(s)
    k = int(tam * .12) + 2 if contorno else 2
    im = Image.new("RGBA", (b[2] - b[0] + 2 * k, b[3] - b[1] + 2 * k))
    ImageDraw.Draw(im).text((k - b[0], k - b[1]), s, font=f, fill=cor, stroke_width=k - 2 if contorno else 0, stroke_fill=contorno)
    return np.array(im)


def caixa(w, h, r, cor=BR, a=255):
    im = Image.new("RGBA", (int(w), int(h)))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=(*rgb(cor), int(a)))
    return np.array(im)


def cola(cv, im, x, y, z=1., a=1., rot=0.):
    """cola RGBA centrada em (x, y) px, com escala, opacidade e giro"""
    if a <= .004 or z <= .01:
        return
    h, w = im.shape[:2]
    H, W = cv.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, z)
    M[0, 2] += x - w / 2; M[1, 2] += y - h / 2
    c = cv2.transform(np.float32([[[0, 0], [w, 0], [w, h], [0, h]]]), M)[0]
    x0, y0 = np.floor(c.min(0)).astype(int); x1, y1 = np.ceil(c.max(0)).astype(int)
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    if x1 <= x0 or y1 <= y0:
        return
    M[0, 2] -= x0; M[1, 2] -= y0
    pre = im.astype(np.float32); pre[..., :3] *= pre[..., 3:] / 255
    k = cv2.warpAffine(pre, M, (int(x1 - x0), int(y1 - y0)), flags=cv2.INTER_LINEAR)
    z_ = cv[y0:y1, x0:x1]
    z_[:] = np.clip(z_ * (1 - k[..., 3:] * (a / 255)) + k[..., :3] * a, 0, 255)


# ---------- câmera e pós ----------
def zoom(cv, z, cx=None, cy=None, rz=0., dx=0., dy=0.):
    H, W = cv.shape[:2]
    cx = W / 2 if cx is None else cx; cy = H / 2 if cy is None else cy
    M = cv2.getRotationMatrix2D((float(cx), float(cy)), rz, z); M[:, 2] += (dx, dy)
    return cv2.warpAffine(cv, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


def radial(cv, f, k=12):
    """borrão de zoom"""
    if f < .004:
        return cv
    H, W = cv.shape[:2]
    s = cv2.resize(cv, (W // 2, H // 2)); o = np.zeros(s.shape, np.float32)
    for i in range(k):
        o += cv2.warpAffine(s, cv2.getRotationMatrix2D((W / 4, H / 4), 0, 1 + f * i / k), (W // 2, H // 2), borderMode=cv2.BORDER_REFLECT_101)
    return cv2.resize((o / k).astype(np.uint8), (W, H))


def borrao(cv, px, vert=False):
    k = max(1, int(abs(px))) | 1
    return cv if k < 3 else cv2.blur(cv, (1, k) if vert else (k, 1))


def glitch(cv, a, n):
    if a <= .01:
        return cv
    H, W = cv.shape[:2]; r = random.Random(n * 7 + 1); d = int(W * .024 * a)
    o = cv.copy(); o[..., 0] = np.roll(cv[..., 0], d, 1); o[..., 2] = np.roll(cv[..., 2], -d, 1)
    for _ in range(int(3 + 11 * a)):
        y = r.randrange(0, int(H * .95)); h = r.randrange(10, int(30 + 120 * a))
        o[y:y + h] = np.roll(o[y:y + h], int(r.uniform(-.18, .18) * W * a), 1)
    for _ in range(int(7 * a)):
        y = r.randrange(0, H - H // 30); x = r.randrange(0, W - W // 5)
        w, h = r.randrange(W // 18, W // 3), r.randrange(H // 240, H // 44)
        c = np.float32(rgb((OR, PT, BR, "#35C2C9")[r.randrange(4)])); z = o[y:y + h, x:x + w]
        z[:] = (z * .25 + c * .75).astype(np.uint8)
    o[::4] = (o[::4] * (1 - .18 * a)).astype(np.uint8)
    return o


def particulas(cv, k, x, y, qtd, vel, cores, seed=1, grav=.55, vida=34, e=1.):
    """confete/faíscas; k = quadros desde o disparo"""
    if not 0 <= k <= vida:
        return
    H, W = cv.shape[:2]; r = random.Random(seed)
    for _ in range(qtd):
        q = r.uniform(0, 6.283); v = vel * r.uniform(.25, 1.) * e; s = r.uniform(6, 18) * e
        f = r.random(); sp_ = r.uniform(-.4, .4); c = rgb(cores[r.randrange(len(cores))]); d = (1 - .9 ** k) / .1
        X = x + math.cos(q) * v * d; Y = y + math.sin(q) * v * d + grav * e * k * k * .5; t = s * (1 - (k / vida) ** 2)
        if t < .8 or not (-40 < X < W + 40 and -40 < Y < H + 40):
            continue
        if f < .55:
            a = f * 20 + sp_ * k; u = abs(math.cos(k * .35 + f * 9)) * .8 + .2
            B = np.array([(-t, -t * .45 * u), (t, -t * .45 * u), (t, t * .45 * u), (-t, t * .45 * u)])
            R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
            cv2.fillPoly(cv, [np.round((B @ R.T + [X, Y]) * 16).astype(np.int32)], c, cv2.LINE_AA, 4)
        else:
            cv2.circle(cv, (int(X * 16), int(Y * 16)), int(t * .55 * 16), c, -1, cv2.LINE_AA, 4)


def onda(cv, p, x, y, raio, cor=BR, esp=26):
    if 0 < p < 1:
        k = cv.copy()
        cv2.circle(k, (int(x), int(y)), int(30 + raio * sai(p)), rgb(cor), max(1, int(esp * (1 - p))), cv2.LINE_AA)
        cv2.addWeighted(k, .9 * (1 - p), cv, 1 - .9 * (1 - p), 0, cv)


def riscos(cv, x, y, a, cor=PT, seed=0, qt=44):
    """linhas de velocidade"""
    H, W = cv.shape[:2]; r = random.Random(seed); k = cv.copy(); R = math.hypot(W, H)
    for _ in range(qt):
        q = r.uniform(0, 6.283); d = R * .3 * r.uniform(.9, 1.6); w = r.uniform(.004, .016)
        cv2.fillPoly(k, [np.array([(x + d * math.cos(q), y + d * math.sin(q) * 1.35), (x + R * 1.2 * math.cos(q - w), y + R * 1.2 * math.sin(q - w)), (x + R * 1.2 * math.cos(q + w), y + R * 1.2 * math.sin(q + w))], np.int32)], rgb(cor), cv2.LINE_AA)
    cv2.addWeighted(k, a, cv, 1 - a, 0, cv)


# ---------- quebra em cacos (tela ou logo) ----------
@lru_cache(8)
def cacos(W, H, seed, cx, cy, qt):
    r = np.random.default_rng(seed); pts = []
    for i in range(qt):
        d = (i / qt) ** .75 * math.hypot(W, H) * .57; q = i * 2.399 + r.uniform(-.4, .4)
        pts.append((cx + d * math.cos(q) * .8 + r.uniform(-.03, .03) * W, cy + d * math.sin(q) + r.uniform(-.03, .03) * W))
    s = cv2.Subdiv2D((-3 * W, -3 * H, 7 * W, 7 * H))
    for a, b in pts:
        s.insert((float(a), float(b)))
    faces, _ = s.getVoronoiFacetList([]); o = []
    for f in faces:
        _, k = cv2.intersectConvexConvex(f.astype(np.float32), np.float32([(0, 0), (W, 0), (W, H), (0, H)]))
        if k is not None and len(k) >= 3 and cv2.contourArea(k) > 40:
            o.append((k[:, 0], r.uniform(-1, 1, 4)))
    return o


def estilhaca(cv, im, k, dur, x, y, seed=3, qt=64):
    """quebra a imagem RGBA `im` (canto em x, y) em cacos que voam para a câmera"""
    if not 0 <= k < dur:
        return
    h, w = im.shape[:2]; t = k / 30; H, W = cv.shape[:2]
    for poly, u in cacos(w, h, seed, w / 2, h / 2, qt):
        x0, y0 = np.floor(poly.min(0)).astype(int); x1, y1 = np.ceil(poly.max(0)).astype(int)
        x0, y0 = max(0, x0), max(0, y0); z = im[y0:y1, x0:x1].copy()
        if z.shape[0] < 3 or z.shape[1] < 3:
            continue
        m = np.zeros(z.shape[:2], np.uint8)
        cv2.fillPoly(m, [np.round((poly - [x0, y0]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        z[..., 3] = (z[..., 3] * (m / 255.)).astype(np.uint8)
        if not z[..., 3].any():
            continue
        al = z[..., 3].copy()
        cv2.polylines(z, [np.round((poly - [x0, y0]) * 16).astype(np.int32)], True, (255, 255, 255, int(z[..., 3].max())), 2, cv2.LINE_AA, 4)
        z[..., 3] = np.minimum(z[..., 3], al)      # contorno só onde há imagem
        c = poly.mean(0); d = c - [w / 2, h / 2]; D = np.hypot(*d) + 60
        v = W * (.9 + .35 * u[0]) / (D / (W * .4) + .55)
        X = x + x0 + z.shape[1] / 2 + d[0] / D * v * t; Y = y + y0 + z.shape[0] / 2 + d[1] / D * v * t + H * .75 * t * t
        cola(cv, z, X, Y, 1 + (1.1 + .8 * u[1]) * t, 1 - cl((k - dur + 5) / 5), u[2] * 260 * t)


# ---------- explosão volumétrica (arquivo do explosao.py) ----------
_fx = [0, .06, .16, .32, .55, .85, 1.25, 1.9]
_fc = [(0, 0, 0), (.05, .004, 0), (.42, .035, .002), (1.5, .22, .012), (2.6, .72, .05), (3.6, 1.75, .26), (4.4, 3.1, 1.0), (5.2, 4.6, 2.7)]
_FL = np.stack([np.interp(np.linspace(0, 2, 1025), _fx, [c[i] for c in _fc]) for i in range(3)], 1).astype(np.float32)
_SIM = {}


def explosao(cv, arq, i, x, base, larg):
    """i = quadro da simulação (fracionário); base = y do chão; larg = largura em px"""
    if arq not in _SIM:
        _SIM[arq] = np.load(arq, mmap_mode="r")
    S = _SIM[arq]
    if not 0 <= i < len(S) - 1:
        return
    a = int(i); t = i - a; q = np.asarray(S[a], np.float32) * (1 - t) + np.asarray(S[a + 1], np.float32) * t
    h, w = q.shape[:2]; e = larg / w; H, W = cv.shape[:2]
    # apaga as bordas da caixa da simulação (senão sobra um corte reto no chão e nos lados)
    lado = np.clip(np.minimum(np.arange(w), w - 1 - np.arange(w)) / (w * .12), 0, 1)
    alt = np.clip((h - 1 - np.arange(h)) / (h * .16), 0, 1) * np.clip(np.arange(h) / (h * .06), 0, 1)
    q = q * (lado[None] * alt[:, None])[..., None].astype(np.float32)
    M = np.float32([[e, 0, x - w * e / 2], [0, e, base - h * e]])
    x0, x1 = max(0, int(x - w * e / 2)), min(W, int(x + w * e / 2)); y0, y1 = max(0, int(base - h * e)), min(H, int(base + 2 * e))
    if x1 - x0 < 8 or y1 - y0 < 8:
        return
    M[0, 2] -= x0; M[1, 2] -= y0
    z = np.maximum(cv2.warpAffine(q, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR), 0)
    al = np.clip(z[..., :1], 0, 1)
    fumaca = np.float32((.062, .045, .040)) * (z[..., 1:2] * np.float32((2.1, 1.25, .80)) * 1.5 + al * .55)
    emis = z[..., 2] * .86 + z[..., 3] * .30
    fogo = _FL[(np.clip(emis, 0, 2) * 512).astype(np.int32)]
    reg = cv[y0:y1, x0:x1]
    lin = (reg / 255.) ** 2.2 * (1 - al) + fumaca + fogo
    lin = np.where(lin > .62, .62 + .38 * (1 - np.exp(-(lin - .62) / .72)), lin)
    peso = np.clip(al + emis[..., None] * 4, 0, 1)        # fora da explosão o quadro fica intacto
    reg[:] = (reg * (1 - peso) + np.clip(lin, 0, 1) ** (1 / 2.2) * 255 * peso).astype(np.uint8)


# ---------- elementos ----------
def texto_atras(P, cv, n, f, k, dur):
    W, H = P.W, P.H
    im = texto(P, f["texto"], "Anton", f.get("tam", 420) * P.e, f.get("cor", BR), larg_max=W * .96)
    p = mola(cl(k / 8)); s = 1 - cl((k - dur + 5) / 5)
    cam = cv.copy()
    y = f.get("y", .28) * H
    cola(cam, im, W / 2, y + 14 * P.e, p, .35 * s)
    cola(cam, im, W / 2, y, p, s)
    a = P.recorte(n)
    cv[:] = np.clip(cam * (1 - a) + cv * a, 0, 255).astype(np.uint8)


def neon(P, cv, f, k, dur):
    W, H = P.W, P.H
    liga = (1.3, .42, 1.08, .55, .40, 1.18)[k] if k < 6 else 1 + .05 * math.sin(k * 2.1)
    liga *= 1 - cl((k - dur + 5) / 5)
    t = texto(P, f["texto"], "Anton", f.get("tam", 230) * P.e, f.get("cor", "#FF8A4C"), larg_max=W * .9)
    camada = np.zeros((H, W, 3), np.uint8)
    cola(camada, t, W / 2, f.get("y", .2) * H)
    g = camada.astype(np.float32)
    brilho = cv2.GaussianBlur(g, (0, 0), 10 * P.e) * 1.1 + cv2.GaussianBlur(g, (0, 0), 40 * P.e) * .9
    miolo = g.max(2, keepdims=True) * .55
    cv[:] = np.clip(cv * (1 - .25 * cl(liga)) + (g + brilho + miolo) * liga, 0, 255).astype(np.uint8)


def notificacao(P, cv, f, k, dur):
    W, e = P.W, P.e
    p = mola(cl(k / 7)); s = cl((k - dur + 6) / 6)
    y = f.get("y", .09) * P.H - (1 - p) * 220 * e - s * 260 * e
    cola(cv, caixa(W * .9, 150 * e, 44 * e, BR, 246), W / 2, y)
    x0 = W * .05 + 28 * e
    cola(cv, caixa(94 * e, 94 * e, 26 * e, f.get("cor", OR)), x0 + 47 * e, y)
    for t_, tam, cor, dy in ((f.get("titulo", "Nova mensagem"), 42, PT, -28), (f.get("texto", ""), 36, "#5A5C62", 30)):
        if t_:
            t = texto(P, t_, "InterTight", tam * e, cor, larg_max=W * .68)
            cola(cv, t, x0 + 120 * e + t.shape[1] / 2, y + dy * e)


def digitacao(P, cv, f, k, dur):
    W, e = P.W, P.e
    s = f["texto"]; letras = int(cl((k - 8) / f.get("quadros_por_letra", 2.2), 0, len(s)))
    p = mola(cl(k / 7)); y = f.get("y", .68) * P.H
    cola(cv, caixa(W * .84, 150 * e, 75 * e), W / 2, y, p)
    x = W * .08 + 60 * e
    if letras:
        t = texto(P, s[:letras], "InterTight", 70 * e, PT, larg_max=W * .66)
        cola(cv, t, x + t.shape[1] / 2, y, p); x += t.shape[1] + 6 * e
    if (k // 8) % 2 == 0 or letras < len(s):
        cv2.rectangle(cv, (int(x), int(y - 40 * e)), (int(x + 7 * e), int(y + 40 * e)), rgb(f.get("cor", OR)), -1)
    cv2.circle(cv, (int(W * .92 - 76 * e), int(y)), int(54 * e * p), rgb(f.get("cor", OR) if letras == len(s) else "#D3D5DA"), -1, cv2.LINE_AA)
    cx = int(W * .92 - 76 * e)
    cv2.arrowedLine(cv, (cx, int(y + 26 * e)), (cx, int(y - 26 * e)), rgb(BR), max(2, int(9 * e)), cv2.LINE_AA, tipLength=.45)


def antes_depois(P, cv, n, f, k, dur):
    """esquerda = vídeo cru; direita = quadro editado; barra varre"""
    W, H = P.W, P.H
    p = cl(k / max(1, dur - 1))
    x = int(W * (.5 + .34 * math.sin(p * math.pi * 2)))
    cv[:, :x] = P.quadro(n)[:, :x]
    cv2.line(cv, (x, 0), (x, H), (255, 255, 255), max(3, int(8 * P.e)))
    cv2.circle(cv, (x, H // 2), int(40 * P.e), (255, 255, 255), -1, cv2.LINE_AA)
    for s, cx in (("ANTES", W * .14), ("DEPOIS", W * .86)):
        t = texto(P, s, "InterTight", 40 * P.e, PT)
        cola(cv, caixa(t.shape[1] + 46 * P.e, t.shape[0] + 34 * P.e, 30 * P.e), cx, H * .08)
        cola(cv, t, cx, H * .08)


# ---------- legenda em pílula, palavra por palavra ----------
@lru_cache(1)
def grupos(pal):
    """blocos de até 4 palavras / 18 letras; quebra em pontuação e pausas"""
    g = [[]]
    for w, a, b in pal:
        at = g[-1]
        if at and (len(at) >= 4 or len(" ".join(x[0] for x in at)) + len(w) > 18 or a - at[-1][2] > .35 or at[-1][0][-1] in ".?!"):
            g.append([])
        g[-1].append((w, a, b))
    return [x for x in g if x]


def legenda(P, cv, t, cfg):
    W, e = P.W, P.e
    G = grupos(tuple(tuple(x) for x in P.pal))
    dest = {re.sub(r"\W", "", x.lower()) for x in cfg.get("destaque", [])}
    y = cfg.get("y", .74) * P.H
    for i, g in enumerate(G):
        a = g[0][1] - .06; b = min(G[i + 1][0][1] - .06 if i + 1 < len(G) else 1e9, g[-1][2] + .45)
        if not a <= t < b:
            continue
        ws = [re.sub(r"[.,]+$", "", w) for w, _, _ in g]
        tam = 60 * e; L = [fonte(P, "InterTight", tam).getlength(w) for w in ws]; esp = tam * .3
        tot = sum(L) + esp * (len(g) - 1)
        if tot > W * .82:
            tam *= W * .82 / tot; L = [fonte(P, "InterTight", tam).getlength(w) for w in ws]; esp = tam * .3; tot = sum(L) + esp * (len(g) - 1)
        p = mola(cl((t - a) / .17))
        cola(cv, caixa(tot + 76 * e, 118 * e, 40 * e), W / 2, y, .86 + .14 * p, cl(p * 1.2))
        xs = [W / 2 - tot / 2 + sum(L[:j]) + esp * j for j in range(len(g))]
        k = max([j for j, w in enumerate(g) if t >= w[1] - .03] or [0])
        cola(cv, caixa(L[k] + 30 * e, 86 * e, 26 * e, cfg.get("cor", OR)), xs[k] + L[k] / 2, y, cl(p, 0, 1.1))
        f = fonte(P, "InterTight", tam)
        for j, w in enumerate(ws):
            chave = re.sub(r"\W", "", w.lower()) in dest
            cor = BR if j == k else (cfg.get("cor", OR) if chave else PT) if j < k else "#B4B6BC"
            # caixa de altura fixa (ascendente + descendente) para a linha de base não pular
            asc, desc = f.getmetrics()
            im = Image.new("RGBA", (int(L[j]) + 4, asc + desc))
            ImageDraw.Draw(im).text((2, 0), w, font=f, fill=cor)
            cola(cv, np.array(im), xs[j] + L[j] / 2, y)
        return


# ---------- montagem ----------
class Editor:
    def __init__(s, pasta, fx):
        s.cfg = json.load(open(fx, encoding="utf8"))
        s.P = Proj(pasta, s.cfg)
        s.fx = s.cfg.get("fx", [])
        fps = s.P.fps
        for f in s.fx:
            f["_n"] = int(round(f.get("t", 0) * fps))
            f["_d"] = max(1, int(round(f.get("dur", {"tremor": .6, "clarao": .1, "glitch": .2, "chicote": .3, "zoom_transicao": .3, "particulas": 1.1, "onda": .55, "riscos": .5, "cacos": .65, "explosao": 2.0, "logo_quebra": 2.0}.get(f["fx"], 1.5)) * fps)))
        s._cache = {}

    def fonte_de(s, n):
        for f in s.fx:
            if f["fx"] == "congela" and f["_n"] <= n < f["_n"] + f["_d"]:
                return f["_n"]
        return n

    def cena(s, n):
        """quadro com tudo que fica preso à cena (antes da câmera)"""
        P = s.P; m = s.fonte_de(n); cv = P.quadro(m)
        W, H, e = P.W, P.H, P.e
        for f in s.fx:
            k = n - f["_n"]; d = f["_d"]
            if not 0 <= k < d:
                continue
            t = f["fx"]; x, y = f.get("x", .5) * W, f.get("y", .5) * H
            if t == "texto_atras": texto_atras(P, cv, m, f, k, d)
            elif t == "neon": neon(P, cv, f, k, d)
            elif t == "explosao": explosao(cv, os.path.join(P.pasta, f["arquivo"]), k * f.get("vel", 1.), x, y, f.get("tam", 900) * e)
            elif t == "logo_quebra":
                im = s.imagem(f["imagem"], f.get("tam", 460) * e)
                antes = int(f.get("quebra", .8) * P.fps)
                if k < antes:
                    cola(cv, im, x, y, mola(cl(k / 8)), 1., 4 * math.sin(k * .15))
                else:
                    estilhaca(cv, im, k - antes, int(P.fps * .9), x - im.shape[1] / 2, y - im.shape[0] / 2, qt=40)
                    onda(cv, (k - antes) / 16, x, y, 520 * e)
        return cv

    @lru_cache(8)
    def imagem(s, arq, larg):
        im = np.array(Image.open(os.path.join(s.P.pasta, arq)).convert("RGBA"))
        return cv2.resize(im, (int(larg), int(larg * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA)

    def quadro(s, n):
        P = s.P; W, H, e = P.W, P.H, P.e; fps = P.fps
        cv = s.cena(n)
        keys = s.cfg.get("camera")
        if keys:
            i = max([j for j, k in enumerate(keys) if k[0] * fps <= n] or [0]); a = keys[i]; b = keys[min(i + 1, len(keys) - 1)]
            u = suave(cl((n / fps - a[0]) / max(1e-3, b[0] - a[0])))
            z, x, y = [a[j] + (b[j] - a[j]) * u for j in (1, 2, 3)]
            if z > 1.001:
                cv = zoom(cv, z, x * W, y * H)
        tremor = 0.
        for f in s.fx:
            t = f["fx"]; k = n - f["_n"]; d = f["_d"]
            x, y = f.get("x", .5) * W, f.get("y", .5) * H
            if t == "cacos" and 0 <= k < d:
                if f["_n"] not in s._cache:
                    ant = s.cena(f["_n"] - 1)
                    s._cache[f["_n"]] = np.dstack([ant, np.full(ant.shape[:2], 255, np.uint8)])
                estilhaca(cv, s._cache[f["_n"]], k, d, 0, 0)
            elif t in ("chicote", "zoom_transicao") and -4 <= k < 5:
                q = ((k + 5) / 4) ** 2 if k < 0 else (1 - k / 5) ** 2.2
                if t == "zoom_transicao":
                    cv = radial(zoom(cv, 1 + .6 * q), .42 * q)
                else:
                    v = f.get("dir", 1); sinal = -1 if k < 0 else 1
                    if v == "v":
                        cv = borrao(zoom(cv, 1 + .05 * q, dy=-sinal * 620 * e * q), 250 * e * q, True)
                    else:
                        cv = borrao(zoom(cv, 1 + .05 * q, dx=sinal * v * 520 * e * q), 250 * e * q)
            elif t == "tremor" and 0 <= k < d:
                tremor += f.get("forca", 20) * e * math.exp(-k * .24)
            elif t == "onda" and 0 <= k < d:
                onda(cv, k / d, x, y, f.get("tam", 700) * e, f.get("cor", BR))
            elif t == "particulas" and 0 <= k < d:
                particulas(cv, k, x, y, f.get("qtd", 60), f.get("vel", 40), f.get("cores", [OR, BR, PT]), f.get("seed", 1), e=e)
            elif t == "riscos" and 0 <= k < d:
                riscos(cv, x, y, f.get("forca", .5) * (1 - k / d), f.get("cor", PT), seed=n // 2)
        for f in s.fx:
            t = f["fx"]; k = n - f["_n"]; d = f["_d"]
            if not 0 <= k < d:
                continue
            if t == "notificacao": notificacao(P, cv, f, k, d)
            elif t == "digitacao": digitacao(P, cv, f, k, d)
            elif t == "antes_depois": antes_depois(P, cv, n, f, k, d)
        for f in s.fx:
            t = f["fx"]; k = n - f["_n"]; d = f["_d"]
            if t == "glitch" and 0 <= k < d:
                cv = glitch(cv, f.get("forca", .7) * (1 - k / d) ** .7, n)
        if tremor > .6:
            cv = zoom(cv, 1 + tremor * .0016, rz=tremor * .035 * math.sin(n * 2.1 + 1), dx=tremor * math.sin(n * 2.9), dy=tremor * math.cos(n * 3.7))
        flash = max([f.get("forca", .6) * (1, .55, .22)[n - f["_n"]] for f in s.fx if f["fx"] == "clarao" and 0 <= n - f["_n"] < 3] or [0])
        if flash:
            cv = np.clip(cv * (1 - flash) + 255 * flash, 0, 255).astype(np.uint8)
        cv = np.ascontiguousarray(cv)
        if s.cfg.get("legenda") and P.pal:
            legenda(P, cv, n / fps, s.cfg["legenda"])
        return cv


def main():
    modo, pasta, fx, saida = sys.argv[1:5]
    E = Editor(pasta, fx); P = E.P
    if modo == "still":
        ts = [float(x) for x in sys.argv[5:]] or [f["_n"] / P.fps + min(f["_d"] / P.fps / 2, .4) for f in E.fx]
        L = []
        for t in ts:
            im = cv2.resize(E.quadro(int(round(t * P.fps))), (360, int(360 * P.H / P.W)), interpolation=cv2.INTER_AREA)
            cv2.putText(im, f"{t:.2f}s", (8, 24), 0, .7, (255, 0, 0), 2); L.append(im)
        k = min(6, len(L)); L += [np.zeros_like(L[0])] * (-len(L) % k)
        cv2.imwrite(saida, cv2.cvtColor(np.vstack([np.hstack(L[i:i + k]) for i in range(0, len(L), k)]), cv2.COLOR_RGB2BGR))
        return print("prévia:", saida)
    a = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{P.W}x{P.H}", "-r", str(P.fps), "-i", "-"]
    if os.path.exists(f"{pasta}/audio.wav"):
        a += ["-i", f"{pasta}/audio.wav", "-af", "apad", "-c:a", "aac", "-b:a", "192k", "-shortest"]
    a += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", saida]
    p = sp.Popen(a, stdin=sp.PIPE)
    for n in range(P.n):
        p.stdin.write(E.quadro(n).tobytes())
    p.stdin.close(); sys.exit(p.wait() or print("pronto:", saida, P.n, "quadros"))


if __name__ == "__main__":
    main()
