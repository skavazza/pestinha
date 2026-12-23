"""
UI - tela inicial de permissões, ícone na bandeja e atalho de pânico.
"""

import os

from .. import plataforma

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QAction, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSystemTrayIcon,
    QWidget,
    QVBoxLayout,
)

from .. import config
from ..core.musica import GostoDaPessoa, GostoDoPet, resumo_musical
from ..core.rotina import Rotina
from ..sense import timeline
from ..store import apagar_arquivo
from ..core.atalhos import ATALHOS_MAXIMO, Atalhos
from ..core.emotion import EYE_SHAPES
from ..body.desenho_polvo import POSES, draw_polvo
from ..body.desenho_rosto import PADRAO, draw_face
from .busca_memes import BuscaDeMemes
from .estilo import FOLHA, Deslizante, Interruptor, Lista

def face_icon(emotion="observando", aparencia=PADRAO):
    """Ícone da bandeja e das janelas: o rosto do pet desenhado numa imagem pequena."""
    pix = QPixmap(128, 128)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(64, 64)
    if aparencia.corpo == "polvo":
        p.translate(0, 4)
        p.scale(1.08, 1.08)                 # os tentáculos quase encostam na borda: no ícone pequeno, cada pixel conta
        draw_polvo(p, EYE_SHAPES[emotion], (0.0, 0.0), 1.0, emotion, False, aparencia, POSES[emotion], 0.0)
    else:
        p.scale(0.95, 0.95)
        draw_face(p, EYE_SHAPES[emotion], emotion=emotion, aparencia=aparencia)
    p.end()
    return QIcon(pix)


NIVEIS = {-2: "bem menos", -1: "menos", 0: "o jeito dele", 1: "mais", 2: "bem mais"}


