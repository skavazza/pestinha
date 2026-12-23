"""
LEMBRETES CONTROLLER - na hora marcada, faz o pet trazer o post-it com o aviso da pessoa.

Um aviso não é travessura: não depende da rede, das permissões de travessura nem do limite de objetos,
e fechar um não frustra o pet. Se ele não puder carregar (dormindo, sentado, de castigo), o post-it
aparece num canto; se nem estiver na tela, sai uma notificação e o post-it espera ele voltar.
Um lembrete só sai da agenda quando a pessoa clica nele, então fechar o programa não o perde.
"""

import datetime
from dataclasses import dataclass

from ..ajustes import AUSENCIA_VALE_PAUSA_S, BATERIA_FRACA, ESPERA_ENTREGA_S, FOCO_ATRASO_MAXIMO_S
from ..world.objetos import AvisoThing

TEXTO_PAUSA = "Um gole de água e um descanso para os olhos?"


@dataclass(frozen=True)
class Aviso:
    """O que vai no post-it. `chave` é o id do lembrete, "foco", "pausa", "bateria" ou "nota:<id>" (cobrança)."""
    chave: str
    titulo: str
    texto: str
    desde: float


class LembretesController:
    """Vigia a agenda e entrega cada aviso uma vez."""

    def __init__(self, agenda, engine, behavior, notificar):
        """`notificar(titulo, texto)` mostra uma notificação do sistema, para quando o pet não está na tela."""
        self.agenda = agenda
        self.engine = engine
        self.behavior = behavior
        self.notificar = notificar
        self.extras = {}                # avisos de foco e de pausa ainda não vistos
        self.na_tela = {}               # chave -> post-it
        self.notificados = set()        # já saíram na notificação
        self.vistos_em = {}             # chave -> quando começou a tentar entregar
        self.proxima_pausa = None
        self.avisou_bateria = False

    # ---------------- o que a pessoa pede ----------------

    def remover(self, id_):
        """Apaga um lembrete e recolhe o post-it dele, se já estiver na tela."""
        self.agenda.remover(id_)
        self._recolher(id_)

    def iniciar_foco(self, minutos, agora):
        """Começa o foco e recolhe o aviso do foco anterior."""
        self.agenda.iniciar_foco(minutos, agora)
        self.extras.pop("foco", None)
        self._recolher("foco")

    def definir_pausas(self, minutos, agora):
        """Liga, desliga ou muda o intervalo; a contagem recomeça agora."""
        self.agenda.definir_pausas(minutos)
        self.proxima_pausa = agora + minutos * 60 if minutos else None
        if not minutos:
            self.extras.pop("pausa", None)
            self._recolher("pausa")

    def focando(self, agora):
        """Diz se há uma sessão de foco valendo agora."""
        return self.agenda.foco_restante(agora) > 0

    def ver_bateria(self, leitura, agora):
        """`leitura`: (porcentagem, na tomada) ou None. Avisa uma vez por descarga; na tomada, recolhe o aviso."""
        if leitura is None or leitura[1]:
            self.avisou_bateria = False
            if "bateria" in self.extras:
                del self.extras["bateria"]
                self._recolher("bateria")
        elif leitura[0] <= BATERIA_FRACA and not self.avisou_bateria:
            self.avisou_bateria = True
            self.extras["bateria"] = Aviso("bateria", "Bateria", f"{leitura[0]:.0f}% de bateria. Hora da tomada?", agora)

    def avisar(self, chave, titulo, texto, agora):
        """Um aviso de outra parte do pet (as cobranças de notas_ctl.py)."""
        self.extras[chave] = Aviso(chave, titulo, texto, agora)

    def retirar(self, chave):
        """Desiste de um aviso que não vale mais, e o tira da tela."""
        self.extras.pop(chave, None)
        self._recolher(chave)

    def visto(self, thing):
        """A pessoa clicou no post-it: o aviso está dado."""
        self.agenda.remover(thing.aviso)
        self.extras.pop(thing.aviso, None)
        self._esquecer(thing.aviso)

    # ---------------- ciclo ----------------

    def tick(self, agora, *, visivel, tela_cheia, pode_levar, ocupado, ocioso, bounds, cursor, now):
        """
        Uma volta por segundo. `pode_levar`: ele está livre para carregar; `ocupado`: não está, mas
        deve ficar logo (no ar, na sua mão, no meio de outra entrega), então vale esperar um pouco.
        """
        self._ver_foco(agora)
        self._ver_pausa(agora, ocioso)
        self.na_tela = {c: t for c, t in self.na_tela.items() if t in self.engine.things}
        for aviso in self._pendentes():
            if aviso.desde > agora or aviso.chave in self.na_tela:
                continue
            if not visivel:
                self._notificar(aviso, tela_cheia)
                continue
            espera = agora - self.vistos_em.setdefault(aviso.chave, agora)
            if ocupado and 0 <= espera < ESPERA_ENTREGA_S:
                continue
            thing = AvisoThing(self._titulo(aviso, agora), aviso.texto, aviso.chave)
            self.na_tela[aviso.chave] = thing
            self.engine.conectar(thing)
            if pode_levar:
                self.behavior.start_mission(("deliver", thing), bounds, cursor, now)
                return                          # um por vez nas costas dele
            self.engine.show_in_corner(thing, bounds, cursor, obrigatorio=True)

    def _pendentes(self):
        """Todos os avisos ainda não vistos: lembretes, foco e pausa."""
        lembretes = [Aviso(item.id, "Lembrete", item.texto, item.quando) for item in self.agenda.lembretes]
        return lembretes + list(self.extras.values())

    def _ver_foco(self, agora):
        """Terminou o foco: avisa, a menos que o computador estivesse desligado ou suspenso na hora."""
        fim = self.agenda.foco_fim
        if fim is None or agora < fim:
            return
        minutos = round((fim - self.agenda.foco_inicio) / 60)
        self.agenda.encerrar_foco()
        if agora - fim <= FOCO_ATRASO_MAXIMO_S:
            tempo = "1 minuto" if minutos == 1 else f"{minutos} minutos"
            self.extras["foco"] = Aviso("foco", "Fim do foco", f"{tempo} de foco. Hora de uma pausa!", fim)

    def _ver_pausa(self, agora, ocioso):
        """Conta o tempo de uso. Ficar longe do computador já é uma pausa, e no foco ele não interrompe."""
        intervalo = self.agenda.pausa_minutos * 60
        if not intervalo:
            return
        suspenso = self.proxima_pausa is not None and agora - self.proxima_pausa > intervalo
        if self.proxima_pausa is None or suspenso or ocioso >= AUSENCIA_VALE_PAUSA_S or self.focando(agora):
            self.proxima_pausa = agora + intervalo
        elif agora >= self.proxima_pausa:
            self.proxima_pausa = agora + intervalo
            self.extras.setdefault("pausa", Aviso("pausa", "Pausa", TEXTO_PAUSA, agora))

    def _titulo(self, aviso, agora):
        """'Lembrete · 15:00'; com atraso de um dia ou mais, com a data junto."""
        if aviso.chave in self.extras:
            return aviso.titulo
        quando = datetime.datetime.fromtimestamp(aviso.desde)
        outro_dia = quando.date() != datetime.datetime.fromtimestamp(agora).date()
        return f"{aviso.titulo} · {quando:%d/%m %H:%M}" if outro_dia else f"{aviso.titulo} · {quando:%H:%M}"

    def _notificar(self, aviso, tela_cheia):
        """Uma notificação por aviso. Em tela cheia (pode ser uma apresentação), sem mostrar o texto."""
        if aviso.chave in self.notificados or (tela_cheia and aviso.chave.startswith(("pausa", "nota:"))):
            return                              # água e descanso podem esperar o filme acabar
        self.notificados.add(aviso.chave)
        self.notificar(aviso.titulo, "O post-it aparece quando você sair da tela cheia."
                       if tela_cheia and aviso.chave != "bateria" else aviso.texto)

    def _recolher(self, chave):
        """Tira da tela o post-it de um aviso que não vale mais."""
        thing = self.na_tela.get(chave)
        if thing in self.engine.things:
            self.engine.remover(thing)
        self._esquecer(chave)

    def _esquecer(self, chave):
        """Limpa o que foi anotado sobre um aviso."""
        self.na_tela.pop(chave, None)
        self.notificados.discard(chave)
        self.vistos_em.pop(chave, None)
