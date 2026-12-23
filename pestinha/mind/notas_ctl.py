"""
NOTAS CONTROLLER - o que o pet faz com as anotações que a pessoa liberou: comenta em post-its e cobra tarefas.

Os comentários são escritos pela IA local, junto com as outras falas (falas_ctl.py). A cobrança não precisa de IA:
sai como um aviso (lembretes_ctl.py), volta a cada COBRANCA_INTERVALO_S e fica mais brava, até a tarefa ser marcada
como feita, a leitura ser desligada ou a nota ser apagada. Nunca ofende, e não cobra no foco nem em tela cheia.
"""

import random
import time

from ..ajustes import CHANCE_FALA_NOTA, COBRANCA_INTERVALO_S
from ..core.anotacoes import e_tarefa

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

    # ---------------- cobrar ----------------

    def tick(self, agora, pode):
        """Uma vez por segundo. `pode`: a pessoa está aqui, sem foco nem tela cheia, e o pet está na tela."""
        if not pode or any(chave.startswith(PREFIXO) for chave in self.lembretes.extras):
            return
        tarefas = [n for n in self.anotacoes.legiveis() if e_tarefa(n.texto)]
        if not tarefas:
            return
        nota = min(tarefas, key=lambda n: n.cobrada)
        ultima = max((n.cobrada for n in tarefas if n.cobrancas), default=nota.cobrada)
        if nota.cobrada > agora:                         # o relógio do computador voltou
            self.anotacoes.alterar(nota.id, cobrada=agora)
        elif agora - max(nota.cobrada, ultima) >= COBRANCA_INTERVALO_S:
            vez = nota.cobrancas + 1
            if self.anotacoes.alterar(nota.id, cobrancas=vez, cobrada=agora):
                self.lembretes.avisar(PREFIXO + nota.id, f"Cobrança · {vez}ª vez", self._bronca(nota.texto, vez), agora)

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
