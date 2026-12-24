"""Cenas próprias para o edits.py. Copie para a pasta do projeto com o nome cenas.py:
cada função g_nome(R, t, p) vira "src": "gera:nome". Devolva RGB uint8 de R.H x R.W.
R.u = escala (1 em 1080 px), R.bat = segundos por batida, t = segundos desde o começo do plano, p = "p" do roteiro.
"""
import math
import numpy as np, cv2
from edits import vazio, pontos, acende, escreve, gira, rgb, rng, cl, sai


def g_estrada(R, t, p):
    """pôr do sol listrado e estrada correndo"""
    cv = np.zeros((R.H, R.W, 3), np.uint8); hz = int(R.H * .46); y = np.linspace(0, 1, hz)[:, None, None]
    cv[:hz] = (np.array([22, 9, 8]) * (1 - y) + np.array([214, 104, 48]) * y ** 2.2)
    c = (int(R.W * .5), int(hz * .8)); r = int(170 * R.u); cv2.circle(cv, c, r, (255, 226, 170), -1, cv2.LINE_AA)
    for i in range(5): a = int(c[1] + r * (.05 + .17 * i)); cv2.rectangle(cv, (c[0] - r, a), (c[0] + r, a + int((4 + 3 * i) * R.u)), (190, 92, 46), -1)
    cv[hz:] = (16, 11, 10); f = R.H - hz
    P = lambda x, z: (int(R.W / 2 + x * R.W * .5 / z), int(hz + f * .55 / z))
    for x, cor in ((-1.5, "#F4E9DA"), (1.5, p.get("cor", "#FF8A47"))): cv2.fillConvexPoly(cv, np.int32([P(x - .05, 30), P(x + .05, 30), P(x + .05, .5), P(x - .05, .5)]), rgb(cor), cv2.LINE_AA)
    for i in range(14):
        z = i * 1.4 - (t * p.get("vel", 9)) % 1.4 + .5; cv2.fillConvexPoly(cv, np.int32([P(-.035, z + .6), P(.035, z + .6), P(.035, z), P(-.035, z)]), (245, 235, 220), cv2.LINE_AA)
    return cv


def g_ondas(R, t, p):
    """relevo de linhas que pula na batida"""
    acc = vazio(R); h, w = acc.shape[:2]; pul = .35 + math.exp(-((t / R.bat) % 1) * 3.5); x = np.linspace(-1, 1, 900); cor = np.array(rgb(p.get("cor", "#FFFFFF"))) / 255; topo = np.full(900, 1e9)
    for i in range(46, -1, -1):                 # da frente para o fundo, escondendo o que fica atrás
        k = i / 46; y = np.sin(9 * x + i * .7 + 2 * t) * np.sin(4.1 * x - i * .45 + t) + .6 * np.sin(17 * x + i * 1.9 - 3 * t)
        yy = h * (.3 + .42 * k) - np.abs(y) * np.exp(-(x * 2.4) ** 2) * h * .12 * pul; vis = yy < topo; topo = np.minimum(topo, yy)
        pontos(acc, (w / 2 + x * w * .44)[vis], yy[vis], .25 + .6 * k, cor)
    return acende(R, acc, 1.4)


def g_chuva(R, t, p):
    """colunas de letras caindo; p: texto, cor"""
    cv = np.zeros((R.H, R.W, 3), np.uint8); s = p.get("texto", "RITMO"); al = 44 * R.u; r = rng(3); n = int(R.H / al) + 2
    for j in range(int(R.W / (al * .9)) + 1):
        v, f, m = r.uniform(9, 22), r.random() * n, r.integers(7, 18)
        ca = int(f + t * v) % (n + m)
        for i in range(m):
            q = ca - i
            if 0 <= q < n: escreve(R, cv, s[(q + j) % len(s)], j * al * .9 + al * .3, q * al, 34, "#FFFFFF" if i == 0 else p.get("cor", "#FF8A47"), a=(1 - i / m) ** 1.4)
    return cv
