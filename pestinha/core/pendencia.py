"""
PENDÊNCIA - quanto pesam, para o pet, as tarefas em aberto das anotações que a pessoa liberou.

Cada tarefa tem um peso de 0 a 1: cresce com a idade da nota, sobe quando o prazo escrito nela se aproxima e é maior
se foi marcada como importante. Juntas:

    total = 1 - (1 - p1) * (1 - p2) * ...

Isso entra na rede pelo sentido PENDENCIA, e quem decide cobrar é o motor COBRAR (mind/notas_ctl.py). Cobrar é um
desabafo: o peso sentido zera e volta aos poucos, em COBRANCA_RECUPERA_S.
"""

from functools import lru_cache

from ..ajustes import COBRANCA_RECUPERA_S
from .anotacoes import e_tarefa
from .datas import achar

BASE, IDADE_PESA = 0.6, 0.25    # tarefa nova; quanto ganha até completar IDADE_CHEIA_S
IDADE_CHEIA_S = 24 * 3600.0
IMPORTANTE = 0.25
PRAZOS = ((0.0, 1.0), (3 * 3600.0, 0.9), (24 * 3600.0, 0.75), (72 * 3600.0, 0.6))      # falta até X s -> peso
PRAZO_LONGE = 0.2               # com prazo ainda distante, ela quase não pesa


@lru_cache(maxsize=512)
def _achado(texto, quando):
    """`achar`, guardado: a rede pergunta dez vezes por segundo."""
    return achar(texto, quando)


def prazo(nota):
    """O momento escrito na nota ("terminar o relatório sexta"), contado do dia em que ela foi escrita; None sem prazo."""
    achado = _achado(nota.texto, nota.quando)
    return achado[1] if achado else None


def tarefas(notas):
    """As notas que são algo a fazer."""
    return [n for n in notas if e_tarefa(n.texto)]


def peso(nota, agora):
    """O peso de uma tarefa agora, de 0 a 1."""
    limite = prazo(nota)
    if limite is None:
        valor = BASE + IDADE_PESA * min(1.0, max(0.0, agora - nota.quando) / IDADE_CHEIA_S)
    else:
        valor = next((p for falta, p in PRAZOS if limite - agora <= falta), PRAZO_LONGE)
    return min(1.0, valor + (IMPORTANTE if nota.importante else 0.0))


def _recuperou(nota, agora):
    """0 logo depois de uma cobrança (ou de liberar a nota), 1 quando já passou o tempo dela."""
    if nota.cobrada > agora:                    # o relógio do computador voltou
        return 1.0
    return min(1.0, (agora - nota.cobrada) / COBRANCA_RECUPERA_S)


def sentida(notas, agora):
    """O que a rede sente agora. Uma cobrança alivia todas: ele acabou de falar."""
    abertas = tarefas(notas)
    if not abertas:
        return 0.0
    resta = 1.0
    for nota in abertas:
        resta *= 1.0 - peso(nota, agora)
    ja = [n for n in abertas if n.cobrancas]
    return (1.0 - resta) * min(_recuperou(max(ja, key=lambda n: n.cobrada), agora) if ja else 1.0,
                               max(_recuperou(n, agora) for n in abertas))


def mais_urgente(notas, agora):
    """A tarefa a cobrar: a mais pesada, dando a vez às que ele não cobrou há pouco."""
    abertas = tarefas(notas)
    return max(abertas, key=lambda n: peso(n, agora) * _recuperou(n, agora)) if abertas else None
