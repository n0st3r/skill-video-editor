"""Efeitos sonoros e trilha sintetizados, voz tratada e mistura em -14 LUFS.

  python som.py pasta som.json video_entrada.mp4 saida.mp4

pasta: saída do preparar.py (audio.wav); words.json opcional (nivela palavras baixas).
som.json:
  {"trilha": {"ini": 0, "fim": 30, "bpm": 150},          (ou null)
   "sfx": [[tempo_s, "nome", ganho, pan], ...]}          (ganho e pan opcionais)
Nomes: whoosh impacto boom pop clique tecla notificacao vidro explosao riser
       digital arranhada bipe
"""
import sys, os, re, json, subprocess as sp
import numpy as np
from scipy.signal import butter, sosfilt
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.io import wavfile

SR = 48000
r = np.random.default_rng(9)
T = lambda D: np.arange(int(D * SR)) / SR
ru = lambda n: r.standard_normal(n)
bp = lambda x, l, h: sosfilt(butter(2, [l, h], "band", fs=SR, output="sos"), x)
lp = lambda x, h: sosfilt(butter(2, h, "low", fs=SR, output="sos"), x)
hp = lambda x, l: sosfilt(butter(2, l, "high", fs=SR, output="sos"), x)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)


# ---------- efeitos ----------
def whoosh(D=.4, l=300, h=5000, pk=.6):
    m = int(D * SR); t = np.linspace(0, 1, m); w = ru(m); mid = (l * h) ** .5
    e = np.where(t < pk, (t / pk) ** 2.2, ((1 - t) / (1 - pk)) ** 1.8); q = np.clip(e * 1.2, 0, 1)
    return (bp(w, l, mid) * (1 - q * .6) + bp(w, mid, h) * q) * e * .9


def boom(D=1.1, q=34):
    x = T(D); return np.tanh(1.7 * np.sin(2 * np.pi * (q * x + 4.8 * (1 - np.exp(-x * 13))))) * np.exp(-x * 3.2) * np.minimum(1, x * 300)


def impacto(D=1.4, q=36):
    x = T(D); w = ru(len(x))
    return np.tanh((1.6 * np.sin(2 * np.pi * (q * x + 5.2 * (1 - np.exp(-x * 9)))) * np.exp(-x * 3) + 2.2 * lp(w, 260) * np.exp(-x * 4)
                    + .7 * bp(w, 300, 3400) * np.exp(-x * 10) + .5 * hp(w, 3500) * np.exp(-x * 60)) * np.minimum(1, x * 1200) * 1.25)


def pop(q=520):
    x = T(.11); return np.sin(2 * np.pi * (q * x + 3600 * x * x)) * np.exp(-x * 40) * np.minimum(1, x * 900)


def clique():
    m = int(.02 * SR); return bp(ru(m), 1500, 6500) * np.exp(-np.arange(m) / m * 5)


def tecla():
    x = T(.04); return (bp(ru(len(x)), 1200, 5200) * .8 + .5 * np.sin(2 * np.pi * r.uniform(160, 240) * x)) * np.exp(-x * 130)


def notificacao(D=.7):
    x = T(D); return sum(np.sin(2 * np.pi * f * x) * np.exp(-x * (7 + i * 2)) for i, f in enumerate((1319, 1976))) / 2 * np.minimum(1, x * 700)


def vidro(D=1.1, k=70):
    m = int(D * SR); y = np.zeros(m)
    for _ in range(k):
        c = int(r.gamma(1.3, .10) * SR); z = T(r.uniform(.05, .25))
        w = np.sin(2 * np.pi * r.uniform(2200, 8200) * z) * np.exp(-z * r.uniform(18, 60)) * r.uniform(.1, .6)
        if c < m:
            y[c:c + len(w[:m - c])] += w[:m - c]
    y[:2400] += bp(ru(2400), 2000, 11000) * np.linspace(1, 0, 2400)
    return y * .6


