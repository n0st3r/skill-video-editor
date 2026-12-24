"""Edits na batida: vários clipes, fotos e cenas geradas, montados por um roteiro em tempos de música.

  python edits.py still   pasta roteiro.json folha.jpg [quadro ...]
  python edits.py render  pasta roteiro.json saida.mp4 [processos]
  python edits.py confere pasta roteiro.json video.mp4

pasta: onde estão os clipes, as imagens, a música e models/ (fontes do modelos.py).
Durações em batidas ("bat"); cada corte cai em round((inicio + batidas*60/bpm)*fps), sem acumular erro.
Formato do roteiro, cenas geradas e receitas de cada estilo: referencias/edits.md
"""
import sys, os, json, math, hashlib, tempfile, subprocess as sp
from functools import lru_cache
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageOps
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from efeitos import cola, zoom, radial, borrao, cl, sai, suave

rgb = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
CREME, LARANJA = "#FFF1DC", "#FF8A47"
TAU = 2 * math.pi
rng = np.random.default_rng


# ---------- projeto ----------
def constante(p, fps):
    """clipe de celular costuma ter fps variável e a imagem desliza da voz: usa uma cópia temporária de fps constante"""
    o = sp.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time", "-of", "csv=p=0", p], capture_output=True, text=True).stdout
    x = np.sort([float(v.strip(",")) for v in o.split() if v.strip(",") not in ("", "N/A")])
    if len(x) < 3: return p
    c = cv2.VideoCapture(p); f = c.get(5) or 30; c.release()
    if np.abs(x - x[0] - np.arange(len(x)) / f).max() < .6 / f: return p
    q = os.stat(p); d = os.path.join(tempfile.gettempdir(), "edits_cfr"); os.makedirs(d, exist_ok=True); g = max(int(math.ceil(fps)), int(round((len(x) - 1) / (x[-1] - x[0]))))
    s = os.path.join(d, hashlib.sha1(f"{os.path.abspath(p)}|{q.st_size}|{q.st_mtime_ns}|{g}".encode()).hexdigest()[:16] + ".mp4")
    if not os.path.exists(s):
        tmp = s[:-4] + f".{os.getpid()}.mp4"
        sp.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-map", "0:v:0", "-an", "-vf", f"fps={g}:start_time=0", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-g", "30", "-pix_fmt", "yuv420p", tmp], check=True)
        os.replace(tmp, s)
    return s


