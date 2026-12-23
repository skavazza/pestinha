"""
DESEJOS - a coisa que o pet quer agora: nasce de uma necessidade e do gosto dele, dura horas e se satisfaz.

Diferente da vontade, que passa em segundos na rede, o desejo é um só, tem nome e espera a boa hora:

    nasce      sorteio com peso: o que ele precisa (sono, fome, companhia, tédio) x o gosto dele x o que já aprendeu
    cresce     de FORCA_INICIAL a 1 em DESEJO_CRESCE_S; quanto mais forte, mais cedo ele realiza
    termina    realizado, ele gosta mais daquilo e fica saciado um tempo; esquecido em DESEJO_DURA_S, some e pronto

Não realizar nunca ensina nem frustra. A fome só pesa neste sorteio: ele se serve sozinho e nunca passa mal.
"""

import math
import random

from ..ajustes import (DESEJO_CRESCE_S, DESEJO_DURA_S, DESEJO_INTERVALO_S, DESEJO_INTERVALO_TESTE_S, DESEJO_PRIMEIRO_S,
                       FOME_S, FORCA_DESEJO, GANHO_DESEJO, SACIEDADE_S, TAXA_DESEJO)
from ..mathutil import clamp, valor_real
from ..store import read_json, write_json

# os de sossego, que ele mesmo realiza (mind/sossego.py), na ordem do menu
SOSSEGO = {"poltrona": "Descansar na poltrona", "cafe": "Cafezinho", "biscoito": "Biscoito",
           "observar": "Sentar e ver o que você faz", "refletir": "Refletir"}
BRINCAR = ("bola", "bolhas", "novelo", "caixa", "esconde", "pega")
# o que ele quer, para o monitor e o menu
NOMES = {"poltrona": "descansar na poltrona", "cafe": "um cafezinho", "biscoito": "um biscoito",
         "observar": "sentar e ver o que você faz", "refletir": "um tempo para refletir", "carinho": "carinho",
         "bola": "jogar bolinha", "bolhas": "soprar bolhas de sabão", "novelo": "o novelo de lã",
         "caixa": "entrar na caixa de papelão", "esconde": "brincar de esconde-esconde", "pega": "brincar de pega-pega",
         "nadar": "nadar pela tela", "musica": "ouvir música"}
FORCA_INICIAL = 0.3
POUCO = 0.05                    # peso abaixo do qual não vira desejo


def necessidades(*, energia, tedio, carencia, fome, humor, rates, trabalhando, presente):
    """
    {desejo: (peso, por quê)} pelo estado dele agora. `rates`: Hz da rede. Os de brincar valem o mesmo aqui:
    quem os diferencia é o gosto. Os que dependem de permissão ou personagem são cortados por quem chama.
    """
    cansaco = clamp((0.7 - energia) / 0.5)
    calmo = clamp(rates["CALM"] / 10.0)
    curioso = clamp(rates["CURIOUS"] / 20.0)
    brincar = (tedio * 0.5, "não tem nada para fazer")
    return {
        "poltrona": (0.2 + 2.0 * cansaco + 0.3 * calmo, "está cansado" if cansaco > 0.2 else "está calmo"),
        "cafe": (0.3 + 0.7 * trabalhando + 0.8 * cansaco * (1 - cansaco), "você está trabalhando" if trabalhando
                 else "deu vontade de uma pausa"),
        "biscoito": (3.0 * max(0.0, fome - 0.25), "está com fome"),
        "observar": ((0.3 + 0.6 * curioso + 0.4 * trabalhando) * presente, "está curioso com o que você faz"),
        "refletir": (0.2 + 0.3 * calmo + 0.8 * abs(humor), "o dia mexeu com ele" if abs(humor) > 0.3 else "está tranquilo"),
        "carinho": (1.5 * carencia * presente, "sente a sua falta"),
        "nadar": (0.3 + 0.5 * tedio, "está com energia"),
        "musica": (0.3 + 0.3 * tedio, "lembrou de uma música de que gosta"),
        **dict.fromkeys(BRINCAR, brincar),
    }


