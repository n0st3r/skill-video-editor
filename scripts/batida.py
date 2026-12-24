"""Acha o andamento, a primeira batida e o drop de uma música.

  python batida.py musica.(mp3|wav|mp4) [bpm]

Imprime candidatos e grava musica.batida.json {"bpm", "inicio", "drop"}. Use os valores no roteiro do edits.py.
Passe o bpm se souber: o resto é medido em volta dele. Confira de ouvido: metade ou dobro do andamento
encaixa igual; escolha o que dá cortes no ritmo que você quer.
"""
import sys, json, os, subprocess as sp
import numpy as np
SR, HOP = 22050, 256


def envelopes(arq):
    x = np.frombuffer(sp.run(["ffmpeg", "-v", "error", "-i", arq, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                             capture_output=True, check=True).stdout, np.float32)
    n = (len(x) - 1024) // HOP
    if n < 200:
        sys.exit("áudio curto demais ou sem som")
    q = np.lib.stride_tricks.sliding_window_view(x, 1024)[::HOP][:n] * np.hanning(1024)
    M = np.log1p(200 * np.abs(np.fft.rfft(q, axis=1)) / 256)
    d = np.maximum(np.diff(M, axis=0), 0)
    def limpa(e):
        e = np.maximum(e - np.convolve(e, np.ones(43) / 43, "same"), 0)
        return np.minimum(e / (np.percentile(e, 98) + 1e-9), 1)
    return x, limpa(d.sum(1)), limpa(d[:, 1:8].sum(1))     # tudo; só graves (20 a 150 Hz)


T0 = 512 / SR      # centro da primeira janela


def pente(e, bpm):
    """força média da grade, para cada fase possível"""
    P = 60 / bpm * SR / HOP
    k = np.arange(int((len(e) - 2) / P))
    f = np.arange(0, P, .5)
    i = f[:, None] + k * P
    j = np.clip(i.astype(int), 0, len(e) - 2); r = i - j
    v = e[j] * (1 - r) + e[j + 1] * r
    m = v.mean(1)
    return m.max() / (e.mean() + 1e-9), f[m.argmax()]


def analisa(arq, dado=None):
    x, tudo, grave = envelopes(arq)
    som = np.nonzero(np.abs(x) > .01)[0]
    fim = min(len(tudo), int(som[-1] / HOP)) if len(som) else len(tudo)
    tudo, grave = tudo[:fim], grave[:fim]
    suave = lambda e: np.convolve(e, [.25, .5, 1, .5, .25], "same")
    e = suave(tudo) + 1.5 * suave(grave)
    faixa = np.arange(dado - 1.5, dado + 1.5, .05) if dado else np.arange(70, 181, .1)
    nota = [(pente(e, b)[0] * np.exp(-.5 * (np.log2(b / 120) / 1.4) ** 2 if not dado else 0), b) for b in faixa]
    cand = []
    for s, b in sorted(nota, reverse=True):
        if all(abs(b - c[1]) > 4 for c in cand):
            cand.append((s, b))
        if len(cand) == 5:
            break
    bpm = cand[0][1]
    bpm = max(np.arange(bpm - .3, bpm + .3, .02), key=lambda b: pente(e, b)[0])
    p = 60 / bpm; ef = suave(grave) + .6 * suave(tudo)
    fase = (pente(ef, bpm)[1] * HOP / SR + T0) % p
    # música com caixa forte engana a fase em meia batida: compara as duas e avisa
    def forca(f):
        i = ((f + np.arange(int((len(ef) * HOP / SR - f) / p)) * p - T0) * SR / HOP).round().astype(int); return ef[i[(i >= 0) & (i < len(ef))]].mean()
    outra = (fase + p / 2) % p; duvida = forca(outra) > .6 * forca(fase)
    # drop: maior salto de energia grave entre o segundo anterior e o seguinte
    g = np.abs(x[:len(x) // HOP * HOP].reshape(-1, HOP)).mean(1); w = int(1.0 * SR / HOP)
    c = np.cumsum(np.r_[0, g]); i = np.arange(w, len(g) - w)
    salto = np.log((c[i + w] - c[i] + .02) / (c[i] - c[i - w] + .02)) if len(i) else np.zeros(1)
    t = (i[salto.argmax()] * HOP / SR) if len(i) else 0
    drop = fase + max(0, round((t - fase) / p)) * p
    return dict(bpm=round(float(bpm), 2), inicio=round(float(fase), 3), drop=round(float(drop), 3)), cand, (round(float(outra), 3) if duvida else None)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    r, cand, outra = analisa(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else None)
    json.dump(r, open(os.path.splitext(sys.argv[1])[0] + ".batida.json", "w"))
    print(r, "| 1 batida =", round(60 / r["bpm"], 3), "s")
    if outra is not None:
        print(f"a batida pode estar em inicio={outra} (meia batida de diferença): faça uma prévia curta e escute")
    print("candidatos:", ", ".join(f"{b:.1f} ({s:.2f})" for s, b in cand))
