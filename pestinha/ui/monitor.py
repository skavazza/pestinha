"""
NEURAL MONITOR - o que a rede está fazendo agora, sincronizado com o corpo.

    no alto    a última coisa que ele fez e por quê, e o que aprendeu com você (mind/motivos.py)
    esquerda   duas vistas, trocadas no título do cartão:
               cérebro    os neurônios em 3D, acendendo ao vivo (ui/grafo.py);
                          gira sozinho; arrastar gira, a roda aproxima, duplo clique volta;
                          os botões destacam áreas e um clique conta sobre o neurônio;
                          "O que aprendeu" mostra só as ligações que nasceram depois
               disparos   raster dos últimos 3 s, uma faixa por população;
                          faixa quieta fica apagada
    direita    agora      emoção, no plano valência x ativação, necessidades e protesto
               sentidos   entrada de cada canal e o quanto ele está habituado
               motores    expressões (com o parâmetro do corpo que controlam) e
                          decisões (com o limiar em que viram comportamento)

Abre pela bandeja ("Monitor neural"). Só grava o raster enquanto está aberto.
"""

import time

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QImage, QPainter, QPen

from ..ajustes import LIMIAR_CANTO_HZ, LIMIAR_FUGA_HZ, LIMIAR_SENTAR_HZ
from ..config import EMOTION_NAMES
from ..core.grafo import NASCEU, REGIOES, conversa_com, grupo_de, regiao_do_grupo
from ..core.humor import NOMES as NOMES_HUMOR
from ..mind.motivos import aprendido, ouviu, querendo, sonhando
from .estilo import APAGADO, BORDA, CARTAO, FUNDO, SUAVE, TEXTO, PainelFlutuante
from .grafo import GrafoVivo
from .rotulos import nome_canal
from ..core.nervous_system import DECISION_MOTORS, RASTER_BIN_MS
from ..core.protesto import STAGE_NAMES

# Uma cor por tipo de neurônio, a mesma em todo o painel (distinguíveis também com daltonismo).
SENTIDO = QColor("#3987e5")
EXCITA = QColor("#199e70")
INIBE = QColor("#9085e9")
MOTOR = QColor("#c98500")
COR_DO_TIPO = {0: SENTIDO, 1: EXCITA, 2: INIBE, 3: MOTOR}

NOME_DO_TIPO = {0: "sentido", 1: "excitatório", 2: "inibitório", 3: "motor"}

LINHAS = 6                      # do raster por população; a última fica vazia e separa uma da outra
HZ_CHEIO = 12.0                 # Hz que enche a barra de uma decisão
HABITUADO = 0.995               # eficácia abaixo disso: o canal já perdeu força, e o painel mostra quanto
QUADRO_MS = 50                  # da teia de neurônios
PAINEL_A_CADA = {"cérebro": 4, "disparos": 2}   # quadros entre dois desenhos do painel inteiro (números e barras)
FAIXA = 54                      # px das duas linhas: por que ele fez isso e o que aprendeu com você
LIMIARES = {"SENTAR": LIMIAR_SENTAR_HZ, "FUGIR": LIMIAR_FUGA_HZ, "CANTO": LIMIAR_CANTO_HZ}


def efeito_no_corpo(motor, tom):
    """O parâmetro do corpo que cada motor de expressão controla, com o valor de agora."""
    return {
        "WANDER": lambda: f"{tom.speed():.0f} px/s · janela {tom.climb_chance():.0%}",
        "WATCH": lambda: f"fixa o cursor {tom.watch():.0%}",
        "CHEER": lambda: f"pulinho {tom.hop_chance():.0%} · {tom.hop_power():.0f} px/s",
        "STARTLE": lambda: f"força do pulo {tom.startle_power():.0f}",
        "DROWSE": lambda: f"pálpebra +{tom.lid_droop():.2f}",
        "ANGRY": lambda: f"tremor {tom.shake():.1f} px",
        "SAD": lambda: f"vigor {tom.vigor():.0%}",
        "SETTLE": lambda: f"balanço {tom.sway():.1f}°",
    }[motor]()


