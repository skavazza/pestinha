"""
ANOTAÇÕES - as notas rápidas da pessoa, da mais nova para a mais antiga.

Só guarda o que ela escreveu, num arquivo deste computador. O pet não lê nem usa as notas.
"""

import uuid
from dataclasses import dataclass

from ..log import log
from ..mathutil import valor_real
from ..store import read_json, write_json
from .lembretes import HORA_MAXIMA

NOTA_MAXIMA = 500               # letras
NOTAS_MAXIMO = 200


@dataclass(frozen=True)
class Nota:
    """Uma nota: o texto e quando foi escrita."""
    id: str
    texto: str
    quando: float


class Anotacoes:
    """A lista de notas. Cada mudança é gravada na hora."""

    def __init__(self, arquivo):
        """Lê as notas salvas; um item estragado não derruba os outros."""
        self.arquivo = arquivo
        self.notas = []
        dados = read_json(arquivo, default=None)
        for item in dados if isinstance(dados, list) else []:
            try:
                texto, quando = item["texto"], valor_real(item["quando"], 0.0, HORA_MAXIMA)
            except (TypeError, KeyError, ValueError):
                continue
            if isinstance(texto, str) and texto.strip() and len(self.notas) < NOTAS_MAXIMO:
                self.notas.append(Nota(uuid.uuid4().hex, texto[:NOTA_MAXIMA], quando))

    def adicionar(self, texto, agora):
        """Guarda uma nota; devolve None se for vazia, se a lista estiver cheia ou se não deu para gravar."""
        texto = texto.strip()[:NOTA_MAXIMA]
        if not texto or len(self.notas) >= NOTAS_MAXIMO:
            return None
        nova = Nota(uuid.uuid4().hex, texto, float(agora))
        return nova if self._trocar([nova, *self.notas]) else None

    def remover(self, id_):
        """Apaga uma nota."""
        self._trocar([nota for nota in self.notas if nota.id != id_])

    def _trocar(self, notas):
        """Grava e só então passa a valer: a janela nunca mostra como guardada uma nota que se perderia."""
        try:
            write_json(self.arquivo, [{"texto": n.texto, "quando": n.quando} for n in notas], indent=1)
        except OSError as erro:
            log(f"[anotações] não consegui gravar: {erro}")
            return False
        self.notas = notas
        return True
