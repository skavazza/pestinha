"""
ATALHOS - os programas que a pessoa escolheu para abrir pelo menu do pet.

Só guarda nome e caminho. Quem abre é a pessoa, clicando no menu: o pet e a IA nunca abrem nada.
"""

from pathlib import Path

from ..log import log
from ..store import read_json, write_json

ATALHOS_MAXIMO = 12


class Atalhos:
    """A lista de programas, em ordem alfabética: [(nome, caminho)]."""

    def __init__(self, arquivo):
        """Lê a lista salva, ignorando o que não for (texto, texto)."""
        self.arquivo = arquivo
        self.itens = []
        dados = read_json(arquivo, default=None)
        for item in dados if isinstance(dados, list) else []:
            if isinstance(item, dict) and all(isinstance(item.get(c), str) and item[c] for c in ("nome", "caminho")):
                self.itens.append((item["nome"], item["caminho"]))
        self.itens = self.itens[:ATALHOS_MAXIMO]

    def adicionar(self, caminho):
        """Acrescenta um programa, com o nome do arquivo. Repetido só fica uma vez. Diz se a lista mudou."""
        caminho = str(Path(caminho))
        if len(self.itens) >= ATALHOS_MAXIMO or any(c == caminho for _n, c in self.itens):
            return False
        return self._trocar([*self.itens, (Path(caminho).stem, caminho)])

    def remover(self, caminho):
        """Tira um programa da lista (o programa em si não é tocado)."""
        return self._trocar([item for item in self.itens if item[1] != caminho])

    def _trocar(self, itens):
        """Grava a lista nova em ordem alfabética."""
        itens = sorted(itens, key=lambda item: item[0].casefold())
        try:
            write_json(self.arquivo, [{"nome": n, "caminho": c} for n, c in itens], indent=1)
        except OSError as erro:
            log(f"[atalhos] não consegui gravar: {erro}")
            return False
        self.itens = itens
        return True
