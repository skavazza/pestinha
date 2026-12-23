"""
BUSCA DE MEMES - a janela em que você busca memes na internet e escolhe quais o pet pode trazer.

Mostra um por vez. Nada é gravado até você clicar em Guardar; os descartados somem da RAM.
Os guardados vão para a pasta de dados (memory/memes/<pet>/<pasta>/), nunca para pets/.
"""

import queue

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QImage, QImageReader, QPainter, QPixmap
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from .. import config, store
from ..mind import memes_web
from .estilo import FOLHA, Lista

LADO_MAXIMO = 900               # px do arquivo guardado: sobra para a tela e não ocupa muito disco
PIXELS_MAXIMOS = 40_000_000     # imagem maior que isso nem é aberta
FORMATOS = ("png", "jpeg", "webp")
PREVIA = QSize(480, 400)
PASTAS = [(e, config.EMOTION_NAMES[e].capitalize()) for e in config.EMOTIONS if e != "triste"]
PASTAS.append(("trabalhando", "Trabalhando (você programando)"))


def abrir_imagem(dados):
    """Os bytes como QImage de até LADO_MAXIMO, ou None se não for uma imagem ou for grande demais para abrir."""
    buffer = QBuffer()
    buffer.setData(QByteArray(dados))
    buffer.open(QIODevice.ReadOnly)
    leitor = QImageReader(buffer)
    leitor.setAutoTransform(True)
    if bytes(leitor.format()).decode() not in FORMATOS:
        return None
    tamanho = leitor.size()
    if not tamanho.isValid() or tamanho.width() * tamanho.height() > PIXELS_MAXIMOS:
        return None
    imagem = leitor.read()
    if imagem.isNull():
        return None
    if max(imagem.width(), imagem.height()) > LADO_MAXIMO:
        imagem = imagem.scaled(LADO_MAXIMO, LADO_MAXIMO, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    return imagem


def guardar(imagem: QImage, destino):
    """Grava uma cópia nova em PNG: do arquivo baixado ficam só os pontos da imagem, sem metadados."""
    limpa = QImage(imagem.size(), QImage.Format_ARGB32)
    limpa.fill(Qt.transparent)
    p = QPainter(limpa)
    p.drawImage(0, 0, imagem)
    p.end()
    saida = QBuffer()
    saida.open(QIODevice.WriteOnly)
    if not limpa.save(saida, "PNG"):
        raise OSError("a imagem não pôde ser convertida")
    store.write_bytes(destino, bytes(saida.data()))


class BuscaDeMemes(QDialog):
    """Escolhe o assunto, busca, e aprova ou descarta cada meme."""
    def __init__(self, paths, pet, parent=None, nova_busca=memes_web.Busca):
        """Abre vazia: só fala com a internet depois do clique em Buscar."""
        super().__init__(parent)
        self.pasta = paths.memes_baixados(pet)
        self.nova_busca = nova_busca
        self.busca = None
        self.vistos = set()
        self.espera = []                # (Meme, QImage) que você ainda não viu
        self.atual = None
        self.guardados = 0
        self.setWindowTitle(f"{config.APP_NOME} · Memes da internet")
        self.setStyleSheet(FOLHA)
        self.setMinimumWidth(PREVIA.width() + 40)

        raiz = QVBoxLayout(self)
        raiz.setSpacing(10)
        raiz.setContentsMargins(18, 16, 18, 16)
        titulo = QLabel(f"Memes para {config.load_pet(paths, pet)['nome']}")
        titulo.setObjectName("title")
        raiz.addWidget(titulo)
        aviso = QLabel("Ao clicar em Buscar, o programa pede memes públicos do Reddit ao site meme-api.com. Não vai nada "
                       "sobre você ou o que está fazendo, mas os sites veem o endereço da sua conexão (IP), como em "
                       "qualquer página. O que é marcado como adulto fica de fora, mas a marcação pode falhar. "
                       "O pet só traz os que você guardar.")
        aviso.setObjectName("hint")
        aviso.setWordWrap(True)
        raiz.addWidget(aviso)

        linha = QHBoxLayout()
        self.assunto = Lista()
        for sub, nome, _pasta in memes_web.ASSUNTOS:
            self.assunto.addItem(nome, sub)
        linha.addWidget(self.assunto, 1)
        self.buscar_botao = QPushButton("Buscar")
        self.buscar_botao.setObjectName("start")
        self.buscar_botao.clicked.connect(self.buscar)
        linha.addWidget(self.buscar_botao)
        raiz.addLayout(linha)

        self.previa = QLabel()
        self.previa.setAlignment(Qt.AlignCenter)
        self.previa.setFixedHeight(PREVIA.height())
        raiz.addWidget(self.previa)
        self.legenda = QLabel()
        self.legenda.setTextFormat(Qt.PlainText)            # texto de fora: nunca vira HTML
        self.legenda.setWordWrap(True)
        self.legenda.setAlignment(Qt.AlignCenter)
        raiz.addWidget(self.legenda)

        linha = QHBoxLayout()
        self.onde_rotulo = QLabel("Trazer quando ele estiver")
        linha.addWidget(self.onde_rotulo)
        self.onde = Lista()
        for pasta, nome in PASTAS:
            self.onde.addItem(nome, pasta)
        linha.addWidget(self.onde, 1)
        raiz.addLayout(linha)

        linha = QHBoxLayout()
        self.abrir = QPushButton("Abrir pasta")
        self.abrir.setToolTip("Para apagar um meme guardado, apague o arquivo")
        self.abrir.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.pasta))))
        linha.addWidget(self.abrir)
        linha.addStretch(1)
        self.descartar_botao = QPushButton("Descartar")
        self.descartar_botao.clicked.connect(self.proximo)
        linha.addWidget(self.descartar_botao)
        self.guardar_botao = QPushButton("Guardar")
        self.guardar_botao.setObjectName("start")
        self.guardar_botao.clicked.connect(self.aprovar)
        linha.addWidget(self.guardar_botao)
        raiz.addLayout(linha)
        for botao in (self.buscar_botao, self.abrir, self.descartar_botao, self.guardar_botao):
            botao.setAutoDefault(False)                     # Enter não aprova nem busca sem querer

        self.relogio = QTimer(self)
        self.relogio.timeout.connect(self._receber)
        self._mostrar("Escolha um assunto e clique em Buscar.")

    # ---------------- busca ----------------

    def buscar(self):
        """Começa uma busca nova; os memes chegam aos poucos."""
        self.espera.clear()
        self.atual = None
        sugerida = next(pasta for sub, _nome, pasta in memes_web.ASSUNTOS if sub == self.assunto.currentData())
        self.onde.setCurrentIndex(self.onde.findData(sugerida))
        self.busca = self.nova_busca(self.assunto.currentData(), self.vistos)
        self.relogio.start(100)
        self._mostrar("Buscando...")

    def _receber(self):
        """Pega o que a busca já trouxe."""
        while self.busca is not None:
            try:
                tipo, valor = self.busca.fila.get_nowait()
            except queue.Empty:
                return
            if tipo == "meme":
                self.vistos.add(valor.nome)
                imagem = abrir_imagem(valor.imagem)
                if imagem is not None:
                    self.espera.append((valor, imagem))
                    if self.atual is None:
                        self.proximo()
                    else:
                        self._atualizar()
                continue
            self._encerrar_busca()
            if self.atual is None:
                self._mostrar(valor or self._resumo("Nada novo por aqui. Busque de novo para ver outros."))
            else:
                self._atualizar()

    def _encerrar_busca(self):
        """Para a busca em andamento, se houver."""
        self.relogio.stop()
        if self.busca is not None:
            self.busca.cancelar()
            self.busca = None

    # ---------------- escolha ----------------

    def proximo(self):
        """Mostra o próximo meme; o anterior, se não foi guardado, some da RAM."""
        self.atual = self.espera.pop(0) if self.espera else None
        if self.atual is None:
            self._mostrar("Buscando mais..." if self.busca else self._resumo("Acabou. Busque de novo para ver outros."))
            return
        meme, imagem = self.atual
        escala = self.devicePixelRatioF()
        foto = QPixmap.fromImage(imagem.scaled(PREVIA * escala, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        foto.setDevicePixelRatio(escala)
        self.previa.setPixmap(foto)
        self.legenda.setText(meme.titulo)
        self._atualizar()

    def aprovar(self):
        """Guarda o meme na pasta escolhida e passa para o próximo; se não der, avisa e continua nele."""
        if self.atual is None:
            return
        meme, imagem = self.atual
        try:
            guardar(imagem, self.pasta / self.onde.currentData() / f"{meme.nome}.png")
        except OSError as erro:
            self.legenda.setText(f"Não consegui guardar: {erro}")
            return
        self.guardados += 1
        self.proximo()

    def _resumo(self, texto):
        """O texto com a conta dos guardados nesta janela."""
        return f"{texto}\nGuardados agora: {self.guardados}." if self.guardados else texto

    def _mostrar(self, texto):
        """Sem meme na tela: só uma mensagem no lugar dele."""
        self.previa.setText(texto)                          # setText também tira a imagem anterior
        self.legenda.clear()
        self._atualizar()

    def _atualizar(self):
        """Liga só os botões que fazem sentido agora."""
        tem = self.atual is not None
        for peca in (self.onde_rotulo, self.onde, self.descartar_botao, self.guardar_botao):
            peca.setEnabled(tem)
        self.descartar_botao.setText(f"Descartar ({len(self.espera)} na fila)" if tem and self.espera else "Descartar")
        self.buscar_botao.setEnabled(self.busca is None)
        self.assunto.setEnabled(self.busca is None)
        self.abrir.setEnabled(self.pasta.exists())

    def done(self, resultado):
        """Fechar de qualquer jeito para a busca e esquece o que não foi guardado."""
        self._encerrar_busca()
        self.espera.clear()
        self.atual = None
        super().done(resultado)
