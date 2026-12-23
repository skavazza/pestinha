"""
NOTAS CONTROLLER - o que o pet faz com as anotações que a pessoa liberou: comenta em post-its e cobra tarefas.

Os comentários são escritos pela IA local, junto com as outras falas (falas_ctl.py). A cobrança não precisa de IA:
as tarefas em aberto pesam na rede (core/pendencia.py) e, quando o motor COBRAR firma acima do limiar, sai um aviso
(lembretes_ctl.py). Insiste, cada vez mais bravo, até a tarefa ser marcada como feita, a leitura ser desligada ou a
nota ser apagada. Nunca ofende, e não cobra no foco nem em tela cheia. Terminar uma tarefa é um alívio para ele.
"""

import math
import random
import time

from ..ajustes import CHANCE_FALA_NOTA, COBRANCA_FIRME_S, COBRANCA_MINIMA_S, LIMIAR_COBRAR_HZ
from ..core.pendencia import mais_urgente, sentida, tarefas

PREFIXO = "nota:"
TEXTO_COBRANCA = 60             # letras da nota no post-it
GOSTO_PASSO = 0.3
CARINHO_S = 60.0                # s depois do post-it em que um carinho ainda é por causa dele
COBRANCAS = (
    ("Você anotou: {}. Já fez?", "E isto aqui, já saiu? {}"),
    ("Ei! {}. Ainda estou esperando.", "Eu de novo. {}. Bora?"),
    ("Chega de enrolar! {}. Agora!", "{}. Pode fechar o papel, que eu volto!", "Vou voltar até ficar pronto: {}."),
)


class NotasController:
    """Liga as notas liberadas aos post-its. `anotacoes.legiveis()` é a única porta."""

    def __init__(self, anotacoes, lembretes, engine):
        """Guarda as notas, quem entrega avisos e quem tem os objetos da tela."""
        self.anotacoes, self.lembretes, self.engine = anotacoes, lembretes, engine
        self.faladas = {}               # texto do post-it -> id da nota
        self._ultima = (None, 0.0)      # (id, quando) do último comentário, à espera de um carinho
        self.vontade = 0.0              # Hz de COBRAR, em média de COBRANCA_FIRME_S
        self.ao_terminar = lambda: None     # ligado pelo app: você marcou uma tarefa como feita
        self._abertas = self._ids_abertos()

    def _ids_abertos(self):
        """As tarefas em aberto agora, para notar quando uma termina."""
        return {n.id for n in tarefas(self.anotacoes.legiveis())}

    # ---------------- cobrar ----------------

    def pendencia(self, agora):
        """O que o sentido PENDENCIA mede agora, de 0 a 1."""
        return sentida(self.anotacoes.legiveis(), agora)

    def sentir(self, hz, dt):
        """O motor COBRAR, a cada passo da rede: só vale o que firma, não um pico de ruído."""
        self.vontade += (hz - self.vontade) * (1.0 - math.exp(-dt / COBRANCA_FIRME_S))

    def tick(self, agora, pode):
        """
        Uma vez por segundo. `pode`: a pessoa está aqui, sem foco nem tela cheia, e o pet está acordado na tela.
        Devolve True se cobrou.
        """
        if not pode or self.vontade < LIMIAR_COBRAR_HZ or any(c.startswith(PREFIXO) for c in self.lembretes.extras):
            return False
        nota = mais_urgente(self.anotacoes.legiveis(), agora)
        if nota is None:
            return False
        ultima = max((n.cobrada for n in self.anotacoes.legiveis() if n.cobrancas), default=0.0)
        if 0 <= agora - ultima < COBRANCA_MINIMA_S:
            return False
        vez = nota.cobrancas + 1
        if not self.anotacoes.alterar(nota.id, cobrancas=vez, cobrada=agora):
            return False
        self.vontade = 0.0
        self.lembretes.avisar(PREFIXO + nota.id, f"Cobrança · {vez}ª vez", self._bronca(nota.texto, vez), agora)
        return True

    @staticmethod
    def _bronca(texto, vez):
        """A cobrança da vez: a primeira pergunta, as seguintes insistem."""
        texto = " ".join(texto.split()).rstrip(".!? ")
        if len(texto) > TEXTO_COBRANCA:
            texto = texto[:TEXTO_COBRANCA - 1].rstrip() + "…"
        return random.choice(COBRANCAS[min(vez, len(COBRANCAS)) - 1]).format(texto)

    # ---------------- comentar ----------------

    def sem_fala(self):
        """Uma nota legível que ainda não tem comentário pronto: (id, texto), ou None."""
        vazias = [n for n in self.anotacoes.legiveis() if not n.falas]
        if not vazias:
            return None
        nota = max(vazias, key=lambda n: n.gosto)
        return nota.id, nota.texto

    def guardar(self, id_, falas):
        """Falas novas para a nota, se ela ainda puder ser lida. Devolve quantas entraram."""
        nota = self.anotacoes.achar(id_)
        if nota not in self.anotacoes.legiveis() or not falas:
            return 0
        return len(falas) if self.anotacoes.alterar(id_, falas=tuple(falas)) else 0

    def falar(self, emocao):
        """Um comentário para o post-it de agora, ou None. Notas bem recebidas aparecem mais."""
        prontas = [n for n in self.anotacoes.legiveis() if n.falas]
        if emocao in ("bravo", "triste") or not prontas or random.random() >= CHANCE_FALA_NOTA:
            return None
        nota = random.choices(prontas, [1.05 + n.gosto for n in prontas])[0]
        fala = nota.falas[0]
        if not self.anotacoes.alterar(nota.id, falas=nota.falas[1:]):
            return None
        self.faladas = {t.text: self.faladas[t.text] for t in self.engine.things
                        if getattr(t, "text", None) in self.faladas}
        self.faladas[fala] = nota.id
        self._ultima = (nota.id, time.monotonic())
        return fala

    # ---------------- aprender e esquecer ----------------

    def carinho(self, now):
        """Você fez carinho logo depois de um comentário: ele aprende que aquele assunto é bom."""
        id_, quando = self._ultima
        if id_ and now - quando < CARINHO_S:
            self._gostar(id_, GOSTO_PASSO)
        self._ultima = (None, 0.0)

    def dispensou(self, thing, rapido):
        """Você fechou um post-it: se foi depressa e era sobre uma nota, o assunto aparece menos."""
        id_ = self.faladas.pop(getattr(thing, "text", None), None)
        if id_ and rapido:
            self._gostar(id_, -GOSTO_PASSO)
            self._ultima = (None, 0.0)

    def _gostar(self, id_, quanto):
        nota = self.anotacoes.achar(id_)
        if nota:
            self.anotacoes.alterar(id_, gosto=min(1.0, max(-1.0, nota.gosto + quanto)))

    def sincronizar(self):
        """As notas mudaram na janela: recolhe da tela tudo o que veio de uma nota que ele não pode mais ler."""
        validas = {n.id for n in self.anotacoes.legiveis()}
        for chave in [*self.lembretes.extras, *self.lembretes.na_tela]:
            if chave.startswith(PREFIXO) and chave[len(PREFIXO):] not in validas:
                self.lembretes.retirar(chave)
        for thing in list(self.engine.things):
            if self.faladas.get(getattr(thing, "text", None), "") not in ("", *validas):
                self.engine.remover(thing)
        self.faladas = {t: i for t, i in self.faladas.items() if i in validas}
        antes, self._abertas = self._abertas, self._ids_abertos()
        if any((nota := self.anotacoes.achar(id_)) and nota.feita for id_ in antes - self._abertas):
            self.vontade = 0.0
            self.ao_terminar()