class SettingsDialog(QDialog):
    """
    Tela inicial (e de configurações, pela bandeja). Cada mudança é gravada
    na hora e avisada por `changed`, então vale na sessão em andamento.
    """

    changed = Signal(dict)
    wipe_all = Signal()
    history_wiped = Signal()

    def __init__(self, perms, paths, first_run=True):
        """Tela de permissões e configurações. Trabalha numa cópia das permissões: cada mudança é avisada ao app na hora."""
        super().__init__()
        self.perms = dict(perms)           # cópia: só o app grava, pela transição certa
        self.paths = paths
        self.setWindowTitle(config.APP_NOME)
        self.setStyleSheet(FOLHA)
        self.setMinimumWidth(480)
        # cabe na tela: o conteúdo rola dentro da janela, e o botão de começar fica sempre visível
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(540, min(760, int(screen.height() * 0.85)))
        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(scroll.Shape.NoFrame)
        content = QWidget()
        content.setObjectName("conteudo")
        scroll.setWidget(content)
        outer.addWidget(scroll, 1)
        self._outer = outer
        self.boxes = {}
        self.descricoes = {}

        root = QVBoxLayout(content)
        root.setSpacing(12)
        root.setContentsMargins(6, 4, 10, 8)
        title = QLabel(config.APP_NOME)
        title.setObjectName("title")
        root.addWidget(title)
        if first_run:
            welcome = QLabel(
                f"Bem-vindo! O {config.APP_NOME} vê só o nome dos programas, o tempo sem usar o teclado e "
                "as janelas para pousar. Nunca lê o conteúdo de nada. Detalhes em PRIVACIDADE.md.\n"
                "Escolha abaixo o que ele pode fazer e clique em Começar. Tudo pode ser mudado depois.")
            welcome.setObjectName("hint")
            welcome.setWordWrap(True)
            root.addWidget(welcome)
        hint = QLabel("Escolha o que o pet pode fazer nesta sessão. Fica salvo para a próxima.")
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        root.addWidget(hint)

        top = QGroupBox("Geral")
        top_layout = QVBoxLayout(top)
        self.active_box = Interruptor(f"{config.APP_NOME} ligado")
        self.active_box.setChecked(perms["ativo"])
        self.active_box.toggled.connect(lambda on: self._set("ativo", on))
        top_layout.addWidget(self.active_box)
        if plataforma.TEM_INICIO_AUTOMATICO:
            self.inicio_box = Interruptor(f"Abrir o {config.APP_NOME} ao entrar no {plataforma.NOME_DO_SISTEMA}")
            self.inicio_box.setChecked(plataforma.inicia_com_sistema())
            self.inicio_box.toggled.connect(self._definir_inicio)
            top_layout.addWidget(self.inicio_box)
        if not perms["ativo"]:
            warn = QLabel(f"O pânico desligou o {config.APP_NOME} na última vez. Marque acima para religar.")
            warn.setObjectName("hint")
            warn.setWordWrap(True)
            top_layout.addWidget(warn)

        pet_row = QHBoxLayout()
        pet_row.addWidget(QLabel("Personagem"))
        self.pet_combo = Lista()
        for pet_id in config.list_pets(self.paths):            # só pets/<id>.json; memória antiga não conta
            self.pet_combo.addItem(config.load_pet(self.paths, pet_id)["nome"], pet_id)
        atual = config.escolher_pet(self.paths, perms["pet"])
        self.pet_combo.setCurrentIndex(max(0, self.pet_combo.findData(atual)))
        self.pet_combo.currentIndexChanged.connect(self._trocar_pet)
        pet_row.addWidget(self.pet_combo, 1)
        top_layout.addLayout(pet_row)
        self.pet_aviso = QLabel("Vale na próxima vez que abrir. Cada personagem tem a própria memória.")
        self.pet_aviso.setObjectName("hint")
        self.pet_aviso.setWordWrap(True)
        self.pet_aviso.setVisible(not first_run)
        top_layout.addWidget(self.pet_aviso)
        root.addWidget(top)
        self.tracos = {}
        if not first_run:
            root.addWidget(self._grupo_personalidade())

        for group_title, items in config.PERMISSION_GROUPS:
            group = QGroupBox(group_title)
            layout = QVBoxLayout(group)
            layout.setSpacing(2)
            for key, label, description in items:
                box = Interruptor(label)
                box.setChecked(bool(perms[key]))
                box.setToolTip(description)
                box.toggled.connect(lambda on, k=key: self._set(k, on))
                self.boxes[key] = box
                layout.addWidget(box)
                desc = QLabel(description)
                desc.setObjectName("hint")
                desc.setWordWrap(True)
                desc.setContentsMargins(0, 0, Interruptor.CHAVE_W + 16, 10)
                self.descricoes[key] = desc
                layout.addWidget(desc)
                if key == "gosto_musical":
                    self.musica_resumo = QLabel()
                    self.musica_resumo.setWordWrap(True)
                    self.musica_resumo.setContentsMargins(0, 0, Interruptor.CHAVE_W + 16, 12)
                    layout.addWidget(self.musica_resumo)
                if key == "horarios":
                    self.horarios_resumo = QLabel()
                    self.horarios_resumo.setWordWrap(True)
                    self.horarios_resumo.setContentsMargins(0, 0, Interruptor.CHAVE_W + 16, 12)
                    layout.addWidget(self.horarios_resumo)
            if group_title == "Travessuras":
                self.resumo = self._asset_summary()
                layout.addWidget(self.resumo)
                buscar = QPushButton("Buscar memes na internet...")
                buscar.clicked.connect(self._buscar_memes)
                layout.addSpacing(8)
                layout.addWidget(buscar)
            if group_title == "Rotina":
                row = QHBoxLayout()
                self.history_label = QLabel()
                self.history_label.setObjectName("hint")
                row.addWidget(self.history_label, 1)
                wipe = QPushButton("Apagar histórico")
                wipe.clicked.connect(self._wipe_history)
                row.addWidget(wipe)
                layout.addLayout(row)
                layout.addSpacing(8)
                everything = QPushButton(f"Apagar todos os dados do {config.APP_NOME}")
                everything.clicked.connect(self._wipe_everything)
                everything.setObjectName("perigo")
                layout.addWidget(everything)
                layout.addSpacing(8)
                # espaços invisíveis deixam o caminho quebrar em qualquer ponto, por mais comprido que seja
                caminho = "\u200b".join(str(self.paths.memory))
                pasta = QLabel(f"Pasta de dados: {caminho}")
                pasta.setObjectName("hint")
                pasta.setWordWrap(True)
                layout.addWidget(pasta)
                self._update_history_label()
                self._mostrar_horarios()
                self._mostrar_musica()
            root.addWidget(group)

        if not first_run:
            root.addWidget(self._grupo_programas())

        panic = QLabel(f"Pânico (desliga tudo e fica desligado): {config.PANIC_HOTKEY_TEXT}")
        panic.setObjectName("hint")
        root.addWidget(panic)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        if first_run:
            leave = QPushButton("Sair")
            leave.clicked.connect(self.reject)
            buttons.addWidget(leave)
            go = QPushButton("Começar")
            go.setObjectName("start")
            go.clicked.connect(self.accept)
        else:
            go = QPushButton("Fechar")
            go.setObjectName("start")
            go.clicked.connect(self.accept)
        buttons.addWidget(go)
        self._outer.addLayout(buttons)

        self._sync_enabled()

    def _grupo_personalidade(self):
        """Um controle por traço, do personagem escolhido em cima."""
        grupo = QGroupBox("Personalidade")
        layout = QVBoxLayout(grupo)
        layout.setSpacing(2)
        self.personalidade_hint = QLabel()
        self.personalidade_hint.setObjectName("hint")
        self.personalidade_hint.setWordWrap(True)
        self.personalidade_hint.setContentsMargins(0, 0, 0, 10)
        layout.addWidget(self.personalidade_hint)
        for chave, nome, texto, _alvo, _sentido in config.TRACOS:
            linha = QHBoxLayout()
            linha.addWidget(QLabel(nome))
            valor = QLabel()
            valor.setObjectName("hint")
            valor.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            linha.addWidget(valor, 1)
            layout.addLayout(linha)
            controle = Deslizante(config.NIVEL_MAXIMO)
            controle.setAccessibleName(nome)
            controle.valueChanged.connect(self._mudar_personalidade)
            layout.addWidget(controle)
            descricao = QLabel(texto)
            descricao.setObjectName("hint")
            descricao.setWordWrap(True)
            descricao.setContentsMargins(0, 0, 0, 12)
            layout.addWidget(descricao)
            self.tracos[chave] = (controle, valor)
        self.personalidade_zerar = QPushButton("Voltar ao jeito dele")
        self.personalidade_zerar.clicked.connect(self._zerar_personalidade)
        layout.addWidget(self.personalidade_zerar)
        self._mostrar_personalidade()
        return grupo

    def _mostrar_personalidade(self):
        """Põe os controles nos níveis do personagem escolhido, sem gravar nada."""
        if not self.tracos:
            return
        pet = config.escolher_pet(self.paths, self.perms["pet"])
        niveis = config.personalidade(self.perms, pet)
        for chave, (controle, valor) in self.tracos.items():
            controle.blockSignals(True)
            controle.setValue(niveis[chave])
            controle.blockSignals(False)
            valor.setText(NIVEIS[niveis[chave]])
        nome = config.load_pet(self.paths, pet)["nome"]
        self.personalidade_hint.setText(f"Ajusta só {nome}, a partir do jeito natural dele. Vale na hora, e o que ele "
                                        "aprendeu com você continua.")
        self.personalidade_zerar.setEnabled(any(niveis.values()))

    def _mudar_personalidade(self, _valor):
        """Grava os níveis deste personagem; os dos outros ficam como estão."""
        self._gravar_personalidade({chave: controle.value() for chave, (controle, _v) in self.tracos.items()})

    def _zerar_personalidade(self):
        """Tudo volta ao temperamento original do personagem."""
        self._gravar_personalidade({})

    def _gravar_personalidade(self, niveis):
        pet = config.escolher_pet(self.paths, self.perms["pet"])
        self._set("personalidade", {**self.perms["personalidade"], pet: niveis})
        self._mostrar_personalidade()

    def _grupo_programas(self):
        """Os programas que aparecem no menu do pet: escolher e tirar."""
        grupo = QGroupBox("Programas no menu")
        layout = QVBoxLayout(grupo)
        texto = QLabel("Aparecem em \"Abrir programa\", no menu do botão direito. O pet nunca abre nada sozinho.")
        texto.setObjectName("hint")
        texto.setWordWrap(True)
        layout.addWidget(texto)
        self.atalhos = Atalhos(self.paths.atalhos)
        self.programas = QVBoxLayout()
        layout.addLayout(self.programas)
        self.programa_novo = QPushButton("Escolher programa...")
        self.programa_novo.clicked.connect(self._escolher_programa)
        layout.addWidget(self.programa_novo)
        self._mostrar_programas()
        return grupo

    def _mostrar_programas(self):
        """Refaz a lista de programas."""
        while self.programas.count():
            linha = self.programas.takeAt(0).widget()
            linha.hide()
            linha.deleteLater()
        for nome, caminho in self.atalhos.itens:
            linha = QWidget()
            caixa = QHBoxLayout(linha)
            caixa.setContentsMargins(0, 2, 0, 2)
            rotulo = QLabel(nome)
            rotulo.setTextFormat(Qt.PlainText)
            rotulo.setToolTip(caminho)
            caixa.addWidget(rotulo, 1)
            tirar = QPushButton("Tirar")
            tirar.setAccessibleName(f"Tirar {nome} do menu")
            tirar.clicked.connect(lambda _=False, c=caminho: self._tirar_programa(c))
            caixa.addWidget(tirar)
            self.programas.addWidget(linha)
        self.programa_novo.setEnabled(len(self.atalhos.itens) < ATALHOS_MAXIMO)

    def _tirar_programa(self, caminho):
        """Tira do menu; o programa continua instalado."""
        self.atalhos.remover(caminho)
        self._mostrar_programas()

    def _escolher_programa(self):
        """Abre a escolha de arquivo, já no menu Iniciar quando ele existe."""
        filtro = f"Programas ({' '.join('*' + e for e in plataforma.EXTENSOES)})" if plataforma.EXTENSOES else ""
        inicio = os.path.join(os.environ.get("ProgramData", ""), "Microsoft", "Windows", "Start Menu", "Programs")
        caminho, _filtro = QFileDialog.getOpenFileName(
            self, "Escolher programa", inicio if os.path.isdir(inicio) else "", filtro,
            options=QFileDialog.DontResolveSymlinks)        # guarda o atalho, com os parâmetros dele
        if caminho and (not plataforma.EXTENSOES or caminho.lower().endswith(plataforma.EXTENSOES)):
            self.atalhos.adicionar(caminho)
            self._mostrar_programas()

    def _asset_summary(self):
        """Linha de resumo do conteúdo do pet escolhido (memes, fotos, recadinhos)."""
        label = QLabel()
        label.setWordWrap(True)
        label.setObjectName("hint")
        self.resumo = label
        self._atualizar_resumo()
        return label

    def _atualizar_resumo(self):
        """Recalcula o resumo do conteúdo quando o personagem muda."""
        if not hasattr(self, "resumo"):
            return
        pet = config.escolher_pet(self.paths, self.perms["pet"])
        conteudo = self.paths.conteudo(pet)
        memes = sum(len(config.list_memes(conteudo, e)) for e in config.EMOTIONS)
        trabalho = len(config.list_memes(conteudo, "trabalhando"))
        photos = len(config.list_images(conteudo.fotos))
        notes = config.Notes(conteudo.notes)
        notes._reload()
        tristes = config.Notes(conteudo.notes_sad)
        tristes._reload()
        nome = config.load_pet(self.paths, pet)["nome"]
        self.resumo.setText(f"Conteúdo de {nome}: {memes} memes de emoção, {trabalho} de trabalho, {photos} fotos, "
                            f"{len(notes.lines)} recadinhos e {len(tristes.lines)} bilhetes tristes.")

    def _buscar_memes(self):
        """Abre a janela de busca para o personagem escolhido; ao fechar, refaz a conta do conteúdo."""
        pet = config.escolher_pet(self.paths, self.perms["pet"])
        self.busca_memes = BuscaDeMemes(self.paths, pet, self)
        self.busca_memes.finished.connect(lambda _r: self._atualizar_resumo())
        self.busca_memes.open()

    def _mostrar_horarios(self):
        """Mostra o que ele sabe dos seus horários, para você conferir. Desligado, a linha some."""
        ligado = self.perms["horarios"]
        self.horarios_resumo.setVisible(ligado)
        if ligado:
            self.horarios_resumo.setText(Rotina(self.paths.rotina, True).resumo())

    def _mostrar_musica(self):
        """Mostra o que ele sabe do seu gosto musical, e do que o personagem escolhido está gostando."""
        ligado = self.perms["gosto_musical"]
        self.musica_resumo.setVisible(ligado)
        if ligado:
            pet = config.load_pet(self.paths, self.perms["pet"])
            self.musica_resumo.setText(resumo_musical(
                GostoDaPessoa(self.paths.musica, True), GostoDoPet(self.paths.pet(pet["id"]).musica, pet["musica"], True),
                pet["nome"]))

    def _update_history_label(self):
        """Mostra quantos minutos de rotina estão gravados."""
        minutes = timeline.count_rows(self.paths.timeline)
        self.history_label.setText(f"Histórico: {minutes} minutos ({minutes / 60:.1f} h) gravados.")

    def _wipe_history(self):
        """Apaga a rotina (timeline.csv e os horários aprendidos) depois de pedir confirmação."""
        answer = QMessageBox.question(
            self, "Apagar histórico",
            f"Apagar todo o histórico da sua rotina ({self.paths.timeline}) e os horários que ele aprendeu? "
            "Não dá para desfazer.",
        )
        if answer == QMessageBox.Yes:
            try:
                self.paths.timeline.unlink(missing_ok=True)
            except OSError as error:
                QMessageBox.warning(self, "Apagar histórico", f"Não deu para apagar: {error}")
            self.history_wiped.emit()             # o app descarta também o minuto que ainda está em RAM
            apagar_arquivo(self.paths.rotina)
            self._update_history_label()
            self._mostrar_horarios()

    def _wipe_everything(self):
        """Apaga todos os dados do app depois de pedir confirmação; o app fecha em seguida."""
        answer = QMessageBox.question(
            self, "Apagar todos os dados",
            f"Apagar tudo que o {config.APP_NOME} guardou ({self.paths.memory}: a memória de todos os "
            f"personagens, histórico, painéis, permissões)? O {config.APP_NOME} vai fechar e deixa de abrir "
            "sozinho com o sistema. Não dá para desfazer.",
        )
        if answer == QMessageBox.Yes:
            plataforma.definir_inicio_com_sistema(False)
            self.wipe_all.emit()

    def _definir_inicio(self, ligado):
        """Liga ou desliga o início com o sistema; se o sistema recusar, avisa e desfaz a marcação."""
        if plataforma.definir_inicio_com_sistema(ligado):
            return
        self.inicio_box.blockSignals(True)
        self.inicio_box.setChecked(not ligado)
        self.inicio_box.blockSignals(False)
        QMessageBox.warning(self, config.APP_NOME, "O sistema não permitiu mudar essa opção.")

    def _trocar_pet(self, _indice):
        """Só grava a escolha: o pet que está na tela continua até reabrir (a memória dele é outra)."""
        self._set("pet", self.pet_combo.currentData())
        self._mostrar_personalidade()
        self._atualizar_resumo()

    def _set(self, key, value):
        """Grava uma permissão e avisa o app só dessa mudança."""
        self.perms[key] = value
        self._sync_enabled()
        self.changed.emit({key: value})          # só o campo mudado: o resto é do app
        if key == "horarios":
            self._mostrar_horarios()
        if key == "gosto_musical":
            self._mostrar_musica()

    def _sync_enabled(self):
        """Liga ou desliga os itens que dependem de 'Travessuras' (memes, fotos, bilhetes)."""
        master = self.perms["travessuras"]
        for key in ("memes", "fotos", "bilhetes"):
            self.boxes[key].setEnabled(master)
        self.boxes["falas_ia"].setEnabled(master and self.perms["bilhetes"])
        self.boxes["mostrar_emocao"].setEnabled(self.perms["modo_teste"])
        self.boxes["segurar_cursor"].setEnabled(self.perms["brincadeiras"] and plataforma.TEM_SEGURAR_CURSOR)
        self.boxes["fone"].setEnabled(plataforma.TEM_SOM)
        self.boxes["fone_navegador"].setEnabled(plataforma.TEM_SOM and self.perms["fone"])
        self.boxes["gosto_musical"].setEnabled(plataforma.TEM_SOM and self.perms["fone"])
        for key, desc in self.descricoes.items():
            desc.setEnabled(self.boxes[key].isEnabled())        # a explicação apaga junto com a opção

    def set_active(self, on):
        """Atualiza a caixa 'ligado' sem disparar a gravação (usado pelo pânico)."""
        self.active_box.blockSignals(True)
        self.active_box.setChecked(on)
        self.active_box.blockSignals(False)


