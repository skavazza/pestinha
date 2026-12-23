"""
GRAFO - o desenho do cérebro em 3D: quais ligações viram linha e como girar os pontos.

A rede tem 16 mil sinapses; todas juntas viram um borrão. Aqui se escolhem as principais, para o
monitor neural (ui/grafo.py) e para a página docs/cerebro.html. As posições dos neurônios estão
em grafo_posicoes.py, calculadas por ferramentas/gerar_cerebro.py.
"""

import numpy as np

from .nervous_system import CONNECTIONS

GIRO, INCLINA = -1.05, -0.28    # vista inicial, em radianos: meio de lado, um pouco de cima
CAMERA = 4.0                    # distância da câmera, em raios do cérebro: menor = mais perspectiva


def projetar(pontos, giro, inclina):
    """Gira pontos N x 3 e projeta na tela: devolve (x e y com y para baixo, aumento pela proximidade, profundidade)."""
    x, y, z = np.asarray(pontos, dtype=float).T
    cg, sg, ci, si = np.cos(giro), np.sin(giro), np.cos(inclina), np.sin(inclina)
    fundo = z * cg - x * sg
    prof = y * si + fundo * ci
    aumento = CAMERA / (CAMERA + prof)
    return np.stack([(x * cg + z * sg) * aumento, -(y * ci - fundo * si) * aumento], 1), aumento, prof


def ligacoes(brain):
    """De cada população que alimenta um neurônio, a sinapse mais forte. Devolve pares (de, para), M x 2."""
    forca = np.abs(brain.W_base).sum(1)
    pares = set()
    for pre, pos, _peso, _densidade in CONNECTIONS:
        a, b = brain.pool(pre), brain.pool(pos)
        bloco = np.abs(brain.W_base[a["start"]:a["start"] + a["n"], b["start"]:b["start"] + b["n"]])
        nota = bloco * forca[a["start"]:a["start"] + a["n"], None]      # favorece os neurônios mais ligados
        for j in range(b["n"]):
            i = int(nota[:, j].argmax())
            if bloco[i, j] > 0:
                pares.add((a["start"] + i, b["start"] + j))
    com_saida = {i for i, _j in pares}
    for i in range(brain.N):
        if i not in com_saida and forca[i] > 0:
            pares.add((i, int(np.abs(brain.W_base[i]).argmax())))
    return np.array(sorted(pares))


def aprendidas(brain, quantas=6):
    """As ligações que o carinho e as broncas mudaram, nas associações mais fortes. Pares (de, para), possivelmente nenhum."""
    pares = []
    for canal, alvo, _peso in brain.learned_summary(quantas):
        a, b = brain.pool(canal), brain.pool(alvo)
        mascara = brain.plastic_masks[(canal, alvo)]
        for j in range(b["n"]):
            i = int(mascara[:, j].argmax())
            if mascara[i, j] > 0:
                pares.append((a["start"] + i, b["start"] + j))
    return np.array(pares, dtype=int).reshape(-1, 2)