class Desejos:
    """O desejo de agora, a fome e o quanto ele aprendeu a gostar de cada coisa."""

    def __init__(self, arquivo, gosto=None):
        """`gosto`: {desejo: peso} com que o personagem nasce; os que faltam valem 1. Arquivo estragado: começa do zero."""
        self.arquivo, self.gosto = arquivo, gosto or {}
        self.fome = 0.2
        self.valores = {}               # desejo -> 0 a 1: o quanto aprendeu a gostar
        self.saciado = {}               # desejo -> 1 (acabou de realizar) a 0
        self.nome, self.porque, self.idade = None, "", 0.0
        self.espera = DESEJO_PRIMEIRO_S
        self._ler()

    # ---------------- ciclo ----------------

    @property
    def forca(self):
        """De 0 (não quer nada) a 1 (quer muito)."""
        if self.nome is None:
            return 0.0
        return min(1.0, FORCA_INICIAL + (1 - FORCA_INICIAL) * self.idade / DESEJO_CRESCE_S)

    def tick(self, dt, acordado, teste=False):
        """O tempo passa: a fome sobe, a saciedade cai, o desejo cresce ou é esquecido. Dormindo, o desejo espera."""
        self.fome = clamp(self.fome + dt / FOME_S * (1.0 if acordado else 0.3))
        self.saciado = {n: s - dt / SACIEDADE_S for n, s in self.saciado.items() if s > dt / SACIEDADE_S}
        if not acordado:
            return
        if self.nome is None:
            self.espera = max(0.0, min(self.espera, DESEJO_INTERVALO_TESTE_S if teste else DESEJO_INTERVALO_S) - dt)
            return
        self.idade += DESEJO_CRESCE_S if teste and self.idade < DESEJO_CRESCE_S else dt
        if self.idade >= DESEJO_DURA_S:
            self.esquecer()

    @property
    def pode_nascer(self):
        """Não quer nada e já passou o tempo de descanso."""
        return self.nome is None and self.espera <= 0

    def nascer(self, opcoes, gostos=None):
        """Sorteia o próximo desejo entre `opcoes` (ver necessidades()). `gostos`: pesos a mais, por desejo."""
        gostos = gostos or {}
        pesos = {n: p * self.gosto.get(n, 1.0) * gostos.get(n, 1.0) * math.exp(FORCA_DESEJO * self.valores.get(n, 0.0))
                 * (1.0 - self.saciado.get(n, 0.0)) for n, (p, _porque) in opcoes.items()}
        pesos = {n: p for n, p in pesos.items() if p > POUCO}
        if not pesos:
            self.espera = 60.0
            return None
        self.nome = random.choices(list(pesos), list(pesos.values()))[0]
        self.porque, self.idade = opcoes[self.nome][1], 0.0
        return self.nome

    def resolveu(self, dt):
        """Diz se, neste passo, ele resolve realizar o que quer: quanto mais forte, mais provável."""
        return self.nome is not None and random.random() < self.forca * GANHO_DESEJO * dt

    def realizar(self, nome):
        """Isto aconteceu agora, por vontade dele ou sua. Devolve True se era o que ele queria."""
        if nome == "biscoito":
            self.fome = 0.0
        era = nome == self.nome
        self.saciado[nome] = 1.0
        if era:
            v = self.valores.get(nome, 0.0)
            self.valores[nome] = v + TAXA_DESEJO * (1.0 - v)
            self.esquecer()
        return era

    def esquecer(self):
        """Deixa para lá, sem consequência nenhuma."""
        self.nome, self.porque, self.idade = None, "", 0.0
        self.espera = DESEJO_INTERVALO_S

    # ---------------- persistência ----------------

    def salvar(self):
        """Grava a fome, os gostos e o que ele quer agora."""
        write_json(self.arquivo, {"fome": round(self.fome, 3), "valores": {n: round(v, 4) for n, v in self.valores.items()},
                                  "saciado": {n: round(v, 3) for n, v in self.saciado.items()},
                                  "quer": self.nome, "porque": self.porque, "idade": round(self.idade, 1)}, indent=1)

    def _ler(self):
        dados = read_json(self.arquivo, default=None)
        if not isinstance(dados, dict):
            return
        try:
            self.fome = valor_real(dados["fome"], 0.0, 1.0)
        except (KeyError, TypeError, ValueError):
            pass
        for campo in ("valores", "saciado"):
            tabela = dados.get(campo)
            for nome in NOMES if isinstance(tabela, dict) else ():
                try:
                    getattr(self, campo)[nome] = valor_real(tabela[nome], 0.0, 1.0)
                except (KeyError, TypeError, ValueError):
                    continue
        quer, porque = dados.get("quer"), dados.get("porque")
        if isinstance(quer, str) and quer in NOMES and isinstance(porque, str):
            try:
                self.idade = valor_real(dados.get("idade"), 0.0, DESEJO_DURA_S)
                self.nome, self.porque = quer, porque[:80]
            except (TypeError, ValueError):
                pass
