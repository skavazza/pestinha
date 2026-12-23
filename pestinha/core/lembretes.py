"""
LEMBRETES - a agenda da pessoa: lembretes com hora marcada, a sessão de foco e o intervalo dos avisos de pausa.

Só guarda o que a pessoa pediu; o pet nunca cria um lembrete sozinho. As horas são do relógio do
computador (segundos desde 1970), para continuarem certas depois de fechar o programa ou suspender.
A agenda é da pessoa, não do personagem: trocar de pet não muda nada aqui.
"""

import datetime
import uuid
from dataclasses import dataclass

from ..log import log
from ..mathutil import valor_real
from ..store import read_json, write_json

TEXTO_MAXIMO = 80               # letras: cabe no post-it
LEMBRETES_MAXIMO = 50
MINUTOS_MAXIMO = 24 * 60        # foco e intervalo de pausa
HORA_MAXIMA = 1e11              # rejeita datas absurdas de um arquivo estragado


@dataclass(frozen=True)
class Lembrete:
    """Um lembrete: o texto da pessoa e quando avisar (relógio do computador)."""
    id: str
    texto: str
    quando: float


def limpar_texto(texto):
    """Uma linha só, sem espaços sobrando e até TEXTO_MAXIMO letras."""
    return " ".join(str(texto).split())[:TEXTO_MAXIMO].strip()


def proximo_horario(hora, minuto, agora):
    """A próxima vez que o relógio marcar hora:minuto: hoje ou, se já passou, amanhã."""
    base = datetime.datetime.fromtimestamp(agora)
    alvo = base.replace(hour=hora, minute=minuto, second=0, microsecond=0)
    if alvo <= base:
        alvo += datetime.timedelta(days=1)
    return alvo.timestamp()


def por_extenso(quando, agora):
    """'hoje às 15:00', 'amanhã às 09:00' ou '25/12 às 09:00'."""
    data, hoje = datetime.datetime.fromtimestamp(quando), datetime.datetime.fromtimestamp(agora).date()
    dias = (data.date() - hoje).days
    dia = {0: "hoje", 1: "amanhã", -1: "ontem"}.get(dias, f"{data:%d/%m}")
    return f"{dia} às {data:%H:%M}"


class Agenda:
    """Os lembretes, o foco e o intervalo das pausas. Cada mudança é gravada na hora."""

    def __init__(self, arquivo):
        """Lê a agenda salva; sem arquivo (ou com um estragado), começa vazia."""
        self.arquivo = arquivo
        self.lembretes = []
        self.foco_inicio = None         # os dois juntos: None = sem foco
        self.foco_fim = None
        self.pausa_minutos = 0          # 0 = sem avisos de água e descanso
        self._carregar()

    def _carregar(self):
        """Aproveita o que for válido; um item estragado não derruba os outros."""
        dados = read_json(self.arquivo, default=None)
        if not isinstance(dados, dict):
            return
        itens = dados.get("lembretes")
        for item in itens if isinstance(itens, list) else []:
            try:
                texto = limpar_texto(item["texto"])
                quando = valor_real(item["quando"], 0.0, HORA_MAXIMA)
            except (TypeError, KeyError, ValueError):
                continue
            if texto and len(self.lembretes) < LEMBRETES_MAXIMO:
                self.lembretes.append(Lembrete(uuid.uuid4().hex, texto, quando))
        self.lembretes.sort(key=lambda item: item.quando)
        try:
            inicio = valor_real(dados["foco"]["inicio"], 0.0, HORA_MAXIMA)
            self.foco_fim = valor_real(dados["foco"]["fim"], inicio, inicio + MINUTOS_MAXIMO * 60)
            self.foco_inicio = inicio
        except (TypeError, KeyError, ValueError):
            pass
        try:
            self.pausa_minutos = int(valor_real(dados["pausa_minutos"], 0, MINUTOS_MAXIMO))
        except (TypeError, KeyError, ValueError):
            pass

    def salvar(self):
        """Grava tudo. Sem permissão de escrita, a agenda vale até fechar o programa."""
        foco = {"inicio": self.foco_inicio, "fim": self.foco_fim} if self.foco_fim is not None else None
        try:
            write_json(self.arquivo, {
                "lembretes": [{"texto": item.texto, "quando": item.quando} for item in self.lembretes],
                "foco": foco,
                "pausa_minutos": self.pausa_minutos,
            }, indent=1)
        except OSError as erro:
            log(f"[lembretes] não consegui gravar: {erro}")

    # ---------------- lembretes ----------------

    def adicionar(self, texto, quando):
        """Cria um lembrete; devolve None se o texto for vazio ou a lista estiver cheia."""
        texto = limpar_texto(texto)
        if not texto or len(self.lembretes) >= LEMBRETES_MAXIMO:
            return None
        novo = Lembrete(uuid.uuid4().hex, texto, float(quando))
        self.lembretes = sorted([*self.lembretes, novo], key=lambda item: item.quando)
        self.salvar()
        return novo

    def remover(self, id_):
        """Tira um lembrete da lista (visto ou apagado)."""
        restantes = [item for item in self.lembretes if item.id != id_]
        if len(restantes) != len(self.lembretes):
            self.lembretes = restantes
            self.salvar()

    def vencidos(self, agora):
        """Os que já deram a hora e ainda não foram vistos, do mais antigo ao mais novo."""
        return [item for item in self.lembretes if item.quando <= agora]

    # ---------------- foco ----------------

    def iniciar_foco(self, minutos, agora):
        """Começa (ou recomeça) uma sessão de foco."""
        self.foco_inicio = agora
        self.foco_fim = agora + min(MINUTOS_MAXIMO, max(1, minutos)) * 60
        self.salvar()

    def encerrar_foco(self):
        """Acaba com o foco, no fim do tempo ou antes."""
        if self.foco_fim is not None:
            self.foco_inicio = self.foco_fim = None
            self.salvar()

    def foco_restante(self, agora):
        """Segundos que faltam para o foco acabar; 0 sem foco."""
        return max(0.0, self.foco_fim - agora) if self.foco_fim is not None else 0.0

    # ---------------- pausas ----------------

    def definir_pausas(self, minutos):
        """De quantos em quantos minutos avisar de água e descanso; 0 desliga."""
        self.pausa_minutos = min(MINUTOS_MAXIMO, max(0, int(minutos)))
        self.salvar()