def explosao(D=1.8):
    x = T(D); w = ru(len(x)); cr = np.repeat(r.random(len(x) // 240 + 1) ** 7, 240)[:len(x)]
    o = 2.6 * lp(w, 190) * np.exp(-x * 2.6) + 1.3 * bp(w, 180, 1400) * np.exp(-x * 4.2) + .7 * bp(w, 1400, 7000) * np.exp(-x * 11) + .8 * bp(ru(len(x)), 900, 6000) * cr * np.exp(-x * 2.4)
    return np.tanh((o + 1.3 * np.sin(2 * np.pi * (33 * x + 6 * (1 - np.exp(-x * 8)))) * np.exp(-x * 2.8)) * np.minimum(1, x * 900) * 1.1)


def riser(D=1.5, f1=900):
    x = np.linspace(0, 1, int(D * SR))
    return (bp(ru(len(x)), 400, 7000) * .5 + .2 * np.sin(2 * np.pi * np.cumsum(180 + 2 * f1 * x ** 2) / SR)) * x ** 2.4


def digital(D=.2):
    m = int(D * SR); passo = SR // 60
    f = np.repeat(r.uniform(200, 3200, m // passo + 1), passo)[:m]
    return np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * .35 * np.repeat(r.random(m // passo + 1) > .3, passo)[:m]


def bipe(D=.09):
    x = T(D); return np.sin(2 * np.pi * 1200 * x) * np.minimum(1, x * 300) * np.clip((D - x) * 300, 0, 1) * .6


def arranhada(trecho):
    """o próprio som indo para trás e para a frente, como disco"""
    if len(trecho) < SR:
        trecho = np.pad(trecho, (SR - len(trecho), 0))
    s = trecho[-SR:]; t = T(.19)
    u = np.interp(t, [0, .045, .085, .13, .187], [0, .16, .03, .20, .34]); pos = SR - 1 - u * SR
    vel = np.abs(np.gradient(u)) * SR
    return np.interp(np.clip(pos, 0, SR - 1), np.arange(SR), s) * np.clip(vel * .55, 0, 1.3)


SFX = dict(whoosh=whoosh, impacto=impacto, boom=boom, pop=pop, clique=clique, tecla=tecla, notificacao=notificacao,
           vidro=vidro, explosao=explosao, riser=riser, digital=digital, bipe=bipe)


# ---------- trilha ----------
def trilha(N, ini, fim, bpm=150):
    """batida original em fá menor: bumbo, palma, chimbal, 808 e sino; 4 tempos por compasso"""
    mus = np.zeros(N); p16 = 60 / bpm / 4
    def bota(t, y, g):
        i = int(t * SR)
        if 0 <= i < N:
            y = y[:N - i]; mus[i:i + len(y)] += y * g
    t = T(.42); kick = np.tanh(2.1 * np.sin(2 * np.pi * (47 * t + 6.4 * (1 - np.exp(-t * 34)))) * np.exp(-t * 7.5)) * .9
    t = T(.26); palma = sum(np.where(t >= d, bp(ru(len(t)), 850, 6500) * np.exp(-np.maximum(t - d, 0) * (210 if j < 3 else 19)), 0) for j, d in enumerate((0, .011, .022, .031))) * .8
    t = T(.08); chim = hp(ru(len(t)), 7600) * np.exp(-t / .045 * 3.2)
    def grave(m, D):
        t = T(D); ph = 2 * np.pi * np.cumsum(hz(m) * (1 + .9 * np.exp(-t * 42))) / SR
        return np.tanh(3 * np.sin(ph) * np.exp(-t * 1.15)) * .62 * np.minimum(1, t * 500) * np.clip((D - t) * 45, 0, 1)
    def sino(m):
        t = T(.42); f = hz(m); y = np.sign(np.sin(2 * np.pi * f * t)) * .5 + np.sign(np.sin(2 * np.pi * f * 1.504 * t)) * .42
        return np.tanh(bp(y, f * .8, min(9000, f * 5.5)) * 1.6) * (np.exp(-t * 7.5) * .75 + np.exp(-t * 34) * .5)
    baixo = (29, 29, 25, 27)
    mel = ({0: 77, 2: 77, 3: 80, 6: 77, 8: 84, 10: 82, 11: 80, 14: 79}, {0: 77, 2: 77, 3: 80, 6: 77, 8: 85, 10: 84, 12: 80, 14: 82},
           {0: 77, 2: 77, 3: 80, 6: 77, 8: 84, 10: 82, 11: 80, 14: 77}, {0: 75, 2: 75, 3: 79, 6: 75, 8: 82, 10: 80, 12: 79, 14: 75})
    for s in range(int((fim - ini) / p16)):
        t0 = ini + s * p16; p = s % 16; bar = (s // 16) % 4
        if p in (0, 3, 6, 10, 12): bota(t0, kick, .9)
        if p in (4, 12): bota(t0, palma, .5)
        bota(t0, chim, .15 if p % 4 == 0 else .08)
        if p in (0, 6, 10): bota(t0, grave(baixo[bar], {0: 6, 6: 4, 10: 6}[p] * p16), .5)
        if p in mel[bar]: bota(t0, sino(mel[bar][p]), .16)
    f = int(.05 * SR); i, j = int(ini * SR), min(N, int(fim * SR))
    if j - i > 2 * f:
        mus[i:i + f] *= np.linspace(0, 1, f); mus[j - f:j] *= np.linspace(1, 0, f)
    mus[:i] = 0; mus[j:] = 0
    return mus


def ler(arq, filtro=None):
    cmd = ["ffmpeg", "-v", "error", "-i", arq] + (["-af", filtro] if filtro else []) + ["-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(sp.run(cmd, capture_output=True, check=True).stdout, np.float32).astype(np.float64)


def voz_tratada(arq):
    cru = ler(arq)
    v = ler(arq, "highpass=f=85,afftdn=nr=11:nf=-40,equalizer=f=280:t=q:w=1:g=-2,equalizer=f=3300:t=q:w=1.2:g=3,"
                 "acompressor=threshold=-22dB:ratio=3.2:attack=5:release=110,deesser=i=0.25")
    m = min(20 * SR, len(cru), len(v)); L = 1 << (2 * m - 1).bit_length()
    c = np.fft.irfft(np.fft.rfft(v[:m], L) * np.conj(np.fft.rfft(cru[:m], L)), L)
    atraso = int(np.abs(c[:SR // 5]).argmax())     # o afftdn atrasa a voz
    v = np.pad(v[atraso:], (0, max(0, len(cru) - len(v) + atraso)))[:len(cru)]
    return v


def nivelar(v, palavras):
    """levanta só as palavras ditas bem mais baixo que a mediana"""
    nv = []
    for _, a, b in palavras:
        s = v[int(a * SR):int(min(b, a + .7) * SR)]; k = len(s) // 800
        nv.append(np.percentile(20 * np.log10(np.sqrt((s[:k * 800].reshape(k, 800) ** 2).mean(1)) + 1e-6), 88) if k else -20.)
    md = float(np.median(nv)); g = np.zeros(len(v) // 480 + 2)
    for (w, a, b), q in zip(palavras, nv):
        db = float(np.clip(md - 4.5 - q, 0, 10))
        if db > 1.5:
            i, j = max(0, int((a - .1) * 100)), int((b + .03) * 100) + 1
            g[i:j] = np.maximum(g[i:j], db)
    g = gaussian_filter1d(g, 2.2)
    return v * 10 ** (np.interp(np.arange(len(v)), np.arange(len(g)) * 480, g) / 20)


def medir(arq):
    q = sp.run(["ffmpeg", "-hide_banner", "-i", arq, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", q)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", q)[-1])


def main():
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    pasta, cfg, video, saida = sys.argv[1:]
    cfg = json.load(open(cfg, encoding="utf8"))
    v = voz_tratada(f"{pasta}/audio.wav"); N = len(v)
    p = f"{pasta}/words.json"
    if os.path.exists(p):
        v = nivelar(v, json.load(open(p, encoding="utf8")))
    g = np.sqrt((v[np.abs(v) > .02] ** 2).mean()) if (np.abs(v) > .02).any() else .1
    v = np.tanh(v * float(np.clip(.14 / g, .5, 2.6)) * 1.15) / 1.15

    efx = np.zeros((N, 2))
    for item in cfg.get("sfx", []):
        t, nome = item[0], item[1]
        ganho = item[2] if len(item) > 2 else .6
        pan = item[3] if len(item) > 3 else 0.
        i = int(t * SR)
        if nome == "arranhada":
            y = arranhada(v[max(0, i - SR):i])
        elif nome in SFX:
            y = SFX[nome]()
        else:
            sys.exit(f"efeito desconhecido: {nome}. Há: {', '.join(SFX)}, arranhada")
        if 0 <= i < N:
            y = y[:N - i]
            efx[i:i + len(y), 0] += y * ganho * min(1, 1 - pan); efx[i:i + len(y), 1] += y * ganho * min(1, 1 + pan)
    efx = np.tanh(efx * .85) / .85 * .6

    mus = np.zeros(N)
    t = cfg.get("trilha")
    if t:
        mus = trilha(N, t.get("ini", 0), t.get("fim", N / SR), t.get("bpm", 150))
        if (np.abs(mus) > 1e-4).any():
            mus = np.tanh(mus * .17 / np.sqrt((mus[np.abs(mus) > 1e-4] ** 2).mean())) / 1.1
    # a trilha e os efeitos abaixam sob a voz
    e = np.sqrt(np.convolve(v ** 2, np.ones(3840) / 3840, "same"))
    e = gaussian_filter1d(maximum_filter1d(e[::480], 27), 5)
    e = np.clip(np.interp(np.arange(N), np.arange(len(e)) * 480, e) / .085, 0, 1)
    mus = mus * (1 - .72 * e) * 10 ** (-2.2 / 20)
    efx *= (1 - .45 * e)[:, None]
    y = v[:, None] + efx + mus[:, None]
    y[-7200:] *= np.linspace(1, 0, min(7200, N))[:, None]

    base = saida + ".mix"
    wavfile.write(base + "0.wav", SR, (y * .7).astype(np.float32))
    I, _ = medir(base + "0.wav"); ganho = -14 - I
    for _ in range(3):
        sp.run(["ffmpeg", "-v", "error", "-y", "-i", base + "0.wav", "-af",
                f"volume={ganho:.2f}dB,aresample=192000,alimiter=limit=0.76:attack=3:release=70:level=false,aresample=48000",
                "-c:a", "pcm_s16le", base + ".wav"], check=True)
        I, pico = medir(base + ".wav"); ganho += -14 - I
    sp.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-i", base + ".wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
            "-af", "apad", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", saida], check=True)
    os.remove(base + "0.wav"); os.remove(base + ".wav")
    print(f"pronto: {saida} | {I} LUFS, pico {pico} dBTP")


if __name__ == "__main__":
    main()
