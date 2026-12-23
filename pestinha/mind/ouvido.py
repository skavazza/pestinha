"""
OUVIDO - leva uma frase sua à IA local e traz de volta só o sentimento dela.

O pedido roda em outra thread; quem usa a resposta é sempre a thread do Qt, em `tick`. Uma fala nova cancela a
anterior. Sem Ollama, sem memória ou com resposta estranha, não vem nada e valem as palavras que ele conhece.
"""

import threading

from ..core.frases import FORMATO, ler_resposta, montar_pedido
from ..log import log
from .ia_local import Cancelado, OllamaLocal

MANTER_S = 60                   # s que o modelo fica na memória, para a próxima fala ser rápida
OPCOES = {"num_ctx": 1536, "num_predict": 40, "temperature": 0}


class Ouvido:
    """Uma frase por vez."""

    def __init__(self, nova_ia=OllamaLocal):
        self.nova_ia = nova_ia
        self._ia = None                 # o pedido que ainda interessa
        self._resultado = None          # (ia que respondeu, sentimento ou erro)

    @property
    def pensando(self):
        """Diz se uma frase ainda está com a IA."""
        return self._ia is not None

    def ouvir(self, texto):
        """Começa a entender `texto`; o que estava em andamento é abandonado."""
        self.cancelar()
        ia = self._ia = self.nova_ia()

        def rodar():
            try:
                resposta = ler_resposta(ia.conversar(montar_pedido(texto), FORMATO, OPCOES, MANTER_S))
            except Exception as erro:                    # nada da IA pode derrubar o pet
                resposta = erro
            if self._ia is ia:
                self._resultado = (ia, resposta)

        threading.Thread(target=rodar, daemon=True, name="ouvido-ia").start()

    def tick(self):
        """O sentimento que chegou agora, "" se a IA não conseguiu, ou None se não há novidade."""
        pronto, self._resultado = self._resultado, None
        if pronto is None or pronto[0] is not self._ia:
            return None
        self._ia = None
        if isinstance(pronto[1], Exception):
            if not isinstance(pronto[1], Cancelado):
                log(f"[ouvido] sem IA: {type(pronto[1]).__name__}")      # nunca a frase no log
            return ""
        return pronto[1]

    def cancelar(self):
        """Desiste da frase em andamento, se houver."""
        if self._ia is not None:
            self._ia.cancelar()
            self._ia = None