class Projeto:
    def __init__(s, pasta, r, previa=False):
        s.pasta, s.r, s.previa = pasta, r, previa
        s.W, s.H, s.fps = r.get("largura", 1080), r.get("altura", 1920), r.get("fps", 30)
        s.u = min(s.W, s.H) / 1080
        s.bat = 60 / r["bpm"]
        s.ini = r.get("inicio", 0.)
        s.cenas = r["cenas"]
        ac, s.corte = 0., [0]
        for c in s.cenas:
            ac += c.get("bat", 1); s.corte.append(s.quadro(ac))
        s.n = s.corte[-1]
        for i, c in enumerate(s.cenas):          # "segue" continua o plano anterior
            c["_k0"] = 0
            if c.get("segue"):
                a = s.cenas[i - 1]
                for q in ("src", "ini", "vel", "p", "rampa", "tinta", "grade", "zoom"):
                    if q in a and q not in c: c[q] = a[q]
                c["_k0"] = a["_k0"] + s.corte[i] - s.corte[i - 1]
        s._cap, s._pos = {}, {}
        extra = os.path.join(pasta, "cenas.py")          # cenas suas: funções g_nome(R, t, p)
        if os.path.exists(extra):
            import importlib.util
            sys.modules.setdefault("edits", sys.modules[__name__]); e = importlib.util.spec_from_file_location("cenas_do_projeto", extra)
            m = importlib.util.module_from_spec(e); e.loader.exec_module(m); GERA.update({k[2:]: v for k, v in vars(m).items() if k.startswith("g_")})

    def quadro(s, bat):
        return int(round((s.ini + bat * s.bat) * s.fps)) if bat else 0

    def arq(s, nome):
        p = nome if os.path.isabs(nome) else os.path.join(s.pasta, nome)
        if not os.path.exists(p):
            raise SystemExit(f"arquivo não encontrado: {p}")
        return p

    def video(s, nome, t):
        if nome not in s._cap:
            c = cv2.VideoCapture(constante(s.arq(nome), s.fps)); s._cap[nome] = (c, c.get(5) or 30, int(c.get(7)))
        c, f, n = s._cap[nome]
        i = int(t * f + 1e-6)
        if n > 1:                                 # clipe curto: vai e volta, sem congelar
            i %= 2 * n - 2; i = i if i < n else 2 * n - 2 - i
        p = s._pos.get(nome, (-9, None))
        if p[0] == i: return p[1]
        if not 0 < i - p[0] < 12: c.set(1, i)
        else:
            for _ in range(i - p[0] - 1): c.grab()
        ok, q = c.read()
        if not ok: q = p[1]
        if q is None: raise SystemExit(f"não consegui ler {nome}")
        s._pos[nome] = (i, q)
        return q

    def enquadra(s, im, foco=(.5, .5)):
        h, w = im.shape[:2]; e = max(s.W / w, s.H / h)
        M = np.float32([[e, 0, (s.W - w * e) * foco[0]], [0, e, (s.H - h * e) * foco[1]]])
        return cv2.warpAffine(im, M, (s.W, s.H), flags=cv2.INTER_AREA if e < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


@lru_cache(64)
def imagem(p):
    return np.array(ImageOps.exif_transpose(Image.open(p)).convert("RGBA"))      # foto de celular em pé


@lru_cache(256)
def fonte(pasta, nome, tam, peso=None):
    j, w = os.path.join(pasta, "models"), "C:/Windows/Fonts"
    for c in {"serif": (f"{j}/Serif.ttf", f"{w}/georgiab.ttf", f"{w}/cambriab.ttf", f"{j}/InstrumentSerif-Italic.ttf", "DejaVuSerif-Bold.ttf"),
              "mono": (f"{j}/JetBrainsMono.ttf", f"{w}/consola.ttf", "DejaVuSansMono.ttf"),
              "impacto": (f"{j}/Anton.ttf", f"{w}/impact.ttf", "DejaVuSans-Bold.ttf"),
              "sans": (f"{j}/InterTight.ttf", f"{w}/arialbd.ttf", "DejaVuSans-Bold.ttf")}[nome]:
        try:
            f = ImageFont.truetype(c, max(8, int(tam)))
        except OSError:
            continue
        if peso or nome == "sans":
            try: f.set_variation_by_axes([peso or 800])
            except Exception: pass
        return f
    return ImageFont.load_default(max(8, int(tam)))


@lru_cache(512)
def txt(pasta, s, nome, tam, cor, larg=0, peso=None):
    """RGBA justo na largura; altura fixa pela fonte, para contadores não pularem"""
    f = fonte(pasta, nome, tam, peso); b = f.getbbox(s)
    if larg and b[2] - b[0] > larg:
        tam = tam * larg / (b[2] - b[0]); f = fonte(pasta, nome, tam, peso); b = f.getbbox(s)
    a, d = f.getmetrics()
    im = Image.new("RGBA", (max(1, b[2] - b[0]) + 4, a + d + 4), (*rgb(cor), 0))
    ImageDraw.Draw(im).text((2 - b[0], 2), s, font=f, fill=cor)
    return np.array(im)


def escreve(R, cv, s, x, y, tam, cor="#FFFFFF", nome="mono", a=1., anc="e", larg=0, peso=None):
    """anc: e = esquerda, c = centro, d = direita; y é o centro da linha"""
    im = txt(R.pasta, s, nome, tam * R.u, cor, int(larg), peso)
    cola(cv, im, x + {"e": .5, "c": 0, "d": -.5}[anc] * im.shape[1], y, 1, a)


# ---------- luz e cor ----------
def acende(R, acc, brilho=1.):
    """acumulador de luz (meia resolução) -> imagem com halo"""
    g = cv2.GaussianBlur(acc, (0, 0), 5 * R.u) * .9 + cv2.GaussianBlur(cv2.resize(acc, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), (0, 0), 7 * R.u).repeat(4, 0).repeat(4, 1)[:acc.shape[0], :acc.shape[1]] * .8 if min(acc.shape[:2]) % 4 == 0 else cv2.GaussianBlur(acc, (0, 0), 5 * R.u) * 1.6
    v = 1 - np.exp(-(acc + g) * brilho)
    return cv2.resize((v * 255).astype(np.uint8), (R.W, R.H), interpolation=cv2.INTER_LINEAR)


def vazio(R):
    return np.zeros((R.H // 2, R.W // 2, 3), np.float32)


def pontos(acc, x, y, b, cor=(1, 1, 1)):
    """soma pontos de luz; x, y em px da meia resolução; cor única ou por ponto (0 a 1)"""
    h, w = acc.shape[:2]; i, j = np.round(y).astype(int), np.round(x).astype(int)
    m = (i >= 0) & (i < h) & (j >= 0) & (j < w); q = i[m] * w + j[m]
    b = np.broadcast_to(b, x.shape)[m]; cor = np.broadcast_to(np.asarray(cor, np.float32), (*x.shape, 3))[m]
    for c in range(3):
        acc[..., c] += np.bincount(q, b * cor[:, c], h * w).reshape(h, w)


def gira(p, ax=0., ay=0.):
    x, y, z = p; c, s = math.cos(ay), math.sin(ay); x, z = x * c + z * s, -x * s + z * c
    c, s = math.cos(ax), math.sin(ax); return x, y * c - z * s, y * s + z * c


def rampa_cor(paradas):
    x = np.arange(256) / 255; q = np.array([rgb(c) for _, c in paradas], float); p = [a for a, _ in paradas]
    return np.stack([np.interp(x, p, q[:, i]) for i in range(3)], 1).astype(np.uint8)[:, None]


BRASA = rampa_cor([(0, "#050504"), (.18, "#2A120A"), (.45, "#9A4A22"), (.68, "#E68A50"), (.86, "#F8CFAE"), (1, "#FFF6EA")])
X_ = np.arange(256) / 255.
MONO = (np.clip(suave(np.clip((X_ - .03) / .9, 0, 1)) ** 1.12, 0, 1) * 250 + 2).astype(np.uint8)


def gradua(im, grade, tinta=None):
    if tinta:
        g = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY); c = np.array(rgb(tinta)) / 255.
        lut = np.stack([np.where(X_ < .6, X_ / .6 * q, q + (1 - q) * (X_ - .6) / .4) for q in c], 1)
        return cv2.LUT(cv2.merge([g] * 3), (lut * 255).astype(np.uint8)[:, None])
    if grade == "mono":
        return cv2.merge([cv2.LUT(cv2.cvtColor(im, cv2.COLOR_RGB2GRAY), MONO)] * 3)
    if grade == "brasa":
        return cv2.LUT(cv2.merge([cv2.cvtColor(im, cv2.COLOR_RGB2GRAY)] * 3), BRASA)
    if grade == "vivo":
        g = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY)[..., None].astype(np.float32); f = g + (im - g) * 1.22
        return np.clip((f - 128) * 1.1 + 126, 0, 255).astype(np.uint8)
    return im


def halo(R, im, f=.35):
    """brilho difuso das altas-luzes (halation)"""
    p = cv2.resize(im, (R.W // 8, R.H // 8), interpolation=cv2.INTER_AREA).astype(np.float32)
    p = np.maximum(p - 120, 0) * 1.6; p = cv2.GaussianBlur(p, (0, 0), 5 * R.u)
    p = np.clip(cv2.resize(p, (R.W, R.H)) * f, 0, 255)
    return (255 - (255 - im.astype(np.float32)) * (255 - p) / 255).astype(np.uint8)


@lru_cache(4)
def _grao(h, w):
    g = rng(7).normal(0, 1, (h + 64, w + 64)).astype(np.float32)
    return cv2.GaussianBlur(g, (0, 0), .8) * 1.9


def grao(im, n, f):
    if f <= 0: return im
    h, w = im.shape[:2]; r = rng(n); y, x = r.integers(0, 64, 2)
    return np.clip(im + (_grao(h, w)[y:y + h, x:x + w] * f * 255)[..., None], 0, 255).astype(np.uint8)


# ---------- cenas geradas: f(R, t, p) -> RGB; t em segundos desde o começo do plano ----------
def g_globo(R, t, p):
    """esfera de pontos com malha; p: rotas (0 a 8), raio"""
    acc = vazio(R); h, w = acc.shape[:2]; r = rng(p.get("semente", 3)); cor = np.array(rgb(p.get("cor", "#FFB27D"))) / 255
    q = r.normal(size=(3, 34000)); q /= np.linalg.norm(q, axis=0)
    terra = np.sin(3.9 * q[0] + 1.3) * np.cos(3.3 * q[1] + .5) + np.sin(5.3 * q[2] + 2 * q[0]) * .8 + np.cos(6.1 * q[1] - 4 * q[2] + 2 * q[0]) * .6
    q = q[:, terra > .1]; ang = .6 * t + p.get("giro", 0); raio = p.get("raio", .4) * min(w, h) * (1 + .05 * t)
    def proj(v):
        x, y, z = gira(v, -.35, ang); e = 2.6 / (2.6 - z); return w / 2 + x * e * raio, h / 2 - y * e * raio, z
    x, y, z = proj(q); pontos(acc, x, y, np.where(z > 0, .95 * z + .35, .06), cor)
    a = np.linspace(0, TAU, 700); o = np.ones_like(a)
    for k in range(-2, 3):
        la = k * .5; x, y, z = proj((np.cos(a) * math.cos(la), o * math.sin(la), np.sin(a) * math.cos(la))); pontos(acc, x, y, np.where(z > 0, .3, .05))
    for k in range(6):
        lo = k * math.pi / 6; x, y, z = proj((np.cos(a) * math.cos(lo), np.sin(a), np.cos(a) * math.sin(lo))); pontos(acc, x, y, np.where(z > 0, .3, .05))
    ns = q[:, r.integers(0, q.shape[1], 9)]
    for k in range(p.get("rotas", 0)):
        d = cl((t - .1 * k) / .5); s = np.linspace(0, d, 260); a_, b_ = ns[:, k], ns[:, k + 1]
        v = a_[:, None] * (1 - s) + b_[:, None] * s; v = v / (np.linalg.norm(v, axis=0) + 1e-6) * (1 + .22 * np.sin(math.pi * s))
        x, y, z = proj(v); vis = np.where(z > -.1, 1.6, .1)
        for dx in (0, 1): pontos(acc, x + dx, y, vis, (1, .8, .55))
    return acende(R, acc, 1.5)


def g_toro(R, t, p):
    """rosca feita de tracinhos, como texto correndo"""
    acc = vazio(R); h, w = acc.shape[:2]; r = rng(5); nv, nu = 84, 1500
    v = np.repeat(np.arange(nv) / nv * TAU, nu); u = np.tile(np.arange(nu) / nu * TAU, nv)
    bl = r.random((nv, nu // 6)).repeat(6, 1); cor2 = r.random((nv, nu // 30)).repeat(30, 1)
    b = np.where(bl > .42, .25 + .75 * (cor2 > .9), 0).ravel()
    u = u + .5 * t * np.where((np.arange(nv) % 2) > 0, 1, .7).repeat(nu); R0, r0 = 1., .46
    q = ((R0 + r0 * np.cos(v)) * np.cos(u), r0 * np.sin(v), (R0 + r0 * np.cos(v)) * np.sin(u))
    nz = gira((np.cos(v) * np.cos(u), np.sin(v), np.cos(v) * np.sin(u)), .62, 0)[2]
    x, y, z = gira(q, .62, 0); T_ = p.get("tam", 1.); e = 4 / (4 - z) * .3 * min(w, h) * T_; b = b * T_ ** 2 * min(1.6, 1080 * R.u / 1080 + .6)
    m = nz > -.05; c = np.where((cor2.ravel() > .955)[:, None], np.array(rgb(p.get("cor", LARANJA))) / 255, (1, 1, 1))
    pontos(acc, (w / 2 + x * e)[m], (h / 2 - y * e)[m], (b * (.25 + .9 * np.clip(nz, 0, 1)))[m], c[m])
    return acende(R, acc, 1.2)


def g_galaxia(R, t, p):
    acc = vazio(R); h, w = acc.shape[:2]; r = rng(8); n = 60000
    ra = r.random(n) ** .6; br = r.integers(0, 4, n) * TAU / 4
    an = br + 5.2 * ra + r.normal(0, .16, n) * (1.2 - ra * .5) - t * 1.1 / (.35 + ra)*.5
    x, y, z = gira((ra * np.cos(an), r.normal(0, .02, n), ra * np.sin(an)), .95, .3); e = .95 * min(w, h) * .62 * (1 + .12 * t)
    pontos(acc, w / 2 + x * e, h / 2 - y * e, .5 * (1.15 - ra), np.array(rgb(p.get("cor", "#FFA25E"))) / 255)
    pontos(acc, w / 2 + x[:6000] * e * .2, h / 2 - y[:6000] * e * .2, .5)
    return acende(R, acc, 1.1)


def g_anel(R, t, p):
    """clarão central e poeira que se abre; bom para o toque, o impacto e o fim"""
    acc = vazio(R); h, w = acc.shape[:2]; r = rng(4); n = 26000; m = min(w, h)
    q = sai(cl(t / 1.1)); an = r.random(n) * TAU; v = r.random(n) ** .5
    d = (.05 + v * (.15 + 1.0 * q)) * m * .8
    pontos(acc, w / 2 + np.cos(an) * d, h * .5 + np.sin(an) * d, (2.2 - 1.2 * q) * r.random(n) ** 2, np.where((r.random(n) > .5)[:, None], np.array(rgb(p.get("cor", LARANJA))) / 255, (1, .95, .9)))
    yy, xx = np.mgrid[:h, :w]; dd = np.hypot(xx - w / 2, yy - h / 2) / m
    acc += (np.exp(-(dd / (.05 + .1 * (1 - q))) ** 2) * 2 * (1 - .6 * q) + np.exp(-dd / .16) * .5 * (1 - .5 * q))[..., None] * np.float32([1, .62, .34])
    return acende(R, acc.astype(np.float32), 1.1)


def g_hiper(R, t, p):
    """riscos saindo do centro"""
    cv = np.zeros((R.H, R.W, 3), np.uint8); r = rng(9); D = math.hypot(R.W, R.H) / 2; cx, cy = R.W / 2, R.H / 2
    cores = [rgb(c) for c in p.get("cores", ["#FF8A47", "#FFFFFF", "#C9622B", "#FFD9B8"])]
    for i in range(p.get("qtd", 420)):
        a = r.random() * TAU; z = (r.random() - t * p.get("vel", 1.1) * (.6 + .8 * r.random())) % 1; d0 = D * .02 / (z + .02); d1 = min(D * 1.2, d0 * (2.4 + 1.6 * r.random()) + D * .06)
        c, s = math.cos(a), math.sin(a); f = cl(1.15 - z)
        cv2.line(cv, (int(cx + c * d0), int(cy + s * d0)), (int(cx + c * d1), int(cy + s * d1)), tuple(int(v * f) for v in cores[i % len(cores)]), max(1, int((1 + 7 * (1 - z) ** 3) * R.u)), cv2.LINE_AA)
    return cv


def g_fibras(R, t, p):
    """feixe que nasce em coluna, estrangula e abre; pulsa na batida"""
    cv = np.zeros((R.H // 2, R.W // 2, 3), np.float32); h, w = cv.shape[:2]; x = np.linspace(0, 1, 90); r = rng(2)
    pul = math.exp(-((t / R.bat) % 1) * 3); ab = .16 + .2 * pul; c1 = np.array(rgb(p.get("cor", "#FFB890"))) / 255.
    cam = np.zeros((h, w), np.float32)
    for i in range(170):
        s = (i / 169 - .5) * 2; f = r.random()
        y = .5 + s * (.05 + ab * np.sin(math.pi * np.clip((x - .04) / .56, 0, 1)) ** 1.5 + .3 * np.clip(x - .6, 0, 1) ** 1.1) + .01 * np.sin(9 * x + f * 6 + 2 * t)
        q = np.stack([x * w, y * h], 1); cv2.polylines(cam, [np.int32(q * 8)], False, float(.25 + .7 * f), 1, cv2.LINE_AA, 3)
        j = int(((f + t * .9) % 1) * 89); cv2.circle(cam, (int(q[j, 0]), int(q[j, 1])), 2, 2., -1)
    cv += cam[..., None] * c1.astype(np.float32) * (.55 + .6 * pul)
    return acende(R, cv, 1.1)


def g_grade(R, t, p):
    """chão quadriculado em perspectiva, com ponto de luz"""
    cv = np.zeros((R.H, R.W, 3), np.uint8); hz = R.H * (.34 + .04 * math.sin(t)); f = R.H * .62; cor = rgb(p.get("cor", "#FFFFFF")); c2 = rgb(p.get("cor2", "#B4532A"))
    des = (t * 2.4) % 1
    for i in range(26):
        z = 1 + i - des
        if z < .3: continue
        y = int(hz + f / z); a = cl(1.3 - z / 24); cv2.line(cv, (0, y), (R.W, y), tuple(int(v * a) for v in (cor if i % 2 else c2)), max(1, int(2.4 * R.u)), cv2.LINE_AA)
    for i in range(-26, 27):
        x0, x1 = R.W / 2 + i * f / 26 * .9, R.W / 2 + i * f * .9 / .55
        cv2.line(cv, (int(x0), int(hz + f / 26)), (int(x1), int(hz + f / .55)), cor if i % 2 else c2, max(1, int(2.4 * R.u)), cv2.LINE_AA)
    yy, xx = np.mgrid[:R.H // 8, :R.W // 8]; d = np.hypot(xx - R.W / 16, yy - R.H * .5 / 8) / (R.u * 135)
    g = cv2.resize((np.exp(-(d / .12) ** 2) + .5 * np.exp(-d / .3)).astype(np.float32), (R.W, R.H))[..., None] * (.7 + .5 * math.exp(-t * 3))
    return np.clip(cv + g * (255, 170, 100), 0, 255).astype(np.uint8)


@lru_cache(32)
def cartaz(pasta, i):
    """cartões de exemplo; troque por imagens suas em p.imagens"""
    pal = [("#F4EFE6", "#1A1512", "#E2703A"), ("#E2703A", "#1A1512", "#FFF1DC"), ("#1C1512", "#FFF1DC", "#E2703A"), ("#8E2C1B", "#FFE0C4", "#FF8A47")][i % 4]
    im = Image.new("RGB", (240, 330), pal[0]); d = ImageDraw.Draw(im); r = rng(i)
    k = i % 3
    if k == 0: d.ellipse((55, 95, 185, 225), fill=pal[2]); [d.line((55, 120 + j * 26, 185, 112 + j * 26), fill=pal[0], width=4) for j in range(4)]
    elif k == 1: [d.rounded_rectangle((20, 96 + j * 17, 60 + int(150 * r.random()), 105 + j * 17), 3, fill=pal[2] if j == 3 else pal[1]) for j in range(11)]
    else: [d.rectangle((24 + j * 28, 250 - int(130 * (j + 1) / 7 * (.6 + .4 * r.random())), 44 + j * 28, 250), fill=pal[2] if j == 6 else pal[1]) for j in range(7)]
    d.text((20, 18), ["FORMA", "TEXTO", "DADOS"][k], font=fonte(pasta, "impacto", 48), fill=pal[1]); d.line((20, 296, 220, 296), fill=pal[1], width=2)
    return np.array(im)


def texturas(R, p):
    ims = [imagem(R.arq(a))[..., :3] for a in p.get("imagens", []) if not R.previa or os.path.exists(os.path.join(R.pasta, a))]
    ims = [cv2.resize(a, (240, max(60, int(240 * a.shape[0] / a.shape[1]))), interpolation=cv2.INTER_AREA) for a in ims]
    return ims or [cartaz(R.pasta, i) for i in range(12)]


def quadri(cv, im, q, f=1.):
    """cola a textura no quadrilátero q (4 pontos px)"""
    H, W = cv.shape[:2]; q = np.float32(q)
    if np.abs(q).max() > 6 * max(H, W): return
    x0, y0 = np.maximum(np.floor(q.min(0)), 0).astype(int); x1, y1 = np.minimum(np.ceil(q.max(0)), (W, H)).astype(int)
    if x1 - x0 < 2 or y1 - y0 < 2: return
    h, w = im.shape[:2]; M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), q - np.float32([x0, y0]))
    s = (int(x1 - x0), int(y1 - y0)); k = cv2.warpPerspective(im, M, s, flags=cv2.INTER_LINEAR)
    m = np.zeros(s[::-1], np.uint8); cv2.fillConvexPoly(m, np.int32((q - (x0, y0)) * 8), 255, cv2.LINE_AA, 3)
    a = m[..., None].astype(np.float32) / 255; z = cv[y0:y1, x0:x1]; z[:] = z * (1 - a) + k * a * f


def g_tunel(R, t, p):
    """corredor de cartões; p.imagens usa os seus"""
    e = .6; cv = np.zeros((int(R.H * e), int(R.W * e), 3), np.uint8); H, W = cv.shape[:2]; T = texturas(R, p); f = .55 * max(W, H)
    a, b = .62 * W / min(W, H), .62 * H / min(W, H); vel = p.get("vel", 2.2); giro = .25 * math.sin(t * .8); av = t * vel; base = int(av)
    cg, sg = math.cos(giro), math.sin(giro)
    P = lambda x, y, z: (W / 2 + (x * cg - y * sg) / z * f, H / 2 + (x * sg + y * cg) / z * f)
    for i in range(11, -1, -1):
        z0 = .3 + i - (av - base); z1 = z0 + .86; g = base + i
        if z0 < .12: z0 = .12
        if z1 - z0 < .1: continue
        br = cl(1.25 - z0 / 9.5) ** 1.5
        for lado in range(4):
            nc = max(1, round((b if lado < 2 else a) / .42))
            for j in range(nc):
                l = b if lado < 2 else a; s0 = -l + 2 * l * (j + .06) / nc; s1 = -l + 2 * l * (j + .94) / nc
                if lado == 0: q = (P(-a, s0, z0), P(-a, s0, z1), P(-a, s1, z1), P(-a, s1, z0))
                elif lado == 1: q = (P(a, s0, z1), P(a, s0, z0), P(a, s1, z0), P(a, s1, z1))
                elif lado == 2: q = (P(s0, -b, z0), P(s1, -b, z0), P(s1, -b, z1), P(s0, -b, z1))
                else: q = (P(s0, b, z1), P(s1, b, z1), P(s1, b, z0), P(s0, b, z0))
                quadri(cv, T[(g * 7 + lado * 5 + j * 3) % len(T)], q, br)
    cv2.circle(cv, (W // 2, H // 2), int(.035 * f), (255, 214, 170), -1, cv2.LINE_AA)
    return cv2.resize(cv, (R.W, R.H), interpolation=cv2.INTER_LINEAR)


def g_cubo(R, t, p):
    """cubo girando com 1 a 6 imagens"""
    cv = np.zeros((R.H, R.W, 3), np.uint8); T = texturas(R, p); T = [cv2.resize(a, (512, 512)) for a in T]; e = .3 * min(R.W, R.H)
    ang = .5 + 1.3 * t + 2.2 * (1 - sai(cl(t / .5)))
    fs = [((-1, 1, 1), (1, 1, 1), (1, -1, 1), (-1, -1, 1)), ((1, 1, 1), (1, 1, -1), (1, -1, -1), (1, -1, 1)), ((1, 1, -1), (-1, 1, -1), (-1, -1, -1), (1, -1, -1)),
          ((-1, 1, -1), (-1, 1, 1), (-1, -1, 1), (-1, -1, -1)), ((-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1)), ((-1, -1, 1), (1, -1, 1), (1, -1, -1), (-1, -1, -1))]
    L = []
    for i, q in enumerate(fs):
        x, y, z = gira(np.array(q, float).T, .42 + .15 * math.sin(t), ang); k = 5.5 / (5.5 - z); s = np.stack([R.W / 2 + x * k * e, R.H / 2 - y * k * e], 1)
        ar = sum(s[j][0] * s[(j + 1) % 4][1] - s[(j + 1) % 4][0] * s[j][1] for j in range(4))
        if ar > 0: L.append((z.mean(), i, s))
    for z, i, s in sorted(L, key=lambda a: a[0]): quadri(cv, T[i % len(T)], s, cl(.35 + .75 * z, .25, 1.))
    return cv


def g_faixas(R, t, p):
    """listras em degradê que trocam de cor em degraus; sem piscar"""
    cv = np.zeros((R.H, R.W, 3), np.float32) + rgb(p.get("fundo", "#121110")); r = rng(6); P_ = [np.array(rgb(c), float) for c in p.get("cores", ["#F0A878", "#D97757", "#7A3B2E", "#6B4470", "#3B2A5C"])]
    alt = R.H * .052; pas = int(t / (R.bat / 2)); x = np.linspace(0, 1, R.W)[:, None]
    for i in range(5):
        for y0 in (i * alt * 1.18, R.H - alt - i * alt * 1.18):
            a = r.integers(0, 5) + pas; q = P_[a % len(P_)] * (1 - x) + P_[(a + 1) % len(P_)] * x
            cv[int(y0):int(y0 + alt)] = q * (.45 if y0 < R.H / 2 else 1)
    return cv.clip(0, 255).astype(np.uint8)


def caixa_brilho(R, cv, x0, y0, x1, y1, cor, a=1., fundo=(24, 21, 19), r=26):
    m = Image.new("L", (R.W, R.H)); d = ImageDraw.Draw(m); d.rounded_rectangle((x0, y0, x1, y1), r * R.u, outline=255, width=max(2, int(3 * R.u))); m = np.array(m)
    i = Image.new("L", (R.W, R.H)); ImageDraw.Draw(i).rounded_rectangle((x0, y0, x1, y1), r * R.u, fill=255); i = np.array(i)[..., None] / 255.
    p = cv2.GaussianBlur(cv2.resize(m, (R.W // 4, R.H // 4), interpolation=cv2.INTER_AREA).astype(np.float32), (0, 0), 7 * R.u)
    g = cv2.resize(p, (R.W, R.H))[..., None] / 255 * 5
    cv[:] = np.clip(cv * (1 - i * a) + np.array(fundo) * i * a + (g * (1 - .6 * i) + m[..., None] / 255.) * rgb(cor) * a, 0, 255).astype(np.uint8)


def g_prompt(R, t, p):
    """caixa de comando digitada; a câmera abre e apaga; p: texto, dur (s de digitação)"""
    cv = np.zeros((R.H, R.W, 3), np.uint8); s = p.get("texto", "faça algo incrível"); d = p.get("dur", 1.5); q = cl(t / d)
    n = int(round(len(s) * q)); f = p.get("apaga"); a = 1 - cl((t - f) / .5) if f else 1.
    yy = np.linspace(0, 1, R.H // 8)[:, None]; xx = np.linspace(0, 1, R.W // 8)[None]
    on = np.clip((yy - .74 - .08 * np.sin(5 * xx + 1.6 * t) - .05 * np.sin(9 * xx - t)) / .2, 0, 1) ** 1.3 * (.55 + .45 * math.sin(2 * t) ** 2) * a
    cv[:] = np.clip(cv2.resize(on.astype(np.float32), (R.W, R.H))[..., None] * rgb(p.get("fundo", "#F02A10")), 0, 255)
    tam = min(60, .8 * R.W / R.u / (.6 * (len(s) + 5))); la = tam * R.u * .6; larg = la * (len(s) + 5); x0 = (R.W - larg) / 2; y = R.H * .5
    caixa_brilho(R, cv, x0, y - tam * R.u * 1.1, x0 + larg, y + tam * R.u * 1.1, p.get("cor", LARANJA), a)
    escreve(R, cv, ">", x0 + la, y, tam, p.get("cor", LARANJA), a=a); escreve(R, cv, s[:n], x0 + 3 * la, y, tam, "#FFFFFF", a=a)
    if q < 1 or int(t * 3) % 2 == 0:
        xc = x0 + 3 * la + n * la + 3 * R.u; h = tam * R.u * .62; cv2.rectangle(cv, (int(xc), int(y - h)), (int(xc + la * .85), int(y + h)), tuple(int(v * a) for v in (255, 208, 110)), -1)
    z = 1 + .6 * (1 - suave(cl((t - .1) / d))); xf = x0 + 3 * la + n * la
    return zoom(cv, z, x0 + larg * .5 if z < 1.01 else xf * (z - 1) / .6 + (x0 + larg / 2) * (1 - (z - 1) / .6), y, dx=(R.W / 2 - xf) * (z - 1) / .6)


CODIGO = ["def edita(clipes, musica):", "    bpm, inicio = batida(musica)", "    cortes = []", "    for i, c in enumerate(clipes):", "        t = inicio + i * 60 / bpm", "        q = round(t * fps)",
          "        cortes.append((c, q))", "    return monta(cortes)", "", "def palavra(tela, s, k):", "    z = 1 + 0.6 * (1 - k / 4) ** 2", "    cor = creme if k < 2 else laranja", "    cola(tela, s, z, cor)", "",
          "def grade(im, rampa):", "    g = cinza(im)", "    return rampa[g]", "", "def grao(im, forca):", "    r = normal(0, 1, im.shape)", "    return im + r * forca"]


def g_codigo(R, t, p):
    """editor de código rolando, com a linha atual marcada; p: linhas, titulo"""
    cv = np.zeros((R.H, R.W, 3), np.uint8); cv[:] = rgb(p.get("fundo", "#171513")); L = p.get("linhas", CODIGO); tam = p.get("tam", 30 if R.W <= R.H else 26); al = tam * R.u * 1.75
    at = t * p.get("vel", 9); n = int(R.H / al) + 2; des = at % 1; b = int(at); meio = n // 2; m = 54 * R.u
    for j in range(n):
        i = b + j; y = (j - des + .5) * al + al; s = L[i % len(L)]
        if j == meio: cv2.rectangle(cv, (0, int(y - al / 2)), (R.W, int(y + al / 2)), rgb("#5A3222"), -1)
        escreve(R, cv, str(i % 97 + 1).rjust(2), m * .6, y, tam * .8, "#6B625B")
        if s.strip():
            pal = s.split(); cor = "#FFB27D" if pal[0] in ("def", "for", "return", "if", "import", "class") else "#E9E3DA"
            escreve(R, cv, s.lstrip(), m * 2 + (len(s) - len(s.lstrip())) * tam * R.u * .6, y, tam, cor)
    cv2.rectangle(cv, (0, 0), (R.W, int(al)), rgb("#221F1C"), -1); escreve(R, cv, p.get("titulo", "edit.py"), m, al / 2, tam * .85, "#CFC7BC")
    return cv


def g_editor(R, t, p):
    """linha do tempo: agulha fixa, faixas correndo e a onda da música do próprio edit"""
    cv = np.zeros((R.H, R.W, 3), np.uint8); cv[:] = rgb("#1B1816"); pps = p.get("pps", 260) * R.u; t0 = p.get("de", 0) + t * p.get("vel", 1.); xc = R.W * .5
    y0 = R.H * .3; al = R.H * .075; X = lambda q: int(xc + (q - t0) * pps)
    escreve(R, cv, f"{int(t0) // 60:02d}:{int(t0) % 60:02d}:{int(t0 % 1 * R.fps):02d}", R.W / 2, y0 - al * 1.7, 60, p.get("cor", "#E8704A"), anc="c")
    cores = ["#2F5F66", "#6F4BB8", "#C8684A"]
    for i in range(3):
        y = int(y0 + i * al * 1.08)
        for j in range(len(R.corte) - 1):
            a, b = X(R.corte[j] / R.fps), X(R.corte[j + 1] / R.fps)
            if b < 0 or a > R.W: continue
            cv2.rectangle(cv, (a + 2, y), (b - 2, int(y + al)), tuple(int(v * (1 if j % 2 else .8)) for v in rgb(cores[i])), -1)
            c = R.cenas[j]; n = c.get("palavra") or c.get("logo_texto") or c.get("p", {}).get("titulo") or f"plano {j + 1}"
            if i == 1 and b - a > 90 * R.u: escreve(R, cv, str(n)[:16], a + 12 * R.u, y + al * .5, 24, "#FFFFFF", "sans")
    ya = y0 + 3.3 * al; h = al * 1.6; on = onda(R)
    cv2.rectangle(cv, (0, int(ya)), (R.W, int(ya + 2 * h)), rgb("#2A1A14"), -1)
    q = ((np.arange(0, R.W, 3) - xc) / pps + t0) * 200; v = on[np.clip(q.astype(int), 0, len(on) - 1)] * ((q >= 0) & (q < len(on)))
    for x, a in zip(range(0, R.W, 3), v): cv2.line(cv, (x, int(ya + h - a * h * .92)), (x, int(ya + h + a * h * .92)), rgb("#F08A62"), 2)
    for b in range(int((t0 - R.W / pps) / R.bat) - 1, int((t0 + R.W / pps) / R.bat) + 1):
        x = X(R.ini + b * R.bat); cv2.fillConvexPoly(cv, np.int32([(x - 8 * R.u, y0 - al * .5), (x + 8 * R.u, y0 - al * .5), (x, y0 - al * .25)]), rgb("#F5B04C"), cv2.LINE_AA)
    cv2.line(cv, (int(xc), int(y0 - al * .7)), (int(xc), int(ya + 2 * h)), rgb("#FF4B33"), max(2, int(4 * R.u)), cv2.LINE_AA)
    return cv


@lru_cache(2)
def _onda(arq, ini, dur):
    x = ler_audio(arq, ini, dur)[:, 0]; k = len(x) // 240
    e = np.abs(x[:k * 240]).reshape(k, 240).max(1); return e / (e.max() + 1e-6)


def onda(R):
    m = R.r.get("musica")
    if m: return _onda(R.arq(m), R.r.get("musica_ini", 0), R.n / R.fps)
    t = np.arange(int(R.n / R.fps * 200) + 1) / 200; f = ((t - R.ini) / R.bat) % 1
    return np.clip(np.exp(-f * 3) * .9 + .12 * rng(1).random(len(t)), 0, 1)


def quebra(R, s, nome, tam, larg):
    f = fonte(R.pasta, nome, tam * R.u); L, a = [], ""
    for w in s.split():
        if a and f.getlength(a + " " + w) > larg: L.append(a); a = w
        else: a = (a + " " + w).strip()
    return L + [a]


def g_titulo(R, t, p):
    """página editorial de layout fixo: só o conteúdo muda de uma para outra.
    p: tema papel|noite, sobre, titulo, data, corpo, itens [..], marca, logo, fundo (outra cena gerada)"""
    esc = p.get("tema", "papel") == "noite"; tinta, ac = ("#F7F3EA", "#E88A66") if esc else ("#14120F", "#CC6B49")
    if p.get("fundo"):
        cv = GERA[p["fundo"]](R, t, p.get("pf", {})); cv = (cv * p.get("escuro", .8)).astype(np.uint8); tinta = "#FFFFFF" if p.get("tema") != "papel" else tinta
    else:
        cv = np.zeros((R.H, R.W, 3), np.uint8); cv[:] = rgb("#121110" if esc else "#F0ECE3")
    W, u, cx = R.W, R.u, R.W / 2; m = W * .08; y = R.H * (.5 if p.get("itens") or p.get("corpo") else .56) - 160 * u
    if p.get("sobre"):
        for j, s in enumerate(quebra(R, p["sobre"], "serif", 40, W - 2 * m)): escreve(R, cv, s, cx, R.H * .1 + j * 54 * u, 40, tinta, "serif", anc="c")
    if p.get("itens"):
        y1 = y - 250 * u; pas = min(112, 560 / len(p["itens"])) * u
        for j, s in enumerate(p["itens"]):
            q = sai(cl((t - .1 - j * R.bat / 2 * .5) / .22)); x = -W * .4 + (cx + W * .4) * q; w = 300 * u; cor = ["#D9CEF0", "#F2BDB6", "#BFDCC6", "#BBD3EC", "#F6D79A"][j % 5]
            if q <= 0: continue
            yy = y1 + j * pas; cv2.rectangle(cv, (int(x - w), int(yy - pas * .36)), (int(x + w), int(yy + pas * .36)), rgb(cor), -1); cv2.rectangle(cv, (int(x - w), int(yy - pas * .36)), (int(x + w), int(yy + pas * .36)), rgb("#14120F"), max(1, int(2 * u)), cv2.LINE_AA)
            escreve(R, cv, s, x, yy, 40, "#14120F", "serif", anc="c", larg=2 * w - 20)
        y = y1 + len(p["itens"]) * pas + 130 * u
    elif p.get("logo"):
        im = imagem(R.arq(p["logo"])); cola(cv, im, cx, y - 170 * u, 130 * u / im.shape[0])
    if p.get("titulo"): escreve(R, cv, p["titulo"], cx, y, 150, tinta, "serif", anc="c", larg=W - 2 * m)
    if p.get("data"): escreve(R, cv, p["data"], cx, y + 120 * u, 34, ac, "mono", anc="c")
    y += 200 * u
    if p.get("marca"):
        s = txt(R.pasta, p["marca"], "sans", 58 * u, "#14120F" if not esc else "#FFFFFF", int(W - 2.6 * m), 700); q = suave(cl((t - .35) / .4)); w = s.shape[1] / 2 + 24 * u; h = 52 * u; yy = y + 20 * u
        cv2.rectangle(cv, (int(cx - w), int(yy - h)), (int(cx - w + 2 * w * q), int(yy + h)), rgb("#F6B48A" if not esc else "#B5522F"), -1) if q > 0 else None
        cola(cv, s, cx, yy); y += 130 * u
    if p.get("corpo"):
        cv2.line(cv, (int(m), int(y - 20 * u)), (int(W - m), int(y - 20 * u)), rgb(tinta), max(1, int(2 * u)))
        for j, s in enumerate(quebra(R, p["corpo"], "serif", 34, W - 2 * m)):
            if y + (j + 1) * 52 * u > R.H * .96: break
            escreve(R, cv, s, m, y + (j + .6) * 52 * u, 34, tinta, "serif")
    return cv


def curva(p):
    q = np.array(p["pontos"], float); return q[:, 0], q[:, 1]


def cartao_grafico(R, t, p):
    """gráfico que cresce com contador; p: titulo, rotulo, pontos [[x, y], ...], dur, destaque (x em que muda de cor)"""
    W, H = R.W, int(min(R.H, R.W * 1.25) * .72); cv = np.zeros((H, W, 3), np.uint8) + np.uint8([12, 11, 11]); u = R.u; x, y = curva(p)
    # anda pelos pontos: trechos de salto ganham tempo próprio
    q = cl(t / p.get("dur", 2.)); i = q * (len(x) - 1); X = np.interp(i, range(len(x)), x); Y = np.interp(i, range(len(x)), y)
    d = p.get("destaque", x[-1] + 1); quente = X >= d; ac = p.get("cor", "#F2622E")
    g0, g1, h0, h1 = W * .05, W * .93, H * .92, H * .36
    fx = lambda v: g0 + (g1 - g0) * (v - x[0]) / (x[-1] - x[0]); fy = lambda v: h0 - (h0 - h1) * (v - min(0, y.min())) / (max(y.max() * (1 if quente else .0) + Y * (0 if quente else 1.05), 1e-6) - min(0, y.min()))
    s = np.linspace(0, i, 240); sx, sy = np.interp(s, range(len(x)), x), np.interp(s, range(len(x)), y); pt = np.stack([fx(sx), fy(sy)], 1)
    ar = np.vstack([pt, [[pt[-1, 0], h0], [pt[0, 0], h0]]]); c2 = cv.copy(); cv2.fillPoly(c2, [np.int32(ar)], (40, 42, 58)); cv = cv2.addWeighted(cv, .4, c2, .6, 0)
    fr = sx < d; cv2.polylines(cv, [np.int32(pt[fr] * 8)], False, (235, 238, 250), max(2, int(5 * u)), cv2.LINE_AA, 3)
    if quente: cv2.polylines(cv, [np.int32(pt[max(0, fr.sum() - 1):] * 8)], False, rgb(ac), max(3, int(8 * u)), cv2.LINE_AA, 3)
    cv = halo(type("Q", (), dict(W=W // 8 * 8, H=H // 8 * 8, u=u)), cv[:H // 8 * 8, :W // 8 * 8], .5); H, W = cv.shape[:2]
    cv2.circle(cv, (int(pt[-1, 0]), int(pt[-1, 1])), int((9 if not quente else 16) * u), (255, 255, 255) if not quente else (255, 170, 90), -1, cv2.LINE_AA)
    escreve(R, cv, p.get("titulo", "TÍTULO DO GRÁFICO"), W * .05, H * .07, 34, "#FFFFFF", "sans", larg=W * .9)
    escreve(R, cv, f"{X:.0f}", W * .05, H * .2, 104, "#FFFFFF", "sans"); escreve(R, cv, f"{Y:.0f}", W * .47, H * .2, 104, ac if quente else "#AEB6D8", "sans")
    escreve(R, cv, p.get("rotulo", ""), W * .47, H * .3, 28, "#8D8A88", "sans", larg=W * .48)
    return cv


def g_grafico(R, t, p):
    cv = np.zeros((R.H, R.W, 3), np.uint8); g = cartao_grafico(R, t, p); y = (R.H - g.shape[0]) // 2; cv[y:y + g.shape[0], :g.shape[1]] = g; return cv


def g_painel(R, t, p):
    """painel denso em volta de uma cena central; p: titulo, centro, pc, medidas [[nome, de, ate, sufixo], ...]"""
    cen = GERA[p.get("centro", "globo")](R, t, p.get("pc", {})); W, H, u = R.W, R.H, R.u; cv = np.zeros((H, W, 3), np.uint8) + np.uint8([7, 7, 9])
    a, b = int(H * .075), int(H * .62); e = max(W / cen.shape[1], (b - a) / cen.shape[0]); c = zoom(cen, p.get("zoom", 1.) * 1.02); m = (H - (b - a)) // 2; cv[a:b] = c[m:m + b - a]
    lin, fr = (74, 74, 82), "#C9C9D2"; r = rng(p.get("semente", 1)); k = int(t * 12)
    for y in (a, b, int(H * .83)): cv2.line(cv, (0, y), (W, y), lin, max(1, int(2 * u)))
    cv2.rectangle(cv, (int(24 * u), int(a * .3)), (int(40 * u), int(a * .7)), (255, 255, 255), -1); escreve(R, cv, p.get("titulo", "PAINEL"), 58 * u, a * .5, 32, "#FFFFFF")
    escreve(R, cv, f"{t:06.3f}", W - 24 * u, a * .5, 26, fr, anc="d")
    # sinais soltos sobre a cena
    for j in range(4):
        x, y = W * (.12 + .7 * r.random()), a + (b - a) * (.12 + .7 * r.random())
        if t > j * .09: escreve(R, cv, f"x:{x:04.0f} y:{y + 3 * math.sin(4 * t + j):06.1f}", x, y, 20, "#FFFFFF", a=.8); cv2.rectangle(cv, (int(x - 18 * u), int(y - 7 * u)), (int(x - 6 * u), int(y + 7 * u)), (255, 255, 255), 1)
    y0, y1 = b, int(H * .83); c1, c2 = int(W * .42), int(W * .72)
    for x in (c1, c2): cv2.line(cv, (x, y0), (x, y1), lin, max(1, int(2 * u)))
    al = (y1 - y0) / 13; at = k // 2 % 11
    for j in range(12):
        s = CODIGO[(j + k // 6) % len(CODIGO)][:38]; y = y0 + (j + .9) * al
        if j == at: cv2.rectangle(cv, (0, int(y - al / 2)), (c1 - 3, int(y + al / 2)), (225, 225, 232), -1)
        if s.strip(): escreve(R, cv, s, 20 * u + (len(s) - len(s.lstrip())) * 9 * u, y, 18, "#101014" if j == at else fr)
    n = 20; v = .15 + .8 * np.abs(np.sin(np.arange(n) * .7 + r.random(n) + t * 5)) * (.4 + .6 * r.random(n)); lb = (c2 - c1 - 40 * u) / n
    for j in range(n): cv2.rectangle(cv, (int(c1 + 20 * u + j * lb), int(y1 - 24 * u - v[j] * (y1 - y0) * .42)), (int(c1 + 20 * u + (j + .7) * lb), int(y1 - 24 * u)), (210, 210, 220), -1)
    q = np.arange(60); on = np.stack([c1 + 20 * u + q / 59 * (c2 - c1 - 40 * u), y0 + (y1 - y0) * (.24 + .1 * np.sin(q * .5 + 9 * t) * np.sin(q * .13 + t))], 1); cv2.polylines(cv, [np.int32(on)], False, (255, 255, 255), max(1, int(3 * u)), cv2.LINE_AA)
    mt = rng(k // 3).random((9, 8)); lc = (W - c2 - 40 * u) / 8; hc = (y1 - y0 - 40 * u) / 9
    for i in range(9):
        for j in range(8): cv2.rectangle(cv, (int(c2 + 20 * u + j * lc), int(y0 + 20 * u + i * hc)), (int(c2 + 17 * u + (j + .85) * lc), int(y0 + 17 * u + (i + .85) * hc)), (int(40 + 215 * mt[i, j] ** 3),) * 3, -1)
    med = p.get("medidas") or [["quadro", 0, R.n, ""], ["bpm", R.r["bpm"], R.r["bpm"], ""], ["corte", 1, len(R.cenas), ""]]
    for j, (nome, de, ate, suf) in enumerate(med[:4]):
        x = W * (j + .5) / min(4, len(med)); vv = de + (ate - de) * cl(t / .8)
        escreve(R, cv, f"{vv:,.0f}{suf}".replace(",", "."), x, H * .885, 62, "#FFFFFF", "sans", anc="c"); escreve(R, cv, nome, x, H * .935, 24, fr, anc="c")
    return cv


def g_cor(R, t, p):
    cv = np.zeros((R.H, R.W, 3), np.uint8); cv[:] = rgb(p.get("cor", "#000000")); return cv


GERA = {k[2:]: v for k, v in list(globals().items()) if k.startswith("g_")}


# ---------- transições ----------
def decodifica(im, q, seed):
    """entrada digital: canais separados, linhas tremidas e trama; q de 1 (começo) a 0"""
    if q <= 0: return im
    h, w = im.shape[:2]; r = rng(seed); f = max(2, h // 90); des = (r.normal(0, 1, h // f + 1).repeat(f)[:h] * w * .03 * q).astype(np.float32); o = np.empty_like(im)
    yy, xx = np.mgrid[:h, :w].astype(np.float32); b = max(1, int(w * .028 * q)) | 1
    for c, s in enumerate((-1, 0, 1)):
        o[..., c] = cv2.blur(cv2.remap(im[..., c], xx + des[:, None] + s * w * .014 * q, yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), (b, 1))
    if q > .45: o[::max(2, h // 270)] = (o[::max(2, h // 270)] * .8).astype(np.uint8)
    return o


def fatias(im, q, seed):
    if q <= 0: return im
    r = rng(seed); o = im.copy(); h, w = im.shape[:2]
    for _ in range(int(4 + 10 * q)):
        y = r.integers(0, h - 8); a = r.integers(h // 120 + 2, h // 22); o[y:y + a] = np.roll(im[y:y + a], int(r.normal(0, .14 * w * q)), 1)
    return o


def liquido(im, f, t, seed=1):
    """deforma como tinta na água; f de 0 a 1"""
    if f <= .002: return im
    h, w = im.shape[:2]; y, x = np.mgrid[:h // 4, :w // 4].astype(np.float32) * 4; m = min(w, h); dx, dy = np.zeros_like(x), np.zeros_like(y); r = rng(seed)
    for i, e in enumerate((1, 2.1, 4.3, 8.)):
        a, b, c, d = r.random(4) * 6; A = m * .2 * f / e ** .85
        dx, dy = dx + A * np.sin(TAU * e * (y + dy) / m + a + 2 * t) * np.cos(TAU * e * .6 * (x + dx) / m + b), dy + A * np.sin(TAU * e * (x + dx) / m + c - 1.7 * t) * np.cos(TAU * e * .7 * (y + dy) / m + d)
    return cv2.remap(im, cv2.resize(np.float32(x + dx), (w, h)), cv2.resize(np.float32(y + dy), (w, h)), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


# duração em quadros a 30 fps
DUR = dict(corte=0, fusao=3, radial=5, borrao=5, chicote=6, circulo=4, liquido=9, digital=4, fatias=3, clarao=8)


def entra_fundo(R, tipo, k, d, im, ant, seed):
    q = (k + 1) / (d + 1)
    if tipo == "fusao": return cv2.addWeighted(borrao(ant(), int(14 * R.u * q) + 1), 1 - q, borrao(im, int(14 * R.u * (1 - q)) + 1), q, 0)
    if tipo == "radial": return radial(zoom(im, 1 + .5 * (1 - q) ** 2), .5 * (1 - q) ** 1.5)
    if tipo == "borrao": return borrao(im, int(150 * R.u * (1 - q) ** 1.5) + 1, seed % 2 == 0)
    if tipo == "chicote":
        s = suave(q); w = R.W; o = np.empty_like(im); x = int(w * s); a = ant()
        o[:, :w - x] = a[:, x:]; o[:, w - x:] = im[:, :x]; return borrao(o, int(170 * R.u * math.sin(math.pi * q)) + 1)
    if tipo == "circulo":
        m = np.zeros((R.H, R.W), np.uint8); cv2.circle(m, (int(R.W * .5), int(R.H * .55)), int(math.hypot(R.W, R.H) * .62 * q ** 1.3), 255, -1, cv2.LINE_AA)
        a = m[..., None] / 255.; return (ant() * (1 - a) + im * a).astype(np.uint8)
    if tipo == "liquido":
        a = liquido(ant(), q, k / 30, seed); b = liquido(im, 1 - q, k / 30, seed); return cv2.addWeighted(a, 1 - suave(q), b, suave(q), 0)
    return im


# ---------- quadro ----------
def fundo(R, i, k):
    """plano i no quadro k, já com câmera e cor"""
    c = R.cenas[i]; n = R.corte[i + 1] - R.corte[i]; kk = k + c["_k0"]; t = kk / R.fps; src = c.get("src", "gera:cor"); q = cl(k / max(1, n - 1), 0, 1.2)
    if src.startswith("gera:"):
        g = src[5:]
        if g not in GERA: raise SystemExit(f"cena gerada desconhecida: {g}. Há: {', '.join(sorted(GERA))}")
        im = GERA[g](R, t * c.get("vel", 1), c.get("p", {}))
    else:
        ts = t * c.get("vel", 1)
        if c.get("rampa"):                       # [velocidade no meio, nas pontas]: rápido-lento-rápido
            v0, v1 = c["rampa"]; T_ = max(n / R.fps, .01); f = lambda x: v0 * x + (v1 - v0) * T_ * (8 * (x / T_ - .5) ** 3 + 1) / 6; ts = f(t)
        falta = R.previa and not os.path.exists(os.path.join(R.pasta, src))
        a = src if falta else R.arq(src)
        im = lacuna(R, src) if falta else imagem(a)[..., :3] if a.lower().endswith((".png", ".jpg", ".jpeg", ".webp")) else cv2.cvtColor(R.video(src, c.get("ini", 0) + max(0, ts)), cv2.COLOR_BGR2RGB)
        im = foto(R, im, k, c, i) if c.get("moldura") else R.enquadra(im, c.get("foco", (.5, .5)))
        if c.get("rampa"): im = borrao(im, int(60 * R.u * abs(2 * q - 1) ** 3) + 1)
    z = c.get("zoom", [1.0, 1.04] if not src.startswith("gera:") else [1, 1]); e = z[0] + (z[1] - z[0]) * (sai(cl(q)) if c.get("zoom_curva") == "rapida" else q)
    if c.get("sai") == "radial":
        s = cl((k - n + 6) / 6); e *= 1 + 1.4 * s ** 2
    pul = c.get("pulso", 0)
    if pul: e *= 1 + pul * math.exp(-(((R.corte[i] + k) / R.fps - R.ini) / R.bat % 1) * 5)
    dx = dy = 0.
    if c.get("tremor"):
        f = c["tremor"] * R.u * math.exp(-k / 5); r = rng(R.corte[i] + k); dx, dy = r.normal(0, f, 2); e *= 1 + .012 * c["tremor"] / 20
    if abs(e - 1) > 1e-3 or dx: im = zoom(im, e, dx=dx, dy=dy)
    if c.get("sai") == "radial": im = radial(im, .7 * cl((k - n + 6) / 6) ** 2)
    if c.get("negativo"): im = 255 - im
    im = gradua(im, c.get("grade", R.r.get("grade")), c.get("tinta"))
    return im


def lacuna(R, nome):
    """no still, marca o lugar de um arquivo que ainda não existe"""
    cv = np.zeros((R.H, R.W, 3), np.uint8); yy, xx = np.mgrid[:R.H, :R.W]; cv[(xx + yy) // int(60 * R.u) % 2 == 0] = 52; cv[(xx + yy) // int(60 * R.u) % 2 == 1] = 78
    escreve(R, cv, nome, R.W / 2, R.H * .3, 60, "#FFFFFF", "sans", anc="c", larg=R.W * .8); return cv


def foto(R, im, k, c, i):
    """foto com moldura branca, caindo sobre a anterior (fundo borrado da própria foto)"""
    bg = cv2.resize(cv2.GaussianBlur(cv2.resize(R.enquadra(im), (R.W // 16, R.H // 16)), (0, 0), 5), (R.W, R.H)); bg = (bg * .45).astype(np.uint8); h, w = im.shape[:2]
    e = min(R.W * .78 / w, R.H * .66 / h); b = int(.035 * max(w, h)); m = np.zeros((h + 5 * b, w + 2 * b, 4), np.uint8); m[:] = (250, 247, 240, 255); m[b:b + h, b:b + w, :3] = im
    q = sai(cl(k / 5)); ang = c.get("giro", (-5, 4, -2, 6)[i % 4]); so = np.zeros_like(m); so[..., 3] = 120
    cola(bg, so, R.W / 2 + 16 * R.u, R.H / 2 + 22 * R.u, e, 1, ang); cola(bg, m, R.W / 2, R.H / 2, e * (1 + .35 * (1 - q)), 1, ang + 8 * (1 - q))
    return bg


def palavra(R, cv, c, k):
    """entra grande e creme, assenta laranja com brilho em 3 a 4 quadros"""
    s = c["palavra"]; q = sai(cl(k / 4)); quente = k < 2; W = R.W * c.get("larg", .92); nome = c.get("fonte", "serif"); cor = c.get("cor", LARANJA)
    im = txt(R.pasta, s, nome, 330 * R.u, CREME if quente else cor, int(W)); z = 1 + .55 * (1 - q) - .03 * cl(k / 30); y = R.H * c.get("y", .5)
    if c.get("brilho", True):
        g = im.copy(); g[..., :3] = rgb(cor); p = int(50 * R.u); g = cv2.copyMakeBorder(g, p, p, p, p, cv2.BORDER_CONSTANT); g[..., :3] = rgb(cor); g[..., 3] = np.clip(cv2.GaussianBlur(g[..., 3], (0, 0), 16 * R.u) * 1.5, 0, 255); cola(cv, g, R.W / 2, y, z, .8)
    cola(cv, im, R.W / 2, y, z)


def logo(R, cv, c, k):
    z = 1.
    if c.get("logo_degraus"):                    # cresce em degraus de meia batida
        N = max(1, round(c.get("bat", 1) * 2)); z = .35 + .65 * min(1, (int(k / R.fps / (R.bat / 2)) + 1) / N)
    im = txt(R.pasta, c["logo_texto"], c.get("logo_fonte", "sans"), c.get("logo_tam_px", 64) * R.u, "#FFFFFF", int(R.W * .8)) if c.get("logo_texto") else None
    if c.get("logo"):
        im = imagem(R.arq(c["logo"])).copy()
        if c.get("logo_branco", True): im[..., :3] = 255
        cola(cv, im, R.W / 2, R.H * c.get("logo_y", .5), z * min(c.get("logo_tam", .26) * R.W / im.shape[1], c.get("logo_alt", .1) * R.H / im.shape[0]))
    else:
        cola(cv, im, R.W / 2, R.H * c.get("logo_y", .5), z)


def contador(R, cv, c, k):
    """frase repetida com multiplicador; tempos em segundos do plano"""
    q = c["contador"]; t = k / R.fps; tt = q["tempos"]; n = sum(t >= a for a in tt)
    if n:
        s = f"“{q['texto']}”" + (f" {n}X" if n > 1 else ""); a = tt[n - 1]; z = 1 + .16 * (1 - sai(cl((t - a) / .13))); im = txt(R.pasta, s, "impacto", 104 * R.u, "#FFFFFF", int(R.W * .8)); so = im.copy(); so[..., :3] = 0
        for d in (4, 7): cola(cv, so, R.W / 2 + d * R.u, R.H * q.get("y", .5) + d * R.u, z)
        cola(cv, im, R.W / 2, R.H * q.get("y", .5), z)
    for s, a, b in q.get("vermelhas", []):
        if a <= t < b:
            z = 1 + .5 * (1 - sai(cl((t - a) / .13))); im = txt(R.pasta, s, "impacto", 128 * R.u, "#FF1414", int(R.W * .86)); so = im.copy(); so[..., :3] = 0; r = rng(k)
            cola(cv, so, R.W / 2 + 6 * R.u, R.H * (q.get("y", .5) + .13) + 6 * R.u, z); cola(cv, im, R.W / 2 + r.normal(0, 3) * R.u, R.H * (q.get("y", .5) + .13), z)


def reflexo(R, cv, f):
    """risco de luz horizontal que marca o corte"""
    y = np.arange(R.H)[:, None, None]; d = np.abs(y - R.H * .5) / R.u; x = np.linspace(-1, 1, R.W)[None, :, None]
    m = (np.exp(-d / 3) * 1.1 + np.exp(-d / 26) * .35) * (1 - .55 * np.abs(x)) * f
    a, b = int(R.H * .5 - 140 * R.u), int(R.H * .5 + 140 * R.u); cv[a:b] = np.clip(cv[a:b] + m[a:b] * np.array([255, 150, 80]), 0, 255)


def quadro(R, n):
    i = max(0, int(np.searchsorted(R.corte, n, "right")) - 1); i = min(i, len(R.cenas) - 1); c = R.cenas[i]; k = n - R.corte[i]; N = R.corte[i + 1] - R.corte[i]; t = k / R.fps
    tipo = c.get("entra", R.r.get("entra", "corte")) if i or c.get("entra") in ("digital", "fatias", "clarao", "radial", "borrao") else "corte"
    if tipo not in DUR: raise SystemExit(f"transição desconhecida: {tipo}. Há: {', '.join(DUR)}")
    d = min(round(DUR[tipo] * R.fps / 30), max(1, N - 1)); cv = fundo(R, i, k)
    if k < d and i: cv = entra_fundo(R, tipo, k, d, cv, lambda: fundo(R, i - 1, R.corte[i] - R.corte[i - 1] + k), i)
    elif k < d and tipo in ("radial", "borrao"): cv = entra_fundo(R, tipo, k, d, cv, None, i)
    cv = np.ascontiguousarray(cv)
    if c.get("escurece") or c.get("palavra"): cv = (cv * (1 - c.get("escurece", .62))).astype(np.uint8)
    if R.r.get("halo"): cv = halo(R, cv, R.r["halo"])
    if c.get("grafico"):
        g = c["grafico"]; q = t - g.get("desde", 0)
        if q > 0:
            im = cartao_grafico(R, q, g); a = suave(cl(q / g.get("surge", 1.))) * .97; h, w = im.shape[:2]; y = int((R.H - h) * g.get("y", .5)); cv[y:y + h, :w] = (cv[y:y + h, :w] * (1 - a) + im * a).astype(np.uint8)
    if c.get("reflexo") and k < 5: reflexo(R, cv, 1 - k / 5)
    if c.get("palavra"): palavra(R, cv, c, k)
    if c.get("logo") or c.get("logo_texto"): logo(R, cv, c, k)
    if c.get("contador"): contador(R, cv, c, k)
    if tipo == "digital" and k < d: cv = decodifica(cv, (1 - k / d) ** 1.3, n)
    if tipo == "fatias" and k < d: cv = fatias(cv, 1 - k / d, n)
    if tipo == "clarao" and k < d: cv = np.clip(cv + 255 * .92 * (1 - k / d) ** 2.2, 0, 255).astype(np.uint8)
    if c.get("sai") == "preto": cv = (cv * (1 - suave(cl((k - N * .45) / (N * .5))))).astype(np.uint8)
    cv = grao(cv, n, R.r.get("grao", 0))
    if R.r.get("rodape"):
        cv = np.ascontiguousarray(cv); escreve(R, cv, R.r["rodape"], R.W / 2, R.H * .9, 18, "#FFFFFF", "sans", .7, "c")
    return cv


# ---------- áudio ----------
def ler_audio(arq, ini=0., dur=None):
    q = sp.run(["ffmpeg", "-v", "error", "-ss", str(ini)] + (["-t", str(dur)] if dur else []) + ["-i", arq, "-vn", "-ac", "2", "-ar", "48000", "-f", "f32le", "-"], capture_output=True)
    x = np.frombuffer(q.stdout, np.float32).reshape(-1, 2).astype(np.float64)
    return x if len(x) else np.zeros((1, 2))


def audio(R, saida):
    """música (ou trilha própria) + voz dos planos com "audio": true + efeitos; -14 LUFS"""
    import som
    from scipy.io import wavfile
    SR = 48000; N = int(R.n / R.fps * SR); r = R.r; mix = np.zeros((N, 2)); voz = np.zeros((N, 2))
    T0 = R.quadro(r["musica_bat"]) / R.fps if r.get("musica_bat") else 0
    if r.get("musica"):
        x = ler_audio(R.arq(r["musica"]), r.get("musica_ini", 0), N / SR - T0); a = int(T0 * SR); x = x[:N - a]; mix[a:a + len(x)] += x / (np.sqrt((x ** 2).mean()) + 1e-6) * .16
    elif r.get("trilha", True):
        m = som.trilha(N, max(T0, R.ini), N / SR, r["bpm"]); mix += (m / (np.sqrt((m[np.abs(m) > 1e-4] ** 2).mean()) + 1e-6) * .16)[:, None]
    for i, c in enumerate(R.cenas):
        if c.get("audio") and not c["src"].startswith("gera:"):
            a = int(R.corte[i] / R.fps * SR); x = ler_audio(R.arq(c["src"]), c.get("ini", 0), (R.corte[i + 1] - R.corte[i]) / R.fps)[:N - a]; f = min(480, len(x)); x[:f] *= np.linspace(0, 1, f)[:, None]; x[len(x) - f:] *= np.linspace(1, 0, f)[:, None]; voz[a:a + len(x)] += x
    if np.abs(voz).max() > 1e-3:
        voz *= .16 / np.sqrt((voz[np.abs(voz).max(1) > .01] ** 2).mean()); e = np.convolve(np.abs(voz).max(1)[::480], np.ones(20) / 20, "same"); mix *= (1 - .65 * np.clip(np.interp(np.arange(N), np.arange(len(e)) * 480, e) / .06, 0, 1))[:, None]
    for q in r.get("sfx", []):
        b, nome = q[0], q[1]; g = q[2] if len(q) > 2 else .6
        if nome not in som.SFX: raise SystemExit(f"som desconhecido: {nome}. Há: {', '.join(som.SFX)}")
        y = som.SFX[nome](); a = int(R.quadro(b) / R.fps * SR)
        if nome == "riser": a -= len(y)          # termina na batida
        y = y[max(0, -a):]; a = max(0, a); y = y[:max(0, N - a)]; mix[a:a + len(y)] += (y * g * .5)[:, None]
    y = np.tanh((mix + voz) * 1.1); f = min(N, int(.25 * SR)); y[N - f:] *= np.linspace(1, 0, f)[:, None]
    wavfile.write(saida + ".0.wav", SR, (y * .7).astype(np.float32)); I = som.medir(saida + ".0.wav")[0]; g = -14 - I if I > -60 else 0
    for _ in range(3):
        sp.run(["ffmpeg", "-v", "error", "-y", "-i", saida + ".0.wav", "-af", f"volume={g:.2f}dB,aresample=192000,alimiter=limit=0.76:attack=3:release=70:level=false,aresample=48000", "-c:a", "pcm_s16le", saida], check=True)
        I, pico = som.medir(saida); g += -14 - I if I > -60 else 0
    os.remove(saida + ".0.wav"); print(f"áudio: {I} LUFS, pico {pico} dBTP")


# ---------- comandos ----------
def trecho(pasta, rot, a, b, saida):
    cv2.setNumThreads(1); R = Projeto(pasta, json.load(open(rot, encoding="utf8")))
    ff = sp.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{R.W}x{R.H}", "-r", str(R.fps), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
                   "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", saida], stdin=sp.PIPE)
    for n in range(a, b): ff.stdin.write(quadro(R, n).tobytes())
    ff.stdin.close(); assert ff.wait() == 0


def confere(R, video):
    """cada corte previsto precisa de um pico de diferença a no máximo 1 quadro; avisa excesso de clarões"""
    c = cv2.VideoCapture(video); F = []
    while True:
        ok, f = c.read()
        if not ok: break
        F.append(cv2.resize(f, (72, 72), interpolation=cv2.INTER_AREA).astype(np.float32))
    F = np.array(F); d = np.r_[0, np.abs(np.diff(F, axis=0)).mean((1, 2, 3))]; ruim = []
    for i, q in enumerate(R.corte[1:-1], 1):
        if R.cenas[i].get("segue") and not R.cenas[i - 1].get("palavra"): continue
        lento = R.cenas[i].get("entra", R.r.get("entra")) == "liquido"      # entra aos poucos
        pico = d[max(0, q - 1):q + (8 if lento else 2)].max(); antes = d[max(1, q - 5):q - 1]
        solto = len(antes) > 2 and antes.max() > .9 * pico and antes.max() > 2.5 * (np.median(antes) + .3)     # o pico veio antes: corte adiantado
        if pico < 1.5 * (np.median(antes) + .3) or solto: ruim.append((i + 1, q))
    L = F.mean((1, 2, 3)) / 255; s = np.diff(L); ev = [i for i in range(len(s)) if abs(s[i]) > .1]; inv = [ev[j] for j in range(len(ev)) if j == 0 or s[ev[j]] * s[ev[j - 1]] < 0]
    pior = max((sum(0 <= b - a < R.fps for b in inv) for a in inv), default=0) / 2
    print(f"quadros {len(F)}/{R.n} | cortes certos {len(R.corte) - 2 - len(ruim)}/{len(R.corte) - 2}" + (f" | rever plano, quadro: {ruim}" if ruim else ""))
    print(f"clarões por segundo no pior trecho: {pior:.1f}" + ("  <- acima de 3: reduza, há risco para pessoas fotossensíveis" if pior > 3 else ""))


def main():
    a = sys.argv
    for q in (sys.stdout, sys.stderr): q.reconfigure(encoding="utf-8")
    if len(a) == 7 and a[1] == "_trecho": return trecho(a[2], a[3], int(a[4]), int(a[5]), a[6])
    if len(a) < 5 or a[1] not in ("still", "render", "confere"): sys.exit(__doc__)
    R = Projeto(a[2], json.load(open(a[3], encoding="utf8")), a[1] == "still")
    if a[1] == "confere": return confere(R, a[4])
    if a[1] == "still":
        qs = [int(x) for x in a[5:]] or sorted({R.corte[i] + int((R.corte[i + 1] - R.corte[i]) * .6) for i in range(len(R.cenas))}); w = 270 if R.W <= R.H else 480; T_ = []
        for n in qs:
            im = cv2.resize(quadro(R, n), (w, int(w * R.H / R.W)), interpolation=cv2.INTER_AREA); cv2.putText(im, str(n), (5, 18), 0, .55, (0, 0, 0), 3); cv2.putText(im, str(n), (5, 18), 0, .55, (255, 240, 0), 1); T_.append(im)
        co = 6 if R.W <= R.H else 4
        while len(T_) % co: T_.append(T_[0] * 0)
        cv2.imencode(".jpg", cv2.cvtColor(np.vstack([np.hstack(T_[i:i + co]) for i in range(0, len(T_), co)]), cv2.COLOR_RGB2BGR), [1, 90])[1].tofile(a[4]); return print("folha:", a[4])
    for n in {c["src"] for c in R.cenas if c["src"].lower().endswith((".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"))}: constante(R.arq(n), R.fps)
    np_ = int(a[5]) if len(a) > 5 else 3; b = np.linspace(0, R.n, np_ + 1).astype(int); base = os.path.splitext(a[4])[0]; P = []
    for i in range(np_): P.append(sp.Popen([sys.executable, os.path.abspath(__file__), "_trecho", a[2], a[3], str(b[i]), str(b[i + 1]), f"{base}.p{i}.mp4"]))
    if any([p.wait() for p in P]): sys.exit("um trecho falhou; veja a mensagem acima (se for memória, use menos processos)")
    audio(R, base + ".wav"); open(base + ".txt", "w", encoding="utf8").write("".join(f"file '{os.path.basename(base)}.p{i}.mp4'\n" for i in range(np_)))
    sp.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", base + ".txt", "-i", base + ".wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", a[4]], check=True)
    for q in [base + ".wav", base + ".txt"] + [f"{base}.p{i}.mp4" for i in range(np_)]: os.remove(q)
    print(f"pronto: {a[4]} ({R.n / R.fps:.1f} s, {len(R.cenas)} planos)")


if __name__ == "__main__":
    main()
