"""
FALAS CONTROLLER - quando pedir falas novas à IA local e quando usar uma delas num post-it.

Gerar pesa (memória e processador por alguns segundos), então só acontece com você longe do teclado, na
tomada e com um bom intervalo; se você volta, para na hora. O pedido roda em outra thread, que só devolve
as frases: filtrar e gravar é sempre aqui, na thread do Qt.
"""

import random
import threading
import time
from datetime import datetime

import psutil

from .. import config
from ..ajustes import CHANCE_FALA_IA, VOLTA_RECENTE_S
from ..core.falas import (FORMATO_NOTA, MAX_POR_SITUACAO, Estoque, filtrar, montar_pedido, montar_pedido_nota,
                          situacao)
from ..log import log
from .ia_local import Cancelado, OllamaLocal

MINIMO = 6                      # abaixo disso a situação pede um lote
EXEMPLOS = 10


class FalasController:
    """Mantém o estoque de falas da IA e entrega uma de vez em quando."""

    def __init__(self, nome, jeito, conteudo, arquivo, nova_ia=OllamaLocal):
        self.nome, self.jeito = nome, jeito
        self.estoque = Estoque(arquivo)
        self.escritas = config.Notes(conteudo.notes)
        self.tristes = config.Notes(conteudo.notes_sad)
        self.nova_ia = nova_ia
        self.notas = None               # NotasController, ligado pelo app
        self._ia = None                 # o pedido em andamento
        self._tarefa = None
        self._resultado = None          # (situação, frases ou erro): a outra thread só escreve aqui
        self._proximo = float("-inf")
        self._voltou_ate = float("-inf")
        self._ultimo_aviso = None

    # ---------------- gerar ----------------

    def tick(self, now, permitido, ocioso, espera, intervalo):
        """Chamado a cada leitura dos sentidos: recolhe o que ficou pronto, interrompe ou começa um lote."""
        if self._tarefa is not None:
            if not self._tarefa.is_alive():
                self._recolher(permitido)
            elif not permitido or ocioso < espera:
                self.cancelar()
            return
        if not permitido or ocioso < espera or now < self._proximo or self.na_bateria():
            return
        nota = self.notas.sem_fala() if self.notas else None
        if nota:                                         # as notas que você liberou passam na frente
            self._proximo = now + intervalo
            self._rodar(nota, montar_pedido_nota(self.nome, self.jeito, nota[1]), FORMATO_NOTA)
            return
        alvo = self.estoque.mais_vazia()
        if self.estoque.quantas(alvo) >= min(MINIMO, MAX_POR_SITUACAO):
            return
        self._proximo = now + intervalo
        self._comecar(alvo)

    def _comecar(self, alvo):
        notas = self.tristes if alvo == "triste" else self.escritas
        notas.has_lines()                               # relê se mudou
        exemplos = random.sample(notas.lines, min(EXEMPLOS, len(notas.lines)))
        self._rodar(alvo, montar_pedido(self.nome, self.jeito, alvo, exemplos))

    def _rodar(self, alvo, *pedido):
        """Pede à IA em outra thread. `alvo`: a situação ou, para uma nota, (id, texto)."""
        ia = self._ia = self.nova_ia()
        self._resultado = None

        def rodar():
            try:
                self._resultado = (alvo, ia.gerar(*pedido))
            except Exception as erro:                    # nada da IA pode derrubar o pet
                self._resultado = (alvo, erro)

        self._tarefa = threading.Thread(target=rodar, daemon=True, name="falas-ia")
        self._tarefa.start()

    def _recolher(self, permitido):
        """Filtra e guarda o lote que terminou."""
        alvo, frases = self._resultado
        self._tarefa = self._ia = self._resultado = None
        if isinstance(frases, Cancelado):
            self._proximo = float("-inf")                # tenta de novo na próxima pausa sua
        elif isinstance(frases, Exception):
            self._avisar(f"sem falas novas: {frases}")
        elif permitido and isinstance(alvo, tuple):
            entraram = self.notas.guardar(alvo[0], filtrar(frases, [alvo[1], *self.notas.faladas]))
            self._avisar(f"nota: {entraram} de {len(frases)} falas aproveitadas")      # nunca a nota no log
        elif permitido:
            escritas = self.escritas.lines + self.tristes.lines
            maiusculas = sum(l.isupper() for l in self.escritas.lines) * 2 > len(self.escritas.lines)
            entraram = self.estoque.juntar(alvo, frases, escritas, maiusculas)
            self._avisar(f"{alvo}: {entraram} de {len(frases)} falas aproveitadas")

    def _avisar(self, texto):
        """Log sem repetir a mesma linha a cada tentativa."""
        if texto != self._ultimo_aviso:
            log(f"[falas] {texto}")
            self._ultimo_aviso = texto

    def cancelar(self):
        """Interrompe o pedido em andamento, se houver (você voltou, pausou, desligou ou fechou)."""
        if self._ia is not None:
            self._ia.cancelar()

    def na_bateria(self):
        """Diz se o computador está fora da tomada."""
        try:
            bateria = psutil.sensors_battery()
        except (AttributeError, OSError, RuntimeError):
            return False                                 # sistema sem essa leitura
        return bateria is not None and not bateria.power_plugged

    # ---------------- usar ----------------

    def voltou(self):
        """Você acabou de voltar: por um tempinho, a situação é essa."""
        self._voltou_ate = time.monotonic() + VOLTA_RECENTE_S

    def hora(self):
        """Hora do relógio (0 a 23)."""
        return datetime.now().hour

    def tem_de_trabalho(self):
        """Diz se há fala para quando você está programando."""
        return self.estoque.quantas("programando") > 0

    def falar(self, tipo, atividade, emocao, hora):
        """Uma fala da IA para este post-it, ou None para usar as escritas à mão (o mais comum)."""
        if emocao == "bravo" or random.random() >= CHANCE_FALA_IA:
            return None
        if tipo == "bilhete_triste":
            return self.estoque.pegar("triste")
        return self.estoque.pegar(situacao(atividade, emocao, hora, time.monotonic() < self._voltou_ate))
