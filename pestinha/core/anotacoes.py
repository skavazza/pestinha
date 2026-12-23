"""
ANOTAÇÕES - as notas rápidas da pessoa, da mais nova para a mais antiga.

O pet só lê as que a pessoa liberar, uma a uma (`pode_ler`, que nasce desligado). Tudo o que ele cria com uma nota
(falas, cobranças, gosto) mora dentro dela: apagar a nota, ou desligar a leitura, apaga junto.
"""

import re
import unicodedata
import uuid
from dataclasses import asdict, dataclass, replace

from ..log import log
from ..mathutil import valor_real
from ..store import read_json, write_json
from .lembretes import HORA_MAXIMA

NOTA_MAXIMA = 500               # letras
NOTAS_MAXIMO = 200
FALAS_POR_NOTA = 6
FALA_MAXIMA = 70

_INICIO = re.compile(r"^(?:(?:tarefa|a fazer|fazer|lembrar|urgente|importante)\s*:\s*)?"
                     r"(?:(?:eu\s+)?(?:preciso|tenho que|tenho de|falta|devo|lembrar de|nao esquecer de|"
                     r"nao posso esquecer de)\s+)?([a-z]+)")
_NAO_E_VERBO = set("mar bar lar par ar celular lugar açucar acucar colar dolar militar escolar familiar particular "
                   "similar popular polar solar altar pomar mulher talher carater qualquer sequer super poder "
                   "martir elixir por".split())


@dataclass(frozen=True)
class Nota:
    """Uma nota: o texto, quando foi escrita e, se o pet pode ler, o que ele fez com ela."""
    id: str
    texto: str
    quando: float
    pode_ler: bool = False
    feita: bool = False             # tarefa pronta: ele para de cobrar e de comentar
    falas: tuple = ()               # post-its prontos sobre ela, escritos pela IA local
    cobrancas: int = 0
    cobrada: float = 0.0            # a última cobrança (ou quando a leitura foi liberada)
    importante: bool = False
    gosto: float = 0.0              # -1 a 1: como a pessoa recebeu os post-its sobre ela


def e_tarefa(texto):
    """Diz se a nota é algo a fazer: começa com um verbo, como "terminar o relatório" ou "preciso ligar"."""
    limpo = unicodedata.normalize("NFD", texto.strip().lower())
    achado = _INICIO.match("".join(c for c in limpo if unicodedata.category(c) != "Mn"))
    return bool(achado) and len(achado[1]) > 2 and achado[1][-2:] in ("ar", "er", "ir") and achado[1] not in _NAO_E_VERBO


def _ler(item):
    """Uma nota do arquivo. O texto precisa estar certo; o resto estragado vira o padrão, que é não ler."""
    texto, quando = item["texto"], valor_real(item["quando"], 0.0, HORA_MAXIMA)
    if not isinstance(texto, str) or not texto.strip():
        raise ValueError("nota sem texto")
    nota = Nota(uuid.uuid4().hex, texto[:NOTA_MAXIMA], quando)
    if item.get("pode_ler") is not True:
        return nota
    try:
        falas = tuple(f for f in item["falas"] if isinstance(f, str) and 0 < len(f) <= FALA_MAXIMA)[:FALAS_POR_NOTA]
        return replace(nota, pode_ler=True, feita=item["feita"] is True,
                       importante=item.get("importante") is True, falas=falas,
                       cobrancas=int(valor_real(item["cobrancas"], 0, 1e6)),
                       cobrada=valor_real(item["cobrada"], 0.0, HORA_MAXIMA), gosto=valor_real(item["gosto"], -1.0, 1.0))
    except (TypeError, KeyError, ValueError):
        return nota


class Anotacoes:
    """A lista de notas. Cada mudança é gravada na hora."""

    def __init__(self, arquivo):
        """Lê as notas salvas; um item estragado não derruba os outros."""
        self.arquivo = arquivo
        self.notas = []
        dados = read_json(arquivo, default=None)
        for item in dados if isinstance(dados, list) else []:
            try:
                nota = _ler(item)
            except (TypeError, KeyError, ValueError, AttributeError):
                continue
            if len(self.notas) < NOTAS_MAXIMO:
                self.notas.append(nota)

    def adicionar(self, texto, agora):
        """Guarda uma nota; devolve None se for vazia, se a lista estiver cheia ou se não deu para gravar."""
        texto = texto.strip()[:NOTA_MAXIMA]
        if not texto or len(self.notas) >= NOTAS_MAXIMO:
            return None
        nova = Nota(uuid.uuid4().hex, texto, float(agora))
        return nova if self._trocar([nova, *self.notas]) else None

    def remover(self, id_):
        """Apaga uma nota, com tudo o que o pet fez com ela."""
        return self._trocar([nota for nota in self.notas if nota.id != id_])

    def achar(self, id_):
        """A nota com este id, ou None."""
        return next((n for n in self.notas if n.id == id_), None)

    def legiveis(self):
        """As que o pet pode ler e ainda interessam. É por aqui, e só por aqui, que ele chega às notas."""
        return [n for n in self.notas if n.pode_ler and not n.feita]

    def permitir(self, id_, pode, agora):
        """Libera ou proíbe a leitura. Nos dois casos ele começa do zero: proibir apaga o que ele criou."""
        nota = self.achar(id_)
        return nota is not None and self._por(Nota(id_, nota.texto, nota.quando, pode_ler=bool(pode), cobrada=float(agora)))

    def marcar_feita(self, id_, feita, agora):
        """Pronta: some com as falas e as cobranças. Reabrir recomeça a contagem."""
        return self.alterar(id_, feita=bool(feita), falas=(), cobrancas=0, cobrada=float(agora))

    def alterar(self, id_, **campos):
        """Muda uma nota que o pet pode ler."""
        nota = self.achar(id_)
        return nota is not None and nota.pode_ler and self._por(replace(nota, **campos))

    def _por(self, nova):
        return self._trocar([nova if n.id == nova.id else n for n in self.notas])

    def _trocar(self, notas):
        """Grava e só então passa a valer: a janela nunca mostra como guardada uma nota que se perderia."""
        try:
            write_json(self.arquivo, [{k: v for k, v in asdict(n).items() if k != "id"} if n.pode_ler
                                      else {"texto": n.texto, "quando": n.quando} for n in notas], indent=1)
        except OSError as erro:
            log(f"[anotações] não consegui gravar: {erro}")
            return False
        self.notas = notas
        return True
