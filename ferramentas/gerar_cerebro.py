"""
Gera docs/cerebro.html (a ilustração animada do cérebro) e as posições dos neurônios que o monitor neural usa.

    python ferramentas/gerar_cerebro.py

Rode de novo sempre que mexer em pestinha/core/nervous_system.py ou nos personagens (pets/*.json).
O desenho e a simulação em JavaScript ficam em ferramentas/cerebro_modelo.html. A página não usa a internet
e não leva nada da memória dos seus pets: a rede é a de um pet recém-criado.
A ideia do cérebro em 3D, com grupos por região, veio do Brain Atlas (github.com/colorpulse6/brain-atlas, licença MIT).
"""
import base64
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import numpy as np  # noqa: E402

from pestinha import config  # noqa: E402
from pestinha.core import grafo, nervous_system as ns  # noqa: E402
from pestinha.paths import Paths  # noqa: E402
from pestinha.ui.rotulos import nome_canal  # noqa: E402

PETS = ("kraken", "bryan", "jorge")
MODELO = Path(__file__).with_name("cerebro_modelo.html")
SAIDA = RAIZ / "docs" / "cerebro.html"
POSICOES = RAIZ / "pestinha" / "core" / "grafo_posicoes.py"


def b64(valores, tipo):
    return base64.b64encode(np.asarray(valores, dtype=tipo).tobytes()).decode("ascii")


# A forma: elipsoides (centro, raios), com x para o lado, y para cima e z para a frente. Os de x > 0 têm par do outro lado.
CEREBRO = [((0.30, 0.14, 0.0), (0.42, 0.60, 1.0)), ((0.48, -0.24, 0.18), (0.25, 0.25, 0.58))]
CEREBELO = [((0.20, -0.46, -0.62), (0.32, 0.24, 0.30))]
TRONCO = [((0.0, -0.72, -0.30), (0.12, 0.40, 0.13))]

# Onde fica cada grupo. É uma ilustração: a rede do pet não tem anatomia de verdade.
REGIOES = {
    "frente": ("SENTAR", "FUGIR", "CARTAZ", "CANTO", "TRAVESSURA", "PAPEL", "ACEITAR", "COBRAR"),                 # decisões
    "topo": ("STARTLE", "WATCH", "WANDER", "CHEER", "SETTLE", "DROWSE", "ANGRY", "SAD"),                # expressões
    "centro": tuple(nome for nome, *_resto in ns.INTER_SPEC),                                           # emoções
    "fundo": ("MOTION", "TYPING", "NOVELTY", "SILENCE", "WORK", "PLAY", "SOUND", "SOCIAL", "WEB"),       # o computador
    "lados": ("POKE", "DRAG", "DISMISS", "CARESS", "TOY_NEAR", "TOY_TAKEN", "THROW", "IMPACT", "INCOMODO",
              "PEDIDO", "RECUSA", "ALIVIO"),                                                                      # você
    "cerebelo": ("PRESO", "LEMBRA_FUGA", "PLACA", "ANTECIPA_PLACA", "VISITA", "RECEIO", "RANCOR", "ANTICIPATE"),
    "tronco": ("FATIGUE", "LONELY", "BOREDOM", "PENDENCIA"),                                                         # o corpo
}
ESPACO = 0.085                  # distância mínima entre dois neurônios


def com_par(elipsoides):
    return elipsoides + [((-c[0], c[1], c[2]), r) for c, r in elipsoides if c[0] > 0]


def dentro(pontos, elipsoides, folga=1.0):
    """Quais pontos caem em algum dos elipsoides (`folga` < 1: longe da borda)."""
    return np.any([(((pontos - c) / np.multiply(r, folga)) ** 2).sum(1) < 1 for c, r in com_par(elipsoides)], axis=0)


def regiao_de(pontos):
    """Nome da região de cada ponto ("" fora do cérebro)."""
    x, y, z = pontos.T
    nome = np.full(len(pontos), "", dtype=object)
    cerebro = dentro(pontos, CEREBRO, 0.9) & (np.abs(x) > 0.05)
    nome[cerebro] = "lados"
    nome[cerebro & (np.abs(x) < 0.42) & (np.abs(z) < 0.52) & (y < 0.36)] = "centro"
    nome[cerebro & (y > 0.40) & (z > -0.5)] = "topo"
    nome[cerebro & (z > 0.45)] = "frente"
    nome[cerebro & (z < -0.48)] = "fundo"
    nome[~cerebro & dentro(pontos, CEREBELO, 0.95)] = "cerebelo"
    nome[~cerebro & dentro(pontos, TRONCO, 0.95) & (y < -0.55)] = "tronco"
    return nome