def o_que_mudou(brain, quantas=3):
    """O efeito do aprendizado nos sentidos que mais mudaram: ['música: mais calma, menos frustração']."""
    por_sentido = {}
    for canal, alvo, peso in brain.learned_summary(brain.learned.size):
        if abs(peso) >= NASCEU:
            por_sentido.setdefault(canal, ([], []))[peso < 0].append(nome_canal(alvo))
    def frase(mais, menos):
        """'mais a e b, menos c'."""
        return ", ".join(f"{quanto} {' e '.join(nomes)}" for quanto, nomes in (("mais", mais), ("menos", menos)) if nomes)
    return [f"{nome_canal(canal)}: {frase(*efeitos)}" for canal, efeitos in list(por_sentido.items())[:quantas]]


def ha_quanto_tempo(segundos):
    """'agora', 'há 12 s', 'há 3 min' ou 'há 2 h'."""
    if segundos < 2:
        return "agora"
    if segundos < 60:
        return f"há {segundos:.0f} s"
    return f"há {segundos // 60:.0f} min" if segundos < 3600 else f"há {segundos // 3600:.0f} h"


def resumir(disparos, pools):
    """
    Junta os neurônios de cada população em poucas linhas (disparou alguém do grupo, a linha acende),
    para toda população ter a mesma altura. Recebe N x T; devolve (len(pools) * LINHAS) x T.
    """
    saida = np.zeros((len(pools) * LINHAS, disparos.shape[1]), dtype=bool)
    neuronios, colunas = np.nonzero(disparos)
    linha_de = np.full(disparos.shape[0], -1)
    for i, pool in enumerate(pools):
        linhas = min(LINHAS - 1, pool["n"])
        linha_de[pool["start"]:pool["start"] + pool["n"]] = i * LINHAS + np.arange(pool["n"]) * linhas // pool["n"]
    linhas = linha_de[neuronios]
    saida[linhas[linhas >= 0], colunas[linhas >= 0]] = True
    return saida