class Tray(QObject):
    """Ícone da bandeja do sistema, com o menu de controle do pet."""
    open_settings = Signal()
    open_lembretes = Signal()
    open_anotacoes = Signal()
    open_conversa = Signal()
    open_monitor = Signal()
    open_panel = Signal()
    toggle_floating = Signal()
    toggle_pause = Signal()
    toggle_hidden = Signal()
    clear_things = Signal()
    panic = Signal()
    quit = Signal()

    def __init__(self, nome, aparencia=PADRAO):
        """Cria o ícone, com a cara do pet, e o menu; cada item emite um sinal que o app ouve."""
        super().__init__()
        self.titulo = f"{config.APP_NOME} · {nome}"
        self.icon = QSystemTrayIcon(face_icon(aparencia=aparencia))
        self.icon.setToolTip(self.titulo)
        menu = QMenu()
        self.actions = {}
        for key, text, signal in [
            ("settings", "Configurações...", self.open_settings),
            ("lembretes", "Lembretes e foco...", self.open_lembretes),
            ("anotacoes", "Anotações...", self.open_anotacoes),
            ("conversa", "Falar com ele...", self.open_conversa),
            ("monitor", "Monitor neural", self.open_monitor),
            ("panel", "Painel de sentimentos", self.open_panel),
            ("floating", "Esconder painéis de teste", self.toggle_floating),
            ("pause", "Pausar", self.toggle_pause),
            ("hide", "Esconder", self.toggle_hidden),
            ("clear", "Limpar travessuras", self.clear_things),
            ("panic", f"Pânico ({config.PANIC_HOTKEY_TEXT})", self.panic),
            ("quit", "Sair", self.quit),
        ]:
            action = QAction(text, menu)
            action.triggered.connect(signal.emit)
            menu.addAction(action)
            self.actions[key] = action
            if key in ("hide", "panic"):
                menu.addSeparator()
        self.menu = menu
        self.icon.setContextMenu(menu)
        self.icon.activated.connect(
            lambda reason: self.open_settings.emit() if reason == QSystemTrayIcon.DoubleClick else None
        )
        self.icon.show()

    def set_state(self, paused, hidden, test_mode):
        """Atualiza os textos do menu e a dica do ícone conforme o estado (pausado, escondido, modo de teste)."""
        self.actions["pause"].setText("Continuar" if paused else "Pausar")
        self.actions["hide"].setText("Mostrar" if hidden else "Esconder")
        self.icon.setToolTip(self.titulo + ("  [MODO TESTE]" if test_mode else ""))


# ============================================================
# ATALHO GLOBAL DE PÂNICO (Ctrl + Alt + Shift + B)
# ============================================================


class PanicHotkey(QObject):
    """Registra o atalho pela plataforma (Windows, macOS ou Linux); avisa o Qt por sinal."""

    pressed = Signal()

    def __init__(self):
        """Registra o atalho de pânico pela plataforma; `ok` diz se o sistema aceitou o atalho."""
        super().__init__()
        self.ok = plataforma.iniciar_atalho(self.pressed.emit)