def calcular_posicoes(brain):
    """Espalha as populações dentro da sua região e junta os neurônios de cada uma, sem encostar."""
    rng = np.random.default_rng(11)
    nuvem = rng.uniform((-0.8, -1.15, -1.05), (0.8, 0.8, 1.05), (60000, 3))
    regiao = regiao_de(nuvem)
    pos = np.zeros((brain.N, 3))
    centros, perto = {}, {}                                 # perto: de cada ponto da região ao neurônio mais próximo
    for nome, pops in REGIOES.items():
        pontos = nuvem[regiao == nome]
        perto[nome] = np.full(len(pontos), np.inf)
        longe = np.full(len(pontos), np.inf)
        k = int(((pontos - pontos.mean(0)) ** 2).sum(1).argmax())
        for pop in pops:                                    # cada centro, o mais longe possível dos outros
            centros[pop] = pontos[k], pontos, nome
            longe = np.minimum(longe, ((pontos - pontos[k]) ** 2).sum(1))
            k = int(longe.argmax())
    assert set(centros) == {p["name"] for p in brain.pools}, "população sem região: complete REGIOES"
    for vez in range(max(brain.pool_sizes.astype(int))):    # um neurônio por vez, para nenhuma tomar o lugar da outra
        for pool in brain.pools:
            if vez >= pool["n"]:
                continue
            centro, pontos, nome = centros[pool["name"]]
            livres = pontos[perto[nome] > ESPACO ** 2]
            if not len(livres):
                livres = pontos[[perto[nome].argmax()]]
            novo = pos[pool["start"] + vez] = livres[((livres - centro) ** 2).sum(1).argmin()]
            for _centro, outros, regiao in {c[2]: c for c in centros.values()}.values():
                perto[regiao] = np.minimum(perto[regiao], ((outros - novo) ** 2).sum(1))
    return pos


def calcular_casca():
    """Pontos na superfície, com dobras, só para dar a forma do cérebro."""
    pontos = []
    partes = ((CEREBRO, (520, 200), 0.022), (CEREBELO, (170,), 0.012), (TRONCO, (90,), 0.0))
    for elipsoides, quantos, dobra in partes:
        for (c, r), n in zip(elipsoides, quantos):
            t = (np.arange(n) + 0.5) / n
            phi, theta = np.arcsin(2 * t - 1), np.pi * (3 - np.sqrt(5)) * np.arange(n)
            raio = 1 + dobra * (np.sin(theta * 11 + phi * 7) + 0.6 * np.sin(theta * 5 - phi * 13))
            esfera = np.stack([np.cos(phi) * np.sin(theta), np.sin(phi), np.cos(phi) * np.cos(theta)], 1)
            um = c + esfera * r * raio[:, None]
            if c[0] > 0:
                um = um[um[:, 0] > 0.03]                    # o sulco entre os dois lados
                um = np.vstack([um, um * (-1, 1, 1)])
            pontos.append(um)
    pontos = np.vstack(pontos)
    return pontos[~dentro(pontos, CEREBRO + CEREBELO + TRONCO, 0.93)]


def gravar_posicoes(pos, casca):
    """As posições viram um módulo Python: o executável leva módulos sozinho, sem configurar arquivos de dados."""
    def tabela(nome, pontos):
        valores = [f"({x}, {y}, {z})," for x, y, z in np.round(pontos * 1000).astype(int)]
        return f"{nome} = (\n" + "\n".join("    " + " ".join(valores[i:i + 5]) for i in range(0, len(valores), 5)) + "\n)\n"
    POSICOES.write_text(
        '"""\nGRAFO: POSIÇÕES - onde cada neurônio fica no desenho do cérebro e os pontos do contorno.\n\n'
        'Coordenadas (x para o lado, y para cima, z para a frente) em 1/1000 do raio.\n'
        'Gerado por ferramentas/gerar_cerebro.py. Não edite à mão: rode o script.\n"""\n\n'
        + tabela("POSICOES", pos) + "\n" + tabela("CASCA", casca), encoding="utf-8", newline="\n")


def main():
    paths = Paths(root=RAIZ)
    dados = {"pets": []}
    for pet in PETS:
        d = config.load_pet(paths, pet)
        brain = ns.LIFBrain(seed=d["seed"], temperament=d["temperamento"])
        pares = grafo.ligacoes(brain)
        if not dados["pets"]:
            pos, casca = calcular_posicoes(brain), calcular_casca()
            meio = (casca.max(0) + casca.min(0)) / 2
            tamanho = np.linalg.norm(casca - meio, axis=1).max()
            pos, casca = (pos - meio) / tamanho, (casca - meio) / tamanho
            gravar_posicoes(pos, casca)
            dados.update(
                N=brain.N, Ns=brain.Ns, tRef=ns.T_REF, ruido=ns.NOISE_SIGMA, leitura=ns.READ_TAU,
                kind=brain.kind.tolist(), pos=np.round(pos, 3).tolist(),
                casca=np.round(casca, 3).tolist(), giro=grafo.GIRO, inclina=grafo.INCLINA, camera=grafo.CAMERA,
                pools=[{"id": p["name"], "nome": nome_canal(p["name"]), "ini": p["start"], "n": p["n"]}
                       for p in brain.pools],
                taxa=brain.s_rate.tolist(), d=brain.s_d.tolist(), rec=brain.s_rec.tolist(),
                adaptB=brain.adapt_b.tolist(), adaptDecay=brain.adapt_decay.tolist(),
            )
        pre, pos_ = np.nonzero(brain.W)
        dados["pets"].append({
            "nome": d.get("nome") or pet.capitalize(),
            "pre": b64(pre, "<u2"), "pos": b64(pos_, "<u2"), "peso": b64(brain.W[pre, pos_], "<f4"),
            "decay": b64(brain.decay, "<f4"), "linhas": b64(pares.ravel(), "<u2"),
        })
        print(f"{pet}: {brain.N} neurônios, {len(pre)} sinapses, {len(pares)} no desenho")
    texto = MODELO.read_text(encoding="utf-8").replace("/*DADOS*/null", json.dumps(dados, ensure_ascii=False))
    SAIDA.write_text(texto, encoding="utf-8", newline="\n")
    print(f"{SAIDA.relative_to(RAIZ)}: {SAIDA.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
