"""
SOM - decide se há música tocando, a partir de quais programas estão com som.

Espera a música firmar antes de dizer que sim, e o silêncio durar antes de dizer que não: um aviso sonoro não vale, e a
pausa entre duas faixas não conta como fim.
"""

from .. import plataforma
from ..ajustes import MUSICA_LIGA_S, MUSICA_DESLIGA_S, MUSICA_FALHA_S, MUSICA_VOLUME
from .senses import detect_activity


def tocando(navegador=False):
    """Diz se um programa de música (ou, com `navegador`, também um navegador) está com som agora."""
    valem = ("MUSIC", "BROWSING") if navegador else ("MUSIC",)
    return any(detect_activity(nome, 0.0, 1.0) in valem for nome, _volume in plataforma.programas_com_som(MUSICA_VOLUME))


class Musica:
    """Lembra há quanto tempo há som, para `ouvindo` não piscar."""

    def __init__(self):
        """Em silêncio."""
        self.ouvindo = False
        self._desde = self._ultimo = None           # começo do som de agora e a última vez em que houve som

    def ver(self, som, now):
        """Recebe uma leitura (há som?) e devolve se há música."""
        if som:
            if self._ultimo is None or now - self._ultimo > MUSICA_FALHA_S:
                self._desde = now
            self._ultimo = now
            self.ouvindo = self.ouvindo or now - self._desde >= MUSICA_LIGA_S
        elif self._ultimo is None or now - self._ultimo >= MUSICA_DESLIGA_S:
            self.ouvindo = False
        return self.ouvindo

    def parar(self):
        """Esquece tudo: a permissão foi desligada."""
        self.__init__()