class NeuralMonitor(PainelFlutuante):
    """Janela de diagnóstico: mostra os disparos da rede, a atividade dos motores e as necessidades do pet em tempo real."""
    def __init__(self, app, default_pos):
        """Cria a janela do monitor e um relógio para redesenhar."""
        super().__init__(app, "neural", f"{app.nome} · Monitor neural", (1180, 762), (980, 682), default_pos)
        self.vista = "cérebro"
        self.grafo = GrafoVivo(app.brain, COR_DO_TIPO)
        self._caixa = None              # área do cérebro 3D, onde arrastar gira em vez de mover o painel
        self._giro_de = None            # último ponto do mouse enquanto gira
        self._apertou_em = None         # onde o botão desceu: soltar sem arrastar é um clique
        self._botoes = {}               # área do cérebro, "aprendeu" ou "girar" -> área clicável
        self._conversa = (None, None)   # neurônio escolhido e com quem ele conversa
        self._abas = {}                 # vista -> área clicável, preenchida ao desenhar
        self._quadros = 0
        self._ultimo = time.monotonic()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._quadro)

    def _quadro(self):
        """Move a teia e redesenha só o que mudou: ela a cada quadro, o painel inteiro de vez em quando."""
        agora = time.monotonic()
        self.grafo.avancar(min(0.1, agora - self._ultimo))
        self._ultimo = agora
        self._quadros += 1
        if self._quadros % PAINEL_A_CADA[self.vista] == 0:
            self.update()
        elif self.vista == "cérebro":
            self.update(self._areas()[1].toAlignedRect())

    def showEvent(self, event):
        """Ao abrir, a rede passa a gravar os disparos para o desenho."""
        super().showEvent(event)
        self.app.brain.recording = True
        self.grafo.reiniciar()
        self._ultimo = time.monotonic()
        self.timer.start(QUADRO_MS)

    def hideEvent(self, event):
        """Ao fechar, a rede para de gravar e apaga o histórico de disparos (economiza memória)."""
        self.timer.stop()
        self._giro_de = None
        self.grafo.girando = False
        self.app.brain.recording = False
        self.app.brain.raster.clear()
        super().hideEvent(event)

    def mousePressEvent(self, event):
        """No nome de uma vista, troca o cartão da esquerda; no cérebro, gira; no resto, arrasta o painel."""
        if event.button() == Qt.LeftButton:
            for vista, aba in self._abas.items():
                if aba.contains(event.position()):
                    self.vista = vista
                    self.update()
                    return
            for botao, onde in self._botoes.items() if self.vista == "cérebro" else ():
                if onde.contains(event.position()):
                    if botao == "girar":
                        self.grafo.sozinho = not self.grafo.sozinho
                    elif botao == "aprendeu":
                        self.grafo.so_aprendido = not self.grafo.so_aprendido
                        self.grafo.escolhido = None
                    else:
                        self.grafo.alternar_area(botao)
                    self.update()
                    return
            if self._no_cerebro(event.position()):
                self._giro_de = self._apertou_em = event.position()
                self.grafo.girando = True
                return
        super().mousePressEvent(event)

    def _no_cerebro(self, ponto):
        """O ponto está sobre o cérebro 3D?"""
        return self.vista == "cérebro" and self._caixa is not None and self._caixa.contains(ponto)

    def mouseMoveEvent(self, event):
        """Gira o cérebro, se foi nele que você clicou; senão move o painel."""
        if self._giro_de is None:
            super().mouseMoveEvent(event)
            return
        andou = event.position() - self._giro_de
        self._giro_de = event.position()
        self.grafo.girar(andou.x(), andou.y())              # o próximo quadro desenha

    def mouseReleaseEvent(self, event):
        """Para de girar, ou solta o painel."""
        if self._giro_de is None:
            super().mouseReleaseEvent(event)
        elif event.button() == Qt.LeftButton:
            self._giro_de = None
            self.grafo.girando = False
            if (event.position() - self._apertou_em).manhattanLength() < 4:
                self.grafo.escolher(event.position())
                self.update()

    def mouseDoubleClickEvent(self, event):
        """Duplo clique no cérebro volta à vista inicial."""
        if event.button() == Qt.LeftButton and self._no_cerebro(event.position()):
            self.grafo.vista_inicial()
            self.grafo.escolhido = None
        else:
            super().mouseDoubleClickEvent(event)

    def wheelEvent(self, event):
        """A roda do mouse aproxima e afasta o cérebro."""
        if self._no_cerebro(event.position()):
            self.grafo.aproximar(event.angleDelta().y() / 120.0, event.position(), self._caixa)
            event.accept()
        else:
            super().wheelEvent(event)

    # ---------------- desenho ----------------

    def _areas(self):
        """A área livre abaixo do cabeçalho e do motivo e, dentro dela, a do cartão da esquerda."""
        area = QRectF(self.rect()).adjusted(14, 44 + FAIXA + 10, -14, -14)
        return area, QRectF(area.left(), area.top(), area.width() * 0.42, area.height())

    def paintEvent(self, event):
        """Desenha o monitor: cabeçalho, a vista da esquerda e cartões (estes, só se a área deles mudou)."""
        p = QPainter(self)
        self._moldura(p)
        area, esquerda = self._areas()
        if self.vista == "cérebro":
            self._cerebro(p, esquerda)
        else:
            self._raster(p, esquerda)
        if esquerda.toAlignedRect().contains(event.rect()):
            p.end()
            return
        self._cabecalho(p, QRectF(area.left(), 10, area.width(), 26))
        self._motivo(p, QRectF(area.left(), 44, area.width(), FAIXA))
        vao = 10
        x, w = esquerda.right() + vao, area.width() - esquerda.width() - vao
        livre = area.height() - 2 * vao
        y = area.top()
        for desenhar, parte in ((self._agora, 0.25), (self._sentidos, 0.42), (self._motores, 0.33)):
            desenhar(p, QRectF(x, y, w, livre * parte))
            y += livre * parte + vao
        p.end()

    def _motivo(self, p, area):
        """Duas linhas: o que ele fez por último, por quê e há quanto tempo; e os costumes que aprendeu."""
        p.setPen(QPen(BORDA, 1))
        p.setBrush(CARTAO)
        p.drawRoundedRect(area, 10, 10)
        motivos = self.app.motivos
        dentro = area.adjusted(14, 0, -14, 0)
        dentro, embaixo = dentro.adjusted(0, 5, 0, -26), dentro.adjusted(0, 28, 0, -5)
        cena = self.app.sonhos.cena
        quer = querendo(self.app.desejos) if self.app.perms["desejos"] and time.monotonic() % 16 < 8 else None
        self._texto(p, embaixo, sonhando(cena) if cena else ouviu(self.app.palavras) if self.app.palavras.fala
                    else quer or aprendido(self.app.costumes, preferida=self.app.preferencias.preferida())
                    or "Ainda está aprendendo em que horas você gosta de companhia.", SUAVE, 12)
        if motivos.texto is None:
            self._texto(p, dentro, "Ele ainda não fez nada. Aqui aparece a última ação e o motivo.", SUAVE, 13)
            return
        self._texto(p, dentro.adjusted(0, 0, -80, 0), motivos.texto, TEXTO, 13, forte=True)
        self._texto(p, dentro, ha_quanto_tempo(time.monotonic() - motivos.quando), SUAVE, 11, lado=Qt.AlignRight)

    def _cabecalho(self, p, area):
        """Nome do pet e a legenda das cores."""
        self._texto(p, area.adjusted(4, 0, 0, 0), self.windowTitle(), TEXTO, 15, forte=True)
        x = area.right() - 40                       # o canto é do botão de fechar
        for nome, cor in (("motor", MOTOR), ("inibitório", INIBE), ("excitatório", EXCITA), ("sentido", SENTIDO)):
            largura = self._fonte(11)[1].horizontalAdvance(nome) + 2
            x -= largura
            self._texto(p, QRectF(x, area.top(), largura, area.height()), nome, SUAVE, 11)
            p.setPen(Qt.NoPen)
            p.setBrush(cor)
            p.drawEllipse(QPointF(x - 9, area.center().y() + 1), 4, 4)
            x -= 28

    def _abrir_vista(self, p, area, detalhe):
        """O cartão da esquerda, com as duas vistas no lugar do título: a atual acesa e sublinhada."""
        dentro = self._cartao(p, area, "", detalhe)
        x = dentro.left()
        for vista in ("cérebro", "disparos"):
            nome = vista.capitalize()
            largura = self._fonte(13, True)[1].horizontalAdvance(nome) + 2
            linha = QRectF(x, dentro.top() - 24, largura, 18)
            atual = vista == self.vista
            self._texto(p, linha, nome, TEXTO if atual else SUAVE, 13, forte=True)
            if atual:
                p.setPen(QPen(SENTIDO, 2))
                p.drawLine(QPointF(x, linha.bottom() + 2), QPointF(x + largura - 2, linha.bottom() + 2))
            self._abas[vista] = linha.adjusted(-7, -7, 7, 7)
            x += largura + 16
        return dentro

    def _cerebro(self, p, area):
        """O cérebro em 3D, acendendo com os disparos de verdade."""
        dentro = self._abrir_vista(p, area, "arraste: girar · roda: zoom · clique: ver o neurônio")
        altura = self._areas_do_cerebro(p, dentro)
        self._caixa = dentro.adjusted(0, altura, 0, -20)
        self.grafo.desenhar(self, p, self._caixa)
        if self.app.brain.learned_summary(1) and not self.grafo.so_aprendido:
            self._texto(p, QRectF(dentro.left(), dentro.bottom() - 14, dentro.width(), 14),
                        "linhas claras: o que ele aprendeu com você", SUAVE, 11)
        if self.grafo.escolhido is not None:
            self._neuronio(p, self._caixa, self.grafo.escolhido)
        elif self.grafo.so_aprendido:
            self._aprendizado(p, self._caixa)

    def _areas_do_cerebro(self, p, dentro):
        """Os botões das áreas, em quantas linhas couberem, o do aprendizado e o de girar sozinho. Devolve a altura que ocuparam."""
        x, y = dentro.left(), dentro.top()
        for botao, nome in (*((chave, r[0]) for chave, r in REGIOES.items()), ("aprendeu", "O que aprendeu"),
                            ("girar", "Girar sozinho")):
            ligado = {"girar": self.grafo.sozinho, "aprendeu": self.grafo.so_aprendido}.get(botao, botao in self.grafo.areas)
            largura = self._fonte(11)[1].horizontalAdvance(nome) + 16
            if x + largura > dentro.right() + 1:
                x, y = dentro.left(), y + 26
            onde = QRectF(x, y, largura, 21)
            p.setPen(QPen(SENTIDO if ligado else BORDA, 1))
            p.setBrush(FUNDO)
            p.drawRoundedRect(onde, 5, 5)
            self._texto(p, onde, nome, TEXTO if ligado else SUAVE, 11, lado=Qt.AlignHCenter)
            self._botoes[botao] = onde
            x += largura + 5
        return y + 26 - dentro.top()

    def _neuronio(self, p, caixa, i):
        """O cartão do neurônio clicado: o que ele é, quanto disparou agora e com quem conversa."""
        brain = self.app.brain
        if self._conversa[0] != i:
            self._conversa = i, conversa_com(brain, i)
        recebe, manda = self._conversa[1]
        grupo = grupo_de(brain, i)
        titulo, sobre, _pops = REGIOES[regiao_do_grupo(grupo["name"])]
        vezes = sum(bool(coluna[i]) for coluna in brain.raster)
        def lista(quem, vazio):
            """Os nomes, com os que freiam marcados."""
            return ", ".join(nome_canal(n) + (" (freia)" if peso < 0 else "") for n, peso in quem) or vazio
        linhas = (f"{titulo}: {sobre} · {NOME_DO_TIPO[int(brain.kind[i])]}",
                  f"Disparou {vezes} {'vez' if vezes == 1 else 'vezes'} nos últimos 3 s"
                  f" · grupo a {brain.pool_rates()[grupo['name']]:.0f} Hz",
                  "Recebe de: " + lista(recebe, "o mundo, pelos sentidos"),
                  "Manda para: " + lista(manda, "o corpo dele"))
        self._ficha(p, caixa, f"{nome_canal(grupo['name']).capitalize()} · neurônio {i - grupo['start'] + 1} de {grupo['n']}",
                    linhas)

    def _aprendizado(self, p, caixa):
        """O cartão de "O que aprendeu": quantas ligações nasceram e o que elas mudaram nele."""
        nasceram, mudaram, _pares, _puxa = self.grafo.aprendizado()[1]
        if not nasceram:
            self._ficha(p, caixa, "Nenhuma ligação nova ainda",
                        ("Elas nascem com carinho, dispensas e castigos: o que acontecia", "na hora passa a mexer com o que ele sente."))
            return
        self._ficha(p, caixa, f"{nasceram} ligações nasceram · {mudaram} já existiam e mudaram",
                    (*o_que_mudou(self.app.brain), "verde: anima · roxo: freia · só as mais fortes no desenho"))

    def _ficha(self, p, caixa, titulo, linhas):
        """Um cartão sobre a parte de baixo do cérebro, com um título e até quatro linhas."""
        cartao = QRectF(caixa.left(), caixa.bottom() - 102, caixa.width(), 102)
        p.setPen(QPen(BORDA, 1))
        p.setBrush(FUNDO)
        p.drawRoundedRect(cartao, 8, 8)
        dentro = cartao.adjusted(12, 8, -12, -8)
        self._texto(p, QRectF(dentro.left(), dentro.top(), dentro.width(), 18), titulo, TEXTO, 13, forte=True)
        for k, linha in enumerate(linhas):
            self._texto(p, QRectF(dentro.left(), dentro.top() + 20 + 17 * k, dentro.width(), 16), linha, SUAVE, 11)

    def _raster(self, p, area):
        """Desenha os disparos dos últimos 3 segundos: uma faixa por população, com o nome aceso se disparou."""
        brain = self.app.brain
        dentro = self._abrir_vista(p, area, "últimos 3 segundos")
        nomes_w = 118
        eixo_h = 16
        vao = 8                                             # entre sentidos, interneurônios e motores
        caixa = dentro.adjusted(nomes_w, 0, 0, -eixo_h)
        faixa = (caixa.height() - 2 * vao) / len(brain.pools)

        colunas = brain.raster.maxlen
        bins = list(brain.raster)
        disparos = np.stack(bins, axis=1) if bins else np.zeros((brain.N, 1), dtype=bool)

        p.setPen(QPen(BORDA, 1))
        segundos = colunas * RASTER_BIN_MS // 1000
        for s in range(segundos + 1):                       # uma linha vertical por segundo
            x = caixa.left() + caixa.width() * s / segundos
            p.drawLine(QPointF(x, caixa.top()), QPointF(x, caixa.bottom()))
            rotulo = "agora" if s == segundos else f"−{segundos - s} s"
            lado = Qt.AlignLeft if s == 0 else Qt.AlignRight if s == segundos else Qt.AlignHCenter
            rx = x if s == 0 else x - 60 if s == segundos else x - 30
            self._texto(p, QRectF(rx, caixa.bottom() + 3, 60, eixo_h), rotulo, SUAVE, 10, lado=lado)
            p.setPen(QPen(BORDA, 1))

        y = caixa.top()
        for grupo in ("sensory", "inter", "motor"):
            pools = [pool for pool in brain.pools if pool["group"] == grupo]
            aceso = resumir(disparos, pools)
            rgba = np.zeros((*aceso.shape, 4), dtype=np.uint8)
            for i, pool in enumerate(pools):
                cor = COR_DO_TIPO[int(brain.kind[pool["start"]])]
                linhas = slice(i * LINHAS, (i + 1) * LINHAS)
                rgba[linhas][aceso[linhas]] = (cor.red(), cor.green(), cor.blue(), 255)
                ativo = bool(aceso[linhas].any())
                self._texto(p, QRectF(dentro.left(), y + i * faixa, nomes_w - 10, faixa), nome_canal(pool["name"]),
                            TEXTO if ativo else APAGADO, 10, lado=Qt.AlignRight)
            altura = faixa * len(pools)
            imagem = QImage(rgba.data, rgba.shape[1], rgba.shape[0], 4 * rgba.shape[1], QImage.Format_RGBA8888)
            largura = caixa.width() * rgba.shape[1] / colunas     # o "agora" fica sempre na borda direita
            p.drawImage(QRectF(caixa.right() - largura, y, largura, altura), imagem)
            y += altura + vao

    def _agora(self, p, area):
        """Emoção, necessidades e protesto."""
        app = self.app
        nome = ("SONHANDO" if app.sonhos.cena else "DORMINDO") if app.asleep else EMOTION_NAMES.get(app.pet_state.emotion, app.pet_state.emotion)
        dentro = self._cartao(p, area, "Agora")
        lado = dentro.height()
        self._plano_da_emocao(p, QRectF(dentro.right() - lado * 1.5, dentro.top() - 22, lado * 1.5, lado + 22))
        w = dentro.width() - lado * 1.5 - 20

        self._texto(p, QRectF(dentro.left(), dentro.top() - 4, w, 26), nome.capitalize(), TEXTO, 21, forte=True)
        self._texto(p, QRectF(dentro.left() + w / 2, dentro.top() - 4, w / 2, 26),
                    f"humor {NOMES_HUMOR[app.humor.faixa]} ({app.humor.valor:+.2f})", SUAVE, 11, lado=Qt.AlignRight)
        y = dentro.top() + 28
        passo = (dentro.bottom() - y) / 5
        d = app.drives
        for rotulo, valor in (("energia", d.energy), ("estimulação", d.stimulation), ("carência", d.contact)):
            self._texto(p, QRectF(dentro.left(), y, 74, passo), rotulo, SUAVE, 11)
            self._barra(p, dentro.left() + 78, y + passo / 2 - 2, w - 78 - 40, valor, SUAVE)
            self._texto(p, QRectF(dentro.left() + w - 36, y, 36, passo), f"{valor:.0%}", TEXTO, 11, lado=Qt.AlignRight)
            y += passo
        pr = app.protest
        self._texto(p, QRectF(dentro.left(), y, w, passo),
                    f"protesto: {STAGE_NAMES[pr.stage]} · insatisfação {pr.grievance:.2f} · revoluções {pr.revolutions}",
                    SUAVE, 11)
        cutucada = app.last_poke_response
        self._texto(p, QRectF(dentro.left(), y + passo, w, passo),
                    "última cutucada: " + ("nenhuma ainda" if cutucada is None else f"resposta {cutucada:.2f}"), SUAVE, 11)

    def _plano_da_emocao(self, p, area):
        """O ponto da emoção: para a direita, mais feliz; para cima, mais agitado."""
        emo = self.app.emotion
        p.setPen(QPen(BORDA, 1))
        p.setBrush(FUNDO)
        p.drawRoundedRect(area, 8, 8)
        c = area.center()
        p.drawLine(QPointF(area.left(), c.y()), QPointF(area.right(), c.y()))
        p.drawLine(QPointF(c.x(), area.top()), QPointF(c.x(), area.bottom()))
        for nome, sx, sy in (("bravo", -1, -1), ("feliz", 1, -1), ("triste", -1, 1), ("contente", 1, 1)):
            canto = QRectF(area.left() + 8, area.top() + 4, area.width() - 16, area.height() - 8)
            p.setFont(self._fonte(10)[0])
            p.setPen(APAGADO)
            p.drawText(canto, (Qt.AlignLeft if sx < 0 else Qt.AlignRight)
                       | (Qt.AlignTop if sy < 0 else Qt.AlignBottom), nome)
        ponto = QPointF(c.x() + max(-1.0, min(1.0, emo.valence)) * (area.width() / 2 - 10),
                        c.y() - max(-1.0, min(1.0, emo.arousal)) * (area.height() / 2 - 10))
        p.setPen(QPen(FUNDO, 2))
        p.setBrush(TEXTO)
        p.drawEllipse(ponto, 6, 6)

    def _sentidos(self, p, area):
        """Cada canal: a entrada de agora na barra e, se ele já se acostumou, quanto da força restou."""
        brain = self.app.brain
        dentro = self._cartao(p, area, "Sentidos", "barra: entrada agora · %: força que resta (habituação)")
        eficacia = brain.efficacy()
        nomes = brain.sensory_names
        colunas, vao = 3, 18
        por_coluna = -(-len(nomes) // colunas)
        w = (dentro.width() - vao * (colunas - 1)) / colunas
        passo = dentro.height() / por_coluna
        for i, canal in enumerate(nomes):
            x = dentro.left() + (i // por_coluna) * (w + vao)
            y = dentro.top() + (i % por_coluna) * passo
            entrada = self.app.intensities.get(canal, 0.0)
            habituado = eficacia[canal] < HABITUADO
            texto_h = passo - 6
            self._texto(p, QRectF(x, y, w - (34 if habituado else 0), texto_h), nome_canal(canal),
                        TEXTO if entrada > 0.02 else SUAVE, 11)
            if habituado:
                self._texto(p, QRectF(x + w - 34, y, 34, texto_h), f"{eficacia[canal]:.0%}", TEXTO, 11,
                            lado=Qt.AlignRight)
            self._barra(p, x, y + texto_h, w, entrada, SENTIDO, 3.0)

    def _motores(self, p, area):
        """Expressões, com o que mudam no corpo, e decisões, com a marca do limiar."""
        brain, tom = self.app.brain, self.app.behavior.tone
        dentro = self._cartao(p, area, "Motores")
        hz = brain.motor_activity()
        vao = 22
        larguras = ((dentro.width() - vao) * 0.57, (dentro.width() - vao) * 0.43)
        passo = (dentro.height() - 16) / max(len(tom.r), len(DECISION_MOTORS))
        for coluna, (titulo, motores) in enumerate((
                ("expressões · corpo desligado" if self.app.sonhos.cena else "expressões → corpo", list(tom.r)),
                ("decisões · risco = limiar", [m for m in brain.motor_names if m in DECISION_MOTORS]))):
            w = larguras[coluna]
            x = dentro.left() + coluna * (larguras[0] + vao)
            self._texto(p, QRectF(x, dentro.top() - 3, w, 15), titulo, SUAVE, 11)
            nome_w = 68 if coluna == 0 else 116
            for i, motor in enumerate(motores):
                y = dentro.top() + 16 + i * passo
                ativo = hz[motor] >= 0.05
                self._texto(p, QRectF(x, y, nome_w, passo), nome_canal(motor), TEXTO if ativo else SUAVE, 11)
                bx = x + nome_w + 6
                bw = 40 if coluna == 0 else w - nome_w - 6 - 48
                valor = tom.r[motor] if coluna == 0 else hz[motor] / HZ_CHEIO
                self._barra(p, bx, y + passo / 2 - 2, bw, valor, MOTOR)
                if motor in LIMIARES:
                    risco = bx + bw * min(1.0, LIMIARES[motor] / HZ_CHEIO)
                    p.setPen(QPen(TEXTO, 1.5))
                    p.drawLine(QPointF(risco, y + passo / 2 - 5), QPointF(risco, y + passo / 2 + 5))
                self._texto(p, QRectF(bx + bw + 4, y, 44, passo), f"{hz[motor]:.1f} Hz",
                            TEXTO if ativo else APAGADO, 11, lado=Qt.AlignRight)
                if coluna == 0:
                    self._texto(p, QRectF(bx + bw + 56, y, x + w - bx - bw - 56, passo),
                                efeito_no_corpo(motor, tom), SUAVE, 11)
