"""
APP - a composição: liga os sentidos, o cérebro, o corpo e os controladores.

Relógios (todos na thread do Qt):
    16 ms   física, comportamento, travessuras e desenho
    100 ms  homeostase, cérebro, emoção, protesto, sono e aprendizado
    250 ms  janelas onde ele pode pousar
    500 ms  sensores do sistema (janela ativa, ocioso, tela cheia)
    1 s     lembretes, foco e pausas
    30 s    salva cérebro, homeostase, memória e protesto

Este arquivo cria tudo e roda os três ciclos. O resto mora em mixins:
    controle/sessao.py      permissões, visibilidade, pausa, pânico, salvar, sair, apagar dados
    controle/interacao.py   cutucar, arrastar, arremessar, menus e notebook

Quem faz o quê:
    sense / think / frame   leitura, decisão e desenho, nessa ordem
    SleepController         dormir e acordar
    ProtestController       estágios e cartazes
    MischiefController      quando e como apronta; o que a dispensa causa
    FloatManager            painéis de teste
    SettingsStore           permissões e pânico
    PetState                o que ele sente e mostra (lido pela janela e pelo comportamento)
"""

import math
import time
from datetime import datetime

from PySide6.QtCore import QObject, QTimer
from PySide6.QtGui import QCursor, QGuiApplication
from PySide6.QtWidgets import QApplication, QSystemTrayIcon

from . import config
from . import log as log_module
from . import migracao
from . import plataforma
from .store import apagar_arquivo, pasta_gravavel
from .ajustes import (
    AUSENCIA_CHEGADA_S,
    ATIVIDADE_MINIMA_VOO as REFLEX_MIN_HZ,
    BATIDA_FORTE as HARD_IMPACT,
    BATIDA_TONTA as DIZZY_IMPACT,
    DURACAO_TONTURA as DIZZY_SECONDS,
    INTERVALO_BATERIA_S,
    INTERVALO_FESTA_MUSICA_S,
    INTERVALO_HUMOR_MUSICA_S,
    INTERVALO_BATIDA as IMPACT_COOLDOWN,
    LIMIAR_CANTO_HZ,
    PEDIDO_NO_FOCO,
    PERTO_ATE_S,
    ROSTO_HUMOR,
    SENTADO_EM_PAZ_S,
    PUNICAO_DISPENSA as DISMISS_PENALTY,
    RECOMPENSA_CARINHO as CARESS_REWARD,
    SILENCIO_MOUSE as MOUSE_QUIET,
)
from .ajustes import ALCANCE_NOTEBOOK, EXCLAMACAO_SEGUNDOS, LIMIAR_SENTAR_HZ
from .ajustes import DESCANSO_POLTRONA_S, DESEJO_MOSTRA_S, ENERGIA_CAFE, PENSAMENTO_DESEJO_S
from .body.behavior import Behavior
from .body.bolinha import Ball, load_sprite
from .body.brincadeira import Play
from .body.desenho_rosto import aparencia_de
from .body.pet import PetWindow, cursor_pos
from .body.pet_state import PetState
from .body.toy import ToyTracker, bounce_off, push_from_cursor
from .controle.interacao import InteracaoMixin
from .controle.sessao import SessaoMixin
from .core.conditioning import Conditioning
from .core.anotacoes import Anotacoes
from .core.brincadeiras import PEDIU, RECUSOU, SOZINHO, TOPOU, Preferencias, combina, sono
from .core.costumes import Costumes
from .core.desejos import NOMES as NOMES_DESEJOS, SOSSEGO as TIPOS_SOSSEGO, Desejos, necessidades
from .core.humor import NOMES as NOMES_HUMOR, Humor
from .core.musica import (CANSADO, CLARAMENTE as GOSTA_DA_MUSICA, ESTILOS, GostoDaPessoa, GostoDoPet,
                          carregar_conhecidos, jeito_de_ouvir)
from .core.palavras import Palavras
from .core.rotina import Rotina
from .core.sonhos import Sonhos
from .core.emotion import PRIORITY, EmotionState
from .core.episodic import EpisodicMemory
from .core.homeostasis import Drives
from .core.lembretes import Agenda
from .core.nervous_system import LIFBrain
from .core.protesto import Protesto
from .core.sentimentos import UltimaHora
from .log import log
from .mind.brincadeiras_ctl import BrincadeirasController, Cena
from .mind.castigo_ctl import LIMIAR_PERDAO_HZ, CastigoController
from .mind.convite import ConviteController
from .mind.falas_ctl import FalasController
from .mind.habilidades_ctl import HabilidadesController
from .mind.notas_ctl import PREFIXO, NotasController
from .mind.ouvido import Ouvido
from .mind.musica_ctl import MusicaController
from .mind.festa import FestaController
from .mind.lembretes_ctl import LembretesController
from .mind.mesa import MesaController, pull
from .mind.mischief_ctl import MischiefController
from .mind.motivos import BRINCADEIRAS, ESTAGIOS, HABILIDADES, OUVINDO, SOSSEGO, TRAVESSURAS, Motivos, sonhou
from .mind.protest_ctl import ProtestController
from .mind.revolucao import RevolucaoController
from .mind.sleep import SleepController
from .mind.sossego import SossegoController
from .paths import Paths
from .sense import senses, som
from .sense.timeline import TimelineRecorder
from .ui.float_manager import FloatManager
from .ui.ui import PanicHotkey, Tray
from .world.mischief import MischiefEngine

SEM_CONVITE = ("bravo", "triste", "assustado", "dramatico", "dormindo")     # assim ele não chama para brincar

MAX_DT = 2.0          # s: um atraso maior que isso (suspensão) não vira tempo de rede

SAVE_EVERY_MS = 30_000


class PestinhaApp(SessaoMixin, InteracaoMixin, QObject):
    """Aplicativo do pet: junta a rede neural, os sentidos, o corpo, as travessuras e a interface. Um único objeto, criado em main.py."""
    def __init__(self, store, paths=None):
        """Monta tudo na ordem certa: primeiro a memória e o conteúdo do pet, depois a rede, os sentidos, o corpo, a bandeja e os relógios."""
        super().__init__()
        self.store = store
        self.perms = store.perms
        self.paths = paths or Paths()
        log_module.setup(self.paths.log)
        self.prof = config.profile(self.perms)
        self.debugging = lambda: self.perms["modo_teste"]

        # ----- qual pet, e onde fica a memória dele -----
        pet_id = config.escolher_pet(self.paths, self.perms["pet"])     # só um pets/<id>.json vira personagem
        migracao_feita = migracao.migrar(self.paths, pet_id)
        if migracao_feita.pet_ok(pet_id):
            self.pet_paths = self.paths.pet(pet_id)
            self.aviso_migracao = None
        else:
            # pendência na migração: usa os arquivos antigos, como antes, e avisa (nada é perdido)
            self.pet_paths = self.paths.pet_legado(pet_id)
            self.aviso_migracao = ("A memória ainda está no formato antigo (migração pendente: "
                                   f"{migracao_feita.resumo()}). Nada foi apagado; veja memory/logs.")
            log(f"[migração] {pet_id} em modo compatível: {migracao_feita.resumo()}")

        # ----- cérebro e estado interno -----
        pet_def = config.load_pet(self.paths, pet_id)
        self.conteudo = self.paths.conteudo(pet_id)   # frases, cartazes e imagens deste pet
        self.nome = pet_def["nome"]                   # quem fala nos textos; o programa é config.APP_NOME
        self.reacao_notebook = pet_def["reacao_notebook"]     # "bravo" ou "triste": depende do pet
        self.brain = LIFBrain(seed=pet_def["seed"], temperament=pet_def.get("temperamento"))
        self.state_file = self.pet_paths.nervous
        restaurada = self.brain.load(str(self.state_file))
        self.sonhos = Sonhos(self.brain, self.pet_paths.sonhos, restaurada)
        self.palavras = Palavras(self.brain, self.pet_paths.palavras)
        self.ouvido = Ouvido()
        self.frase_ouvida = []                        # as palavras da frase que está com a IA
        self.brincar_ate = -1e9                       # até quando vale o seu pedido para brincar
        self.pet_id = pet_id
        self.humor = Humor(self.pet_paths.humor, self.prof["humor_dura"])
        self.niveis = None                            # personalidade que a rede está usando
        self._aplicar_personalidade()
        self.intensities = {}       # última entrada da rede (para o monitor)
        self.pulso_recusa = 0.0     # 1 quando ele recusou um pedido (vira RECUSA na rede)
        self.drives = Drives()
        self.drives.load(self.pet_paths.drives, self.prof)
        self.memory = EpisodicMemory(self.pet_paths.episodes, self.pet_paths.preferences)
        self.memory.load()
        self.costumes = Costumes(self.pet_paths.costumes)
        self.preferencias = Preferencias(self.pet_paths.brincadeiras)
        self.memory.ao_resolver = self._aprender_travessura
        self.emotion = EmotionState()
        self.pet_state = PetState()
        self.conditioning = Conditioning(self.pet_paths.conditioning, self.prof["cond_rate"])
        self.conditioning.load()
        self.prev_pet_dist = None
        self.protest = Protesto(self.conteudo.signs, self.pet_paths.protest)
        self.protest.load(self.prof)

        # ----- sentidos -----
        senses.definir_programas(config.load_programas(self.paths))
        self.senses = senses.ComputerSenses()
        self.tracker = senses.ActivityTracker()
        self.activity = "IDLE"
        self.idle_seconds = 0.0
        self.fullscreen = False
        self.platforms = []
        self.keyboard_active = False
        self.last_cursor = (0, 0)
        self.mouse_moved_at = 0.0
        self.rotina = Rotina(self.paths.rotina, self.perms["horarios"])
        if not self.perms["horarios"]:
            self.rotina.esquecer()       # desligou com o programa fechado: também apaga
        self.longe_de_costume = False    # você está longe, como costuma estar nesta hora
        self._saiu_em = None             # quando você saiu do computador (relógio de parede), ou None
        self._ultimo_sense = None        # última leitura (relógio de parede)
        self.timeline = TimelineRecorder(self.paths.timeline, lambda: self.perms["rotina"])

        # ----- corpo e travessuras -----
        left, top, right, _bottom = self.bounds()
        self.pet = PetWindow(right - 220, top + 120, self.pet_state)
        self.pet.aparencia = aparencia_de(pet_def.get("aparencia"))
        self.pet.poked.connect(self.on_poke)
        self.pet.drag_started.connect(self.on_drag_started)
        self.pet.drag_ended.connect(lambda: self.senses.set_dragging(False))
        self.pet.thrown.connect(self.on_thrown)
        self.pet.menu_requested.connect(self.show_pet_menu)
        self.ball_stored = False    # você guardou a bolinha pelo menu
        self.mischief = MischiefEngine(self.conteudo)
        self.mischief.dismissed.connect(self.on_dismissed)
        self.falas = FalasController(self.nome, pet_def["fala"], self.conteudo, self.pet_paths.falas_ia)
        self.mischief.fala_da_ia = lambda tipo, emocao: (
            (self.notas.falar(emocao) or self.falas.falar(tipo, self.activity, emocao, self.falas.hora()))
            if self.perms["falas_ia"] else None)
        self.mischief.tem_fala_de_trabalho = lambda: (
            self.perms["falas_ia"] and self.activity == "PROGRAMMING" and self.falas.tem_de_trabalho())
        self.behavior = Behavior(self.pet.body, self.pet_state, self.mischief)

        self.motivos = Motivos(self.brain)          # a última ação e o porquê, para o monitor
        self.behavior.ao_agir = self.agiu

        # ----- controladores -----
        self.sleep = SleepController(self.emotion, self.drives, self.memory, self.debugging)
        self.protest_ctl = ProtestController(self.protest, self.pet.body, self.behavior,
                                             self.senses, self.drives, self.pet_state, self.debugging)
        self.sad = Protesto(self.conteudo.signs, self.pet_paths.sad_protest, kind="tristeza")
        self.sad.load(self.prof)
        self.ultima_hora = UltimaHora()
        self.sad_ctl = ProtestController(self.sad, self.pet.body, self.behavior,
                                         self.senses, self.drives, self.pet_state, self.debugging)
        self.ball = Ball(left + 400, self.bounds()[3] - 40, sprite=load_sprite(self.conteudo.bolinha_tenis))
        self.play_weights = pet_def.get("brincadeira", None)
        self.behavior.ball = self.ball
        self.behavior.play = Play(self.play_weights)
        self.convite = ConviteController(self.behavior, self.ball, self.debugging)
        self.musica = som.Musica()
        ligado = self.perms["gosto_musical"]
        self.gosto_musical = MusicaController(
            GostoDaPessoa(self.paths.musica, ligado), GostoDoPet(self.pet_paths.musica, pet_def["musica"], ligado),
            carregar_conhecidos(self.paths.estilos))
        if not ligado:
            self.esquecer_gosto_musical()       # desligou com o programa fechado: também apaga
        self._jeito_contado = None              # o último que virou notícia no monitor
        self._festa_musica = self._humor_musica = float("-inf")
        self.brincadeiras = BrincadeirasController(self.pet.body, self.behavior, self.pet_state, self.debugging)
        self.habilidades = HabilidadesController(self.pet.body, self.behavior, self.pet_state,
                                                 pet_def["habilidades"], self.debugging)
        self.brincadeiras.camufla = "camuflar" in self.habilidades.tem
        self.desejos = Desejos(self.pet_paths.desejos, pet_def["desejos"])
        self.sossego = SossegoController(self.pet.body, self.behavior, self.pet_state, self.debugging)
        self.sossego_pedido = None      # igual às de baixo
        self._mostrar_desejo = 0.0      # quando ele pensa de novo no que quer
        self.habilidade_pedida = None   # igual à de baixo
        self.brincadeira_pedida = None  # (qual, até quando): espera ele pousar ou se endireitar
        self.toy_tracker = ToyTracker()
        self.cursor_vel = (0.0, 0.0)
        self._prev_cursor = None
        self._prev_cursor_t = 0.0
        self.last_cursor_push = -1e9
        self.mischief_ctl = MischiefController(self.mischief, self.memory, self.drives, self.senses,
                                               self.behavior, self.emotion, self.debugging)
        self.lembretes = LembretesController(
            Agenda(self.paths.lembretes), self.mischief, self.behavior,
            lambda titulo, texto: self.tray.icon.showMessage(titulo, texto, QSystemTrayIcon.Information, 10_000))
        self.proxima_bateria = 0.0
        self.sentou_em = None           # quando sentou, até contar como tempo em paz
        self.anotacoes = Anotacoes(self.paths.anotacoes)
        self.notas = self.falas.notas = NotasController(self.anotacoes, self.lembretes, self.mischief)
        self.notas.ao_terminar = self._aliviar
        self.floats = FloatManager(self)
        self.mischief_ctl.postit_weight = Play(self.play_weights).weight("postit")
        self.festa = FestaController(self.debugging)
        self.mesa = MesaController(self.debugging, self)
        self.castigo = CastigoController(self, self.debugging)
        paper = load_sprite(self.conteudo.bolinha_papel)
        self.revolucao = RevolucaoController(self.behavior.play, self.debugging, sprite=paper)

        # ----- reflexos e medições -----
        self.in_flight = False      # voando depois de um arremesso
        self.last_impact = 0.0
        self.last_poke = 0.0
        self.poke_probe = None      # (quando medir, CHEER antes da cutucada)
        self.last_poke_response = None

        # ----- interface -----
        self.settings = None
        self.janela_lembretes = None
        self.janela_anotacoes = None
        self.janela_conversa = None
        self.janela_gosto = None
        self.tray = Tray(self.nome, self.pet.aparencia)
        QApplication.setWindowIcon(self.tray.icon.icon())      # as janelas dele também
        self.tray.open_settings.connect(self.open_settings)
        self.tray.open_lembretes.connect(self.open_lembretes)
        self.tray.open_anotacoes.connect(self.open_anotacoes)
        self.tray.open_conversa.connect(self.open_conversa)
        self.tray.open_monitor.connect(lambda: self.floats.open("neural"))
        self.tray.open_panel.connect(lambda: self.floats.open("greve"))
        self.tray.toggle_floating.connect(self.toggle_floating)
        self.tray.toggle_pause.connect(self.toggle_pause)
        self.tray.toggle_hidden.connect(self.toggle_hidden)
        self.tray.clear_things.connect(self.clear_things)
        self.tray.panic.connect(self.panic)
        self.tray.quit.connect(self.quit)
        self.hotkey = PanicHotkey()
        self.hotkey.pressed.connect(self.panic)
        self.wiping = False         # True depois de "apagar tudo": não grava mais nada ao sair
        self.paused = False
        self._pausado_em = None         # quando a pausa começou (para descontar do tempo dos episódios)
        self._ultimo_think = None       # quando a rede foi integrada pela última vez
        self.hidden = False

        # ----- relógios -----
        self.last_frame = time.monotonic()
        self._timer(16, self.frame)
        self._timer(100, self.think)
        self._timer(250, self.scan_windows)
        self._timer(500, self.sense)
        self._timer(1000, self.ver_lembretes)
        self._timer(SAVE_EVERY_MS, self.save)

        self._apply_settings()
        self.sense()
        self.scan_windows()
        problems = config.check_assets(self.conteudo)
        for text in problems:
            log(f"[assets] {text}")
        if self.aviso_migracao:
            problems.append(self.aviso_migracao)
        if not pasta_gravavel(self.paths.memory):
            problems.append(f"sem permissão para gravar em {self.paths.memory}: o que ele aprender será perdido ao fechar")
        if not self.hotkey.ok:
            problems.append(f"atalho de pânico {config.PANIC_HOTKEY_TEXT} já está em uso por outro programa")
        if problems:
            self.tray.icon.showMessage(config.APP_NOME,"\n".join(problems), QSystemTrayIcon.Warning, 6000)
        if self.perms["ativo"]:
            self.tray.icon.showMessage(
                self.nome, f"Estou aqui. Pânico: {config.PANIC_HOTKEY_TEXT}",
                QSystemTrayIcon.Information, 3000,
            )

    def agiu(self, acao, alvo=None, causa=None, contra=False):
        """Conta ao monitor o que ele acabou de fazer (ver mind/motivos.py)."""
        self.motivos.agiu(time.monotonic(), acao, alvo, causa, contra)

    def _timer(self, ms, slot):
        """Cria um relógio que chama `slot` a cada `ms` milissegundos."""
        timer = QTimer(self)
        timer.timeout.connect(slot)
        timer.start(ms)
        return timer

    @property
    def asleep(self):
        """Diz se o pet está dormindo."""
        return self.sleep.asleep

    # ---------------- geometria ----------------

    def screen_bounds(self):
        """Áreas úteis de todos os monitores, em coordenadas lógicas globais do Qt."""
        return [(g.x(), g.y(), g.x() + g.width(), g.y() + g.height())
                for g in (screen.availableGeometry() for screen in QGuiApplication.screens())]

    def screen_geometries(self):
        """Geometria física das telas, na mesma ordem de screen_bounds()."""
        return [(g.x(), g.y(), g.x() + g.width(), g.y() + g.height())
                for g in (screen.geometry() for screen in QGuiApplication.screens())]

    def _bounds_at(self, areas, x, y):
        """Área útil do monitor que contém o ponto, inclusive sobre barras reservadas pelo sistema."""
        if x is not None:
            encontrada = next((a for a in areas if a[0] <= x < a[2] and a[1] <= y < a[3]), None)
            if encontrada is not None:
                return encontrada
            for area, geometria in zip(areas, self.screen_geometries()):
                if geometria[0] <= x < geometria[2] and geometria[1] <= y < geometria[3]:
                    return area
        g = QGuiApplication.primaryScreen().availableGeometry()
        return g.x(), g.y(), g.x() + g.width(), g.y() + g.height()

    def bounds(self):
        """Área útil do monitor onde está o pet; usa a tela principal antes de ele ser criado."""
        if hasattr(self, "pet"):
            return self._bounds_at(self.screen_bounds(), self.pet.body.x, self.pet.body.y)
        g = QGuiApplication.primaryScreen().availableGeometry()
        return g.x(), g.y(), g.x() + g.width(), g.y() + g.height()

    def _telas(self):
        """Telas para converter pixels físicos: [(x, y, largura, altura, dpr)], a principal primeiro."""
        principal = QGuiApplication.primaryScreen()
        # só o Windows entrega pixels físicos e conserva o canto de cada tela no Qt (ver nativo_para_logico)
        outras = [s for s in QGuiApplication.screens() if s != principal] if plataforma.NOME_DO_SISTEMA == "Windows" else []
        return [(s.geometry().x(), s.geometry().y(), s.geometry().width(), s.geometry().height(), s.devicePixelRatio())
                for s in [principal, *outras]]

    def scan_windows(self):
        """Barras de título onde ele pode pousar, em todos os monitores, em coordenadas lógicas do Qt."""
        if not self.perms["pousar_janelas"] or not self.pet.isVisible():
            self.platforms = []
            return
        telas = self._telas()
        exclude = {int(self.pet.winId())} | {int(t.winId()) for t in self.mischief.things}
        exclude |= self.floats.visible_handles()
        exclude |= {int(w.winId()) for w in self.revolucao.janelas()}
        exclude |= {int(w.winId()) for w in self.protest_ctl.sign_windows()}
        exclude |= {int(w.winId()) for w in self.sad_ctl.sign_windows()}
        if self.ball.isVisible():
            exclude.add(int(self.ball.winId()))
        exclude |= {int(w.winId()) for w in self.brincadeiras.janelas() + self.habilidades.janelas()
                    + self.sossego.janelas()}
        above = []
        platforms = []
        for hwnd, (l, t, r, b), maximized in senses.list_windows(exclude, telas[0][4]):
            tela = senses.tela_nativa((l + r) / 2, (t + b) / 2, telas)
            if tela is None:
                continue
            l, t = senses.nativo_para_logico(l, t, tela)
            r, b = senses.nativo_para_logico(r, b, tela)
            mid = (l + r) / 2
            covered = any(al <= mid <= ar and at <= t + 2 <= ab for al, at, ar, ab in above)
            above.append((l, t, r, b))
            if maximized or covered:
                continue
            if not tela[1] + 40 <= t <= tela[1] + tela[3] - 101:
                continue
            platforms.append((hwnd, l + 10, r - 10, t))
        self.platforms = platforms

    # ---------------- relógios ----------------

    def sense(self):
        """Leitura de 500 em 500 ms: programa em primeiro plano, ocioso, janelas e tela cheia."""
        if self._congelado():
            return
        self.idle_seconds = senses.get_idle_seconds()
        app = senses.get_active_app()
        self.activity = senses.detect_activity(app, self.idle_seconds, self.prof["away_after"])
        events = self.tracker.observe(app, self.activity)
        self.senses.on_events(events)
        self._acompanhar_rotina()
        self._ouvir_musica()
        for event in events:
            if event == "APP_CHANGED":
                self.drives.stimulate("app")
            elif event in ("ACTIVITY_CHANGED", "USER_RETURNED"):
                self.drives.stimulate("novelty")
            if event == "USER_RETURNED":
                self.falas.voltou()
        if self.perms["rotina"]:
            self.timeline.observe(
                self.activity, self.idle_seconds, events, self.tracker.session_seconds, self.keyboard_active
            )
        if "APP_CHANGED" in events:
            telas = self._telas()
            rect = senses.foreground_rect(telas[0][4])
            if rect:
                x, y = (rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2
                tela = senses.tela_nativa(x, y, telas)
                if tela:
                    self.behavior.look_at(*senses.nativo_para_logico(x, y, tela), time.monotonic())
        fullscreen = senses.is_fullscreen()
        if fullscreen != self.fullscreen:
            self.fullscreen = fullscreen
            self.update_visibility()
        self.falas.tick(
            time.monotonic(), ocioso=self.idle_seconds,
            permitido=(self.perms["falas_ia"] and self.perms["travessuras"] and self.perms["bilhetes"]
                       and not fullscreen),                    # tela cheia: pode ser um filme
            espera=self.prof["falas_ocioso"], intervalo=self.prof["falas_intervalo"])

    def think(self):
        """Passo da rede (100 ms): recebe os sentidos, decide o motor vencedor e aplica no comportamento."""
        if self._congelado():
            return
        now = time.monotonic()
        dt = min(MAX_DT, max(0.0, now - self._ultimo_think)) if self._ultimo_think is not None else 0.1
        self._ultimo_think = now
        st = self.pet_state
        body = self.pet.body
        caressing = self.perms["carinho"] and self.pet.isVisible() and st.caressing(now)

        # teclado x mouse: o sistema só dá "último input"; separamos olhando se o cursor andou
        idle = senses.get_idle_seconds()
        cursor = cursor_pos()
        if abs(cursor[0] - self.last_cursor[0]) + abs(cursor[1] - self.last_cursor[1]) > 2:
            self.mouse_moved_at = now
        self.last_cursor = cursor
        mouse_moving = now - self.mouse_moved_at < MOUSE_QUIET
        self.keyboard_active = idle < 0.3 and not mouse_moving and not caressing

        moving = min(1.0, abs(body.vx) / 200.0 + (0.0 if body.grounded or body.flutua else 1.0))
        self.drives.update(dt, self.prof, self.asleep, moving, self.emotion.arousal,
                           self.activity == "AWAY", engaged=self.activity in ("PROGRAMMING", "DESIGNING"),
                           preso=self.castigo.dentro, visitado=self.castigo.visita > 0.5,
                           longe_de_costume=self.longe_de_costume)
        self.castigo.tick_lento(dt)
        if caressing:
            self.drives.stimulate("caress", dt)
            self.drives.touched("caress", dt)
            self.memory.on_interaction()

        intensities = self.senses.update(self.activity, idle, self.drives.channels(), caressing, mouse_moving,
                                         st.ouvindo)
        st.curtindo = self._pode_curtir()
        # condicionamento: o cursor vindo rápido para ele, ou o botão apertado em cima, antecipam
        dist = math.hypot(cursor[0] - body.x, cursor[1] - body.y)
        approaching = (self.prev_pet_dist is not None and dist < 220
                       and dt > 0 and (self.prev_pet_dist - dist) / dt > 500)
        self.prev_pet_dist = dist
        self.conditioning.set_cue("PRESS", st.pressing, now)
        self.conditioning.set_cue("APPROACH", approaching, now)
        self.conditioning.set_cue("PLACA", self.castigo.perto_da_placa(body), now)
        self.conditioning.tick(now)
        intensities["ANTICIPATE"] = self.conditioning.strength()                     # cutucada, arraste
        intensities["ANTECIPA_PLACA"] = self.conditioning.strength(cues=("PLACA",))  # ir para o canto
        # bolinha: perto dele brinca; se você levou para longe, ele sente
        ball_xy = (self.ball.body.x, self.ball.body.y)
        taken, near = self.toy_tracker.update(ball_xy, (body.x, body.y), self.ball.handled_by_user(now))
        if taken and self.perms["bolinha"] and not self.ball_stored and not self.convite.brincando(now):
            self.senses.kick("TOY_TAKEN", 0.9)
        intensities["TOY_NEAR"] = max(near if self.perms["bolinha"] and not self.ball_stored else 0.0,
                                      self.brincadeiras.brinquedo_perto())
        # sinais de estado: o pedido seu, o cantinho, a memória de fugas e a recusa
        intensities["PEDIDO"] = max(self.mesa.intensidade_pedido(now),
                                    PEDIDO_NO_FOCO if self.lembretes.focando(time.time()) else 0.0)
        intensities.update(self.castigo.sinais(body))  # preso, memória de fuga, placa, visita, receio, rancor
        intensities["PENDENCIA"] = 0.0 if self.asleep or self.castigo.dentro else self.notas.pendencia(time.time())
        intensities["RECUSA"] = self.pulso_recusa
        self.pulso_recusa = 0.0
        self.palavras.tick(dt)
        self._entender_frase()
        if caressing and not self.asleep:
            self.palavras.aconteceu("carinho")
            self.gosto_musical.carinho()
            self.notas.carinho(now)
        sonho = self.sonhos.tick(dt, self.asleep, self.prof["sonho_espera"], self.prof["sonho_cena"])
        if sonho:
            self.agiu("Sonhou", causa=sonhou(*sonho))
        if self.sonhos.cena is not None:             # no sonho, a rede sente a lembrança em vez do mundo
            intensities = {"FATIGUE": intensities["FATIGUE"], **self.sonhos.sentidos()}
        st.sonho = self.sonhos.cena["tipo"] if self.sonhos.cena is not None else None
        total_ms = max(1, round(dt * 1000))
        while total_ms > 0:
            chunk = min(100, total_ms)
            self.brain.stimulate(intensities)
            self.brain.step(chunk)
            total_ms -= chunk
        self.intensities = intensities
        motor = self._motores()
        st.tone.update(motor, dt)
        self.notas.sentir(motor["COBRAR"], dt)

        change = self.protest_ctl.tick(dt, st.tone, self.prof, caressing, now)
        if change:
            self.protest_ctl.on_stage(*change)
            if change[1] > change[0]:
                self.agiu(ESTAGIOS[change[1]], "ANGRY")
                self.humor.aconteceu("protesto")
            elif change[1] == 0:
                self.agiu("Encerrou o protesto", causa="a raiva passou")
        sad_change = self.sad_ctl.tick(dt, st.tone, self.prof, caressing, now,
                                       self.drives.channels()["LONELY"])
        if sad_change:
            self.sad_ctl.on_stage(*sad_change)
            if sad_change[1] > sad_change[0]:
                self.agiu("Ficou abatido", "SAD")
                self.humor.aconteceu("tristeza")
        if self.sonhos.cena is None:                 # num sonho, a rede sente a lembrança, não o agora
            self.ultima_hora.tick(now, self.protest.grievance, self.sad.grievance, self.brain)
        if self.asleep:
            st.protest_stage = 0
        elif self.protest.stage:
            st.protest_stage = self.protest.stage
        else:
            st.protest_stage = 3 if self.sad.stage >= 2 else 0     # abandonado: fica sentado, quieto
        if self.poke_probe and now >= self.poke_probe[0]:
            self.poke_reflex(motor["CHEER"] - self.poke_probe[1])

        reward = 0.0
        if self.perms["carinho"] and not self.protest.stage:     # em protesto, carinho acalma mas não ensina
            if caressing:
                reward += CARESS_REWARD
            if self.mischief_ctl.penalty_active(now):
                reward += DISMISS_PENALTY
        reward += self.castigo.punicao(now)          # ser preso é recompensa negativa: o castigo ensina
        if self.sonhos.cena is None:                 # sonhando, um carinho seu ensinaria a cena errada
            self.brain.learn(reward, dt, self.prof["learn_rate"])
        if reward and not self.asleep:
            self.sonhos.lembrar("carinho" if reward > 0 else "castigo" if self.castigo.dentro else "dispensa",
                                intensities, now)

        if self.in_flight:
            if body.grounded:
                self.in_flight = False
            else:
                # reflexo no ar: o que estiver mais ativo na rede agora decide a cara
                rates = self.brain.pool_rates()
                reflex, hz = max(
                    (("feliz", rates["PLAYFUL"]), ("assustado", rates["ALERT"]), ("bravo", rates["FRUSTRATION"])),
                    key=lambda item: item[1],
                )
                if hz < REFLEX_MIN_HZ:
                    reflex = "feliz"        # rede ainda quieta: voar é divertido
                self.emotion.force(reflex, 0.3, now, PRIORITY["voo"])
        if caressing:
            self.emotion.force("contente", 0.5, now, PRIORITY["carinho"])     # fecha os olhinhos na hora
            self.timeline.note_interaction(dt)

        dormia = self.asleep
        na_caixa = self._aconchegado                  # lá ele pode dormir, e cochila mais fácil
        self.sleep.tick(now, body, self.in_flight, self.protest.stage, None if na_caixa else self.behavior.mission,
                        sozinho=self.longe_de_costume or (na_caixa and not self.asleep))
        if dormia and not self.asleep:
            self.humor.aconteceu("sono")
        if self.asleep != dormia:
            self.agiu(*(("Acordou", None, "já descansou") if dormia else
                        ("Dormiu", None, "você costuma estar longe nesta hora" if self.longe_de_costume
                         else f"a energia caiu para {self.drives.energy:.0%}")))

        emotion = self.emotion.update(motor, dt, self.prof)
        if self.protest.stage >= 2 and not self.asleep:
            self.emotion.force("bravo", 0.3, now, PRIORITY["protesto"])     # cara de raiva na manifestação
            emotion = self.emotion.update(motor, 0.0, self.prof)
        elif self.sad.stage >= 2 and not self.asleep:
            self.emotion.force("triste", 0.3, now, PRIORITY["protesto"])    # abandonado: cara triste
            emotion = self.emotion.update(motor, 0.0, self.prof)
        self.timeline.note_emotion(emotion, dt)
        if self.festa.tick(now, motor, emotion, self.pet.body, self._pode_soltar_fogo(), dt):
            self.agiu("Soltou um fogo de artifício", "CHEER")
        self._atualizar_mesa(now)
        self.memory.tick(now, self.prof["episode_ok"], self.prof["episode_window"])
        st.emotion = emotion
        self._atualizar_humor(dt, caressing)
        self._desejar(now, dt, caressing)
        st.affect = (self.emotion.valence + ROSTO_HUMOR * self.humor.valor, self.emotion.arousal)
        st.forced = self.emotion.override is not None
        antes, no_chao = self.behavior.emotion, body.grounded and not body.held
        self.behavior.on_emotion(emotion, time.monotonic())
        if emotion == "assustado" != antes and no_chao:
            self._soltar_tinta(now)

    def _ouvir_musica(self):
        """Só com "Fone de ouvido com música": vê se toca música e põe ou tira o fone."""
        st = self.pet_state
        if self.perms["fone"] and plataforma.TEM_SOM:
            ouvindo = self.musica.ver(som.tocando(self.perms["fone_navegador"]), time.monotonic())
        else:
            self.musica.parar()
            ouvindo = False
        self._sentir_musica(ouvindo)
        if ouvindo != st.ouvindo:
            st.ouvindo = ouvindo
            self.agiu("Pôs o fone de ouvido" if ouvindo else "Tirou o fone de ouvido",
                      causa="está tocando música" if ouvindo else "a música parou" if self.perms["fone"] else "você desligou")

    def _sentir_musica(self, ouvindo):
        """Só com "Aprender meu gosto musical": aprende com o que toca e se anima com o que ele gosta."""
        now, gosto = time.monotonic(), self.gosto_musical
        querida = None
        if ouvindo and self.perms["gosto_musical"]:
            querida = gosto.tick(now, self.perms["fone_navegador"], pode_ia=(
                self.idle_seconds >= self.prof["falas_ocioso"] and not self.fullscreen and not self.falas.na_bateria()))
        else:
            gosto.parar()
        self.pet_state.animo_musica = gosto.animo
        self._escolher_jeito(now, gosto.estilo_agora)
        if gosto.animo >= GOSTA_DA_MUSICA and not self.asleep and now - self._humor_musica >= INTERVALO_HUMOR_MUSICA_S:
            self._humor_musica = now
            self.humor.aconteceu("musica")
        if querida is not None and self._pode_curtir() and now - self._festa_musica >= INTERVALO_FESTA_MUSICA_S:
            self._festa_musica = now
            self._festejar(now, "tocou uma música de que vocês gostam")

    def _escolher_jeito(self, now, estilo):
        """O estilo decide se ele dança, bate cabeça ou relaxa. Ocupado ou sentado, só balança."""
        st = self.pet_state
        st.jeito_pedido = ("curtir" if self.behavior.mission or st.at_desk
                           else jeito_de_ouvir(estilo, st.animo_musica, self.drives.energy, now))
        if not st.ouvindo:
            self._jeito_contado = None
        elif st.jeito_pedido in OUVINDO and st.jeito_pedido != self._jeito_contado and self._pode_curtir():
            self._jeito_contado = st.jeito_pedido
            self.agiu(OUVINDO[st.jeito_pedido], causa="está cansado" if self.drives.energy < CANSADO
                      else f"está tocando {ESTILOS[estilo]}")

    def esquecer_gosto_musical(self):
        """Apaga o seu gosto e o de todos os personagens."""
        self.gosto_musical.esquecer()
        for arquivo in self.paths.memoria_dos_pets.glob("*/musica.json"):
            apagar_arquivo(arquivo)

    def _pode_curtir(self):
        """Balançar e soltar notinhas distrai: só com você folgado e ele parado, acordado e de bem."""
        st, body = self.pet_state, self.pet.body
        return not (self.asleep or self.activity in ("PROGRAMMING", "DESIGNING") or self.senses.typing > 0.3
                    or self.lembretes.focando(time.time()) or st.protest_stage or self.castigo.dentro or body.held
                    or not body.grounded or st.emotion in ("bravo", "triste", "assustado"))

    def _acompanhar_rotina(self):
        """Só com "Conhecer meus horários": vê se há alguém, aprende a hora e festeja quem chegou."""
        agora = time.time()                          # relógio de parede: conta o tempo com o computador suspenso
        quando = datetime.fromtimestamp(agora)
        antes = self._ultimo_sense if self._ultimo_sense is not None else agora
        self._ultimo_sense = agora
        if not self.perms["horarios"]:
            self.longe_de_costume, self._saiu_em = False, None
            return
        perto = self.idle_seconds < PERTO_ATE_S or self.fullscreen        # num filme ninguém mexe no mouse
        self.rotina.observar(quando, agora - antes, perto)
        if agora - antes >= AUSENCIA_CHEGADA_S and self._saiu_em is None:
            self._saiu_em = antes                    # estava suspenso: você saiu quando ele parou de ver
        self.longe_de_costume = not perto and self.rotina.espera_longe(quando)
        if not perto:
            if self._saiu_em is None:
                self._saiu_em = agora - self.idle_seconds
        elif self._saiu_em is not None:
            longe, self._saiu_em = agora - self._saiu_em, None
            if longe >= AUSENCIA_CHEGADA_S and self.rotina.espera_perto(quando):
                self._festejar(time.monotonic(), "você chegou na hora de costume")

    def _aliviar(self):
        """Você marcou uma tarefa como feita: a rede sente o alívio, o humor melhora e ele comemora."""
        if self._congelado() or self.asleep:
            return
        self.senses.kick("ALIVIO", 1.0)
        self.humor.aconteceu("tarefa")
        self._festejar(time.monotonic(), "você terminou uma tarefa")

    def _festejar(self, now, causa):
        """Um pulinho e um olhar. Dormindo, sentado, bravo ou preso, deixa para lá."""
        body = self.pet.body
        if (self.asleep or not self.pet.isVisible() or not body.grounded or body.held or self.behavior.mission
                or self.mesa.sentado or self.castigo.dentro or self.pet_state.protest_stage):
            return
        body.jump(0.0, -380.0)
        self.emotion.force("feliz", 3.0, now, PRIORITY["brincadeira"])
        self.behavior.look_at(*cursor_pos(), now)
        self.agiu("Festejou", causa=causa)

    def _motores(self):
        """Hz de cada motor. Sonhando, tudo zero: a rede revive a cena, mas o corpo não anda, não protesta nem foge."""
        hz = self.brain.motor_activity()
        return dict.fromkeys(hz, 0.0) if self.sonhos.cena is not None else hz

    def _atualizar_humor(self, dt, caressing):
        """O que dura (carinho, ser muito mexido) empurra o humor aos poucos; a rede acompanha em passos."""
        if caressing:
            self.humor.aconteceu("carinho", dt)
        elif not self.asleep and self.intensities.get("INCOMODO", 0.0) > 0:
            self.humor.aconteceu("incomodo", dt * self.intensities["INCOMODO"])
        if self.humor.tick(dt, self.prof["humor_dura"]):
            self.agiu(f"Ficou de humor {NOMES_HUMOR[self.humor.faixa]}", causa=self.humor.causa)
        if self.humor.rede_atrasada():
            self._ajustar_rede()

    def ver_lembretes(self):
        """De 1 em 1 s: entrega o que venceu. Pausado, os post-its aparecem direto; no pânico, esperam ele voltar."""
        if not self.perms["ativo"] or self.wiping:
            return
        body = self.pet.body
        agora = time.monotonic()
        if agora >= self.proxima_bateria:
            self.proxima_bateria = agora + INTERVALO_BATERIA_S
            self.lembretes.ver_bateria(senses.bateria() if self.perms["aviso_bateria"] else None, time.time())
        fixo = (self.paused or self.asleep or self.mesa.sentado or self.castigo.dentro
                or self.castigo.fuga is not None or self.pet_state.protest_stage == 3)
        ocupado = not fixo and bool(body.held or not body.grounded or not body.upright()
                                       or (self.behavior.mission and not (self.convite.ativo or self.brincadeiras.ativo
                                                                      or self.habilidades.ativo or self.sossego.ativo)))   # o aviso passa na frente
        antes = self.behavior.mission
        cobrou = self.notas.tick(time.time(), pode=(
            self.pet.isVisible() and not self.paused and not self.asleep and not self.fullscreen
            and self.idle_seconds < PERTO_ATE_S and not self.lembretes.focando(time.time())))
        self.lembretes.tick(
            time.time(), visivel=self.pet.isVisible(), tela_cheia=self.fullscreen,
            pode_levar=not fixo and not ocupado, ocupado=ocupado, ocioso=self.idle_seconds,
            bounds=self.bounds(), cursor=cursor_pos(), now=time.monotonic())
        depois = self.behavior.mission
        if depois is not antes and depois and depois[0] == "deliver" and depois[1].aviso is not None:
            if not depois[1].aviso.startswith(PREFIXO):
                self.agiu("Trouxe um aviso", causa="você pediu")
        if cobrou:
            self.agiu("Cobrou uma tarefa", "COBRAR")

    def frame(self):
        """Um quadro da tela: move o corpo pela física e atualiza a animação do pet."""
        now = time.monotonic()
        dt = min(0.05, max(0.0, now - self.last_frame))
        self.last_frame = now
        if not self.pet.isVisible() or self.paused or self.wiping:
            return

        areas = self.screen_bounds()
        monitores = self.screen_geometries()
        bounds = self.bounds()
        cursor = cursor_pos()
        body = self.pet.body
        body.step(dt, bounds, self.platforms, areas, monitores)
        self.behavior.screen_areas = areas
        if not body.held and self.mesa.pin(body, now) == "arrancado":
            self.arrancar_notebook(now)
        speed = max(body.pop_impacts(), default=0.0)
        if speed >= HARD_IMPACT and now - self.last_impact >= IMPACT_COOLDOWN:
            self.last_impact = now
            self.senses.impact(min(1.0, 0.3 + (speed - HARD_IMPACT) / 1500.0))
            if self.asleep:
                self.sleep.wake(startled=True)
            if speed >= DIZZY_IMPACT:
                self.pet_state.dizzy_until = now + DIZZY_SECONDS
        motores = self._motores()
        self.behavior.canto = motores["CANTO"] >= LIMIAR_CANTO_HZ
        self.behavior.tick(dt, now, cursor, bounds, self.prof, self.platforms)
        estava = self.castigo.dentro
        self.castigo.act(now, body, bounds, cursor, self.pet_state, motores, asleep=self.asleep)
        self._contar_castigo(estava, motores)
        preso = self.castigo.dentro                  # no cantinho, nada de greve
        if self.protest.stage == 0:
            self.sad_ctl.carry(now, self.asleep or preso)
        else:
            self.sad_ctl.drop_sign()
        self.protest_ctl.carry(now, self.asleep or preso)
        ball_bounds = self._bounds_at(areas, self.ball.body.x, self.ball.body.y)
        self.ball.step(dt, ball_bounds, areas, monitores)
        self.revolucao.tick(
            now, dt, bounds, cursor, self.cursor_vel, self.pet.body, self.pet.isVisible(),
            revoltado=self.protest.stage == 4 and not self.asleep and not preso and self.pet.isVisible(),
            papel_hz=motores["PAPEL"],
            obstaculos=self._obstaculos_da_mesa(),
        )
        # o cursor também bate na bolinha
        if self._prev_cursor is not None and now > self._prev_cursor_t:
            k = now - self._prev_cursor_t
            self.cursor_vel = ((cursor[0] - self._prev_cursor[0]) / k, (cursor[1] - self._prev_cursor[1]) / k)
        self._prev_cursor, self._prev_cursor_t = cursor, now
        if not self.convite.carregando:              # com ele, a bolinha passa pelo cursor e pelos post-its
            self.last_cursor_push = push_from_cursor(self.ball, cursor, self.cursor_vel, now, self.last_cursor_push)
            bounce_off(self.ball, [(g.x(), g.y(), g.width(), g.height())
                                   for g in (t.geometry() for t in self.mischief.things if not t.carried)])
        self._atualizar_convite(now, dt, bounds, cursor)
        self._atualizar_brincadeira(now, dt, bounds, cursor, areas, monitores)
        self._atualizar_habilidade(now, dt, bounds, cursor, areas, motores)
        self._atualizar_sossego(now, dt, bounds, cursor)
        self.behavior.toy = (self.ball.body.x, self.ball.body.y) if self.ball.isVisible() else None
        self.mischief.tick(dt, bounds[3])
        self.pet.animate(now)
        self.maybe_mischief(now, dt, bounds, cursor, motores)

    def _contar_castigo(self, estava, motores):
        """Entrou, fugiu ou saiu do canto neste quadro? (tirar ele de lá com a mão não é ação dele)"""
        if self.castigo.dentro and not estava:
            self.agiu("Ficou de castigo", causa="foi colocado no cantinho")
            self.humor.aconteceu("castigo")
            self.palavras.aconteceu("castigo")
        elif estava and not self.castigo.dentro:
            if self.castigo.fuga is not None:
                self.agiu("Tentou fugir do canto", "FUGIR")
            elif motores["ACEITAR"] >= LIMIAR_PERDAO_HZ and not self.pet.body.held:
                self.agiu("Saiu do castigo", "ACEITAR")

    def _atualizar_convite(self, now, dt, bounds, cursor):
        """O convite para brincar: decide se pode agora e trata a sua resposta."""
        chamava, rates = self.convite.ativo, self.brain.pool_rates()
        resposta = self.convite.tick(
            dt, now, pode=self._pode_chamar(now, bounds, cursor), tedio=self.drives.channels()["BOREDOM"],
            rates=rates, empurrou=self.last_cursor_push == now, teste=self.perms["modo_teste"],
            situacao=self.activity, ganho=self.costumes.ganho("convite", self.activity),
            escolher=lambda: self._escolher_brincadeira(now, bounds, cursor))
        if self.convite.ativo and not chamava:
            self.agiu("Foi buscar a bolinha para chamar você", max(("PLAYFUL", "CURIOUS"), key=rates.get))
        elif resposta == "ignorado":
            self.agiu("Parou de chamar para brincar", causa="o convite ficou sem resposta")
            if now >= self.brincar_ate:              # se foi você que pediu, não ensina sobre a hora
                self.costumes.aprender("convite", self.convite.situacao, -0.6)
                self.preferencias.aprender("bola", RECUSOU)
        elif resposta == "jogou":
            self.agiu("Foi buscar a bolinha", causa="você jogou com ele")
            if self.convite.rodadas == 1:            # um convite, um resultado: as rodadas seguintes não contam
                self.costumes.aprender("convite", self.convite.situacao, 1.0)
                self.preferencias.aprender("bola", TOPOU)
                self._realizou("bola")
            self._brincou(now)
        elif resposta in BRINCADEIRAS:
            self.brincadeiras.comecar(resposta, now, self._cena(bounds, cursor), self.activity)
            if resposta == "caixa" and sono(self.drives.energy) > 0.5:
                self.agiu(BRINCADEIRAS[resposta], causa="estava com sono")
            else:
                self.agiu(BRINCADEIRAS[resposta], max(("PLAYFUL", "CURIOUS"), key=rates.get))

    def _brincou(self, now):
        """Você brincou com ele: humor, palavras, sonhos, tédio e companhia, em qualquer brincadeira."""
        self.humor.aconteceu("brincadeira")
        self.palavras.aconteceu("brincadeira")
        self.emotion.force("feliz", 3.0, now, PRIORITY["brincadeira"])
        self.sonhos.lembrar("brincadeira", {**self.intensities, "TOY_NEAR": 1.0}, now)
        self.drives.stimulate("play")
        self.drives.touched("play")
        self.memory.on_interaction()
        self.timeline.note_interaction()

    def _cena(self, bounds, cursor, areas=(), monitores=()):
        """O que as brincadeiras enxergam do mundo. Só com a permissão elas recebem como mover o cursor."""
        segura = self.perms["segurar_cursor"] and plataforma.TEM_SEGURAR_CURSOR
        return Cena(bounds, cursor, self.cursor_vel, self.platforms, list(areas), list(monitores),
                    QCursor.setPos if segura else None, plataforma.botao_apertado, self.asleep)

    def _atualizar_brincadeira(self, now, dt, bounds, cursor, areas, monitores):
        """Bolhas, novelo, caixa, esconde-esconde e pega-pega: começa a que você pediu e conduz a que está em curso."""
        brincadeiras, cena = self.brincadeiras, self._cena(bounds, cursor, areas, monitores)
        if self.brincadeira_pedida is not None:
            nome, ate = self.brincadeira_pedida
            body = self.pet.body
            if now >= ate or self.asleep or self.impedido_de_brincar(now):
                self.brincadeira_pedida = None
            elif body.grounded and body.upright() and not body.held:
                self.brincadeira_pedida = None
                self.convite.cancelar(now, self.perms["modo_teste"])
                self.behavior.drop_carried()
                brincadeiras.comecar(nome, now, cena, self.activity, pedido=True)
                self.agiu(BRINCADEIRAS[nome], causa="você pediu pelo menu")
        jogo, pedido, situacao = brincadeiras.atual, brincadeiras.pedido, brincadeiras.situacao
        resultado = brincadeiras.tick(dt, now, cena, digitando=self.keyboard_active,
                                      pode=self.perms["brincadeiras"] and not self.impedido_de_brincar(now))
        if brincadeiras.emocao:
            self.emotion.force(brincadeiras.emocao, 1.5, now, PRIORITY["brincadeira"])
            brincadeiras.emocao = None
        if resultado == "topou":
            self.preferencias.aprender(jogo.nome, PEDIU if pedido else TOPOU)
            if not pedido:
                self.costumes.aprender("convite", situacao, 1.0)
                self.convite.contar(situacao, True)
            self._brincou(now)
            self._realizou(jogo.nome)
        elif resultado == "sozinho":                 # você só não entrou: diz pouco sobre o jogo e nada sobre a hora
            self._realizou(jogo.nome)
            self.preferencias.aprender(jogo.nome, SOZINHO)
        elif resultado == "recusou":
            self.agiu("Parou de chamar para brincar", causa="o convite ficou sem resposta")
            self.preferencias.aprender(jogo.nome, RECUSOU)
            self.costumes.aprender("convite", situacao, -0.6)
            self.convite.contar(situacao, False)
        if brincadeiras.acabou:                      # também se foi pelo menu ou pela pausa
            brincadeiras.acabou = False
            self.convite.descansar(now, self.perms["modo_teste"])

    def _usar_habilidade(self, nome, now, bounds, cursor, pedido=False, **motivo):
        """Começa uma habilidade, com a tinta na cor do contorno dele."""
        self.convite.cancelar(now, self.perms["modo_teste"])
        self.behavior.drop_carried()
        self.habilidades.comecar(nome, now, bounds, cursor, self.pet.aparencia.moldura, pedido)
        self.agiu(HABILIDADES[nome], **motivo)
        self._realizou(nome)

    def _atualizar_habilidade(self, now, dt, bounds, cursor, areas, motores):
        """Nadar, tinta, camuflagem e borda da tela: começa a pedida ou a que a rede quis, e conduz a que está em curso."""
        hab, body, teste = self.habilidades, self.pet.body, self.perms["modo_teste"]
        if not hab.tem:
            return
        no_chao = body.grounded and body.upright() and not body.held
        if self.habilidade_pedida is not None:
            nome, ate = self.habilidade_pedida
            if now >= ate or self.asleep or self.impedido_de_brincar(now):
                self.habilidade_pedida = None
            elif no_chao:
                self.habilidade_pedida = None
                self.brincadeiras.encerrar(now)
                self._usar_habilidade(nome, now, bounds, cursor, pedido=True, causa="você pediu pelo menu")
        elif hab.atual is None and no_chao and self._sossego(now) and not self.pet_state.at_desk \
                and not self.behavior.mission and not self.impedido_de_brincar(now):
            nome = hab.sortear(dt, now, motores, teste)
            if nome and self.desejos.nome == "nadar" and "nadar" in hab.tem:
                nome = "nadar"
            if nome:
                self._usar_habilidade(nome, now, bounds, cursor, alvo=hab.motivo(nome, motores))
        hab.tick(dt, now, areas, cursor, digitando=self.keyboard_active, teste=teste,
                 pode=self.perms["habilidades"] and not self.impedido_de_brincar(now, susto=hab.atual == "tinta"))
        if hab.emocao:
            self.emotion.force(hab.emocao, 1.5, now, PRIORITY["brincadeira"])
            hab.emocao = None

    @property
    def _aconchegado(self):
        """Está na caixa ou na poltrona, onde pode dormir."""
        return self.brincadeiras.na_caixa or self.sossego.pode_dormir

    def _opcoes_de_desejo(self):
        """{desejo: (peso, por quê)} do que faz sentido querer agora, com o que você ligou e este personagem sabe."""
        canais = self.drives.channels()
        trabalhando = self.activity in ("PROGRAMMING", "DESIGNING")
        opcoes = necessidades(
            energia=self.drives.energy, tedio=canais["BOREDOM"], carencia=canais["LONELY"], fome=self.desejos.fome,
            humor=self.humor.valor, rates=self.brain.pool_rates(), trabalhando=trabalhando, presente=self.activity != "AWAY")
        perms = self.perms
        vale = {"carinho": perms["carinho"], "nadar": perms["habilidades"] and "nadar" in self.habilidades.tem,
                "musica": perms["gosto_musical"] and bool(self.gosto_musical.pet.preferidos()),
                "bola": perms["convite"] and perms["bolinha"] and not self.ball_stored,
                **{nome: perms["brincadeiras"] and (perms["cutucar"] or not jogo.convida)
                   for nome, jogo in self.brincadeiras.jogos.items()}}
        return {nome: opcao for nome, opcao in opcoes.items() if vale.get(nome, True)}

    def _desejar(self, now, dt, caressing):
        """O desejo nasce, cresce, aparece na nuvem de pensamento e se satisfaz com carinho ou música."""
        if not self.perms["desejos"]:
            return
        desejos, st = self.desejos, self.pet_state
        desejos.tick(dt, not self.asleep, self.perms["modo_teste"])
        if self.asleep:
            return
        if self.sossego.pode_dormir:
            self.drives.energy = min(1.0, self.drives.energy + dt / DESCANSO_POLTRONA_S)
        if caressing:
            self._realizou("carinho")
        if self.gosto_musical.animo >= GOSTA_DA_MUSICA:
            self._realizou("musica")
        impedido = self.impedido_de_brincar(now)
        if desejos.pode_nascer and not impedido:
            combinam = combina(self.brain.pool_rates(), self.drives.energy)
            gostos = {nome: self.behavior.play.w.get(nome, 1.0) * self.preferencias.peso(nome) * combinam.get(nome, 1.0)
                      for nome in ("bola", *BRINCADEIRAS)}
            if desejos.nascer(self._opcoes_de_desejo(), gostos):
                self._mostrar_desejo = now
        if desejos.nome is not None and now >= self._mostrar_desejo and not impedido and not self.sossego.ativo \
                and now >= st.balao_until:
            self._mostrar_desejo = now + DESEJO_MOSTRA_S
            st.pensamento, st.pensamento_ate = desejos.nome, now + PENSAMENTO_DESEJO_S

    def _realizou(self, nome):
        """Isto aconteceu. Se era o que ele queria, fica feliz e o humor melhora."""
        if not self.perms["desejos"] or nome not in NOMES_DESEJOS or not self.desejos.realizar(nome):
            return
        self.pet_state.pensamento_ate = 0.0
        self.humor.aconteceu("desejo")
        self.emotion.force("feliz", 3.0, time.monotonic(), PRIORITY["brincadeira"])

    def _atualizar_sossego(self, now, dt, bounds, cursor):
        """Poltrona, café, biscoito, observar e refletir: começa o que você ofereceu ou o que ele quer, e conduz."""
        sossego, body = self.sossego, self.pet.body
        impedido = not self.perms["desejos"] or self.impedido_de_brincar(now)
        livre = body.grounded and body.upright() and not body.held and not self.asleep and not impedido
        nome, causa, pedido = None, self.desejos.porque, False
        if self.sossego_pedido is not None:
            if now >= self.sossego_pedido[1] or self.asleep or impedido:
                self.sossego_pedido = None
            elif livre:
                nome, causa, pedido = self.sossego_pedido[0], "você ofereceu", True
                self.sossego_pedido = None
        elif (livre and self.desejos.nome in TIPOS_SOSSEGO and not self.behavior.mission and not self.pet_state.at_desk
              and not self.pet_state.caressing(now) and self.desejos.resolveu(dt)):
            nome = self.desejos.nome
        if nome is not None:
            self.convite.cancelar(now, self.perms["modo_teste"])
            self.brincadeiras.encerrar(now)
            self.behavior.drop_carried()
            sossego.temas = [lembranca["tipo"] for lembranca in self.sonhos.dia]
            sossego.comecar(nome, now, self._cena(bounds, cursor), self.activity, pedido)
            self.agiu(SOSSEGO[nome], causa=causa)
        sossego.tick(dt, now, self._cena(bounds, cursor), pode=not impedido)
        if sossego.emocao:
            self.emotion.force(sossego.emocao, 1.5, now, PRIORITY["brincadeira"])
            sossego.emocao = None
        if sossego.realizou is not None:
            feito, sossego.realizou = sossego.realizou, None
            if feito == "cafe":
                self.drives.energy = min(1.0, self.drives.energy + ENERGIA_CAFE)
            elif feito == "observar":
                self.drives.contact *= 0.8                   # ver você também é companhia
            self._realizou(feito)

    def _sossego(self, now):
        """As habilidades estão ligadas e você não está digitando nem trabalhando."""
        return (self.perms["habilidades"] and not self.keyboard_active
                and self.activity not in ("PROGRAMMING", "DESIGNING", "AWAY"))

    def _soltar_tinta(self, now):
        """Reflexo do susto, para quem tem tinta. No meio de uma brincadeira ou sentado, fica só no susto."""
        if ("tinta" not in self.habilidades.tem or self.brincadeiras.ativo or self.convite.ativo or self.pet_state.at_desk
                or not self.pet.isVisible() or not self._sossego(now) or self.impedido_de_brincar(now, susto=True)):
            return
        self._usar_habilidade("tinta", now, self.bounds(), cursor_pos(), alvo="STARTLE")

    def impedido_de_brincar(self, now, susto=False):
        """
        Por que nenhuma brincadeira pode acontecer agora, em poucas palavras, ou None. Vale também para parar.
        `susto`: estar assustado não impede (a tinta nasce do susto).
        """
        st = self.pet_state
        if self.fullscreen or self.lembretes.focando(time.time()):
            return "você está em foco" if not self.fullscreen else "há uma janela em tela cheia"
        if self.castigo.dentro or self.castigo.fuga is not None:
            return "está de castigo"
        if st.protest_stage or st.emotion in ("bravo", "triste", "dramatico") \
                or (self.behavior.canto and not self.asleep):         # dormindo na caixa, o corpo não vai ao cantinho
            return "não está com vontade"
        if not susto and (st.emotion == "assustado" or st.dizzy(now)):
            return "está se recuperando de um susto"
        if self.asleep and not self._aconchegado:
            return "está dormindo"
        return None

    def _brincadeiras_possiveis(self, now, bounds, cursor):
        """{brincadeira: gosto do pet} das que ele pode começar sozinho agora, sem atrapalhar você."""
        gostos, body = {}, self.pet.body
        if self._pode_convidar(now, bounds, cursor):
            gostos["bola"] = self.behavior.play.weight("bola")
        if (self.perms["brincadeiras"] and self.perms["convite"] and not self.keyboard_active
                and self.activity not in ("PROGRAMMING", "DESIGNING", "AWAY") and not self.impedido_de_brincar(now)
                and not self.pet_state.at_desk and body.grounded and body.platform is None and body.upright()
                and not self.behavior.mission and bounds[0] <= cursor[0] < bounds[2]
                and bounds[1] <= cursor[1] < bounds[3] + 200):
            for nome in BRINCADEIRAS:
                if self.perms["cutucar"] or not self.brincadeiras.jogos[nome].convida:     # elas usam o clique nele
                    gostos[nome] = self.behavior.play.w.get(nome, 1.0)
        return {nome: gosto for nome, gosto in gostos.items() if gosto > 0}

    def _pode_chamar(self, now, bounds, cursor):
        """Um convite em curso segue enquanto pode; um novo precisa de alguma brincadeira possível."""
        if self.convite.ativo:
            return self._pode_convidar(now, bounds, cursor)
        return bool(self._brincadeiras_possiveis(now, bounds, cursor))

    def _escolher_brincadeira(self, now, bounds, cursor):
        """De qual ele chama agora: o gosto dele, vezes o que aprendeu do seu, vezes o que combina com o estado dele."""
        possiveis = self._brincadeiras_possiveis(now, bounds, cursor)
        if self.desejos.nome in possiveis and self.perms["desejos"]:
            return self.desejos.nome
        return self.preferencias.escolher(possiveis,
                                          combina(self.brain.pool_rates(), self.drives.energy)) or "bola"

    def _aprender_travessura(self, contexto, acao, valencia):
        """O fim de uma travessura ensina se aquela era uma boa hora (não fazer nada, ou não ter reação, não ensina)."""
        if acao != "nada" and abs(valencia) > 0.1:
            self.costumes.aprender("travessura", contexto.partition("|")[0], valencia)

    def _pode_convidar(self, now, bounds, cursor):
        """Só chama quando você está no computador sem trabalhar nem digitar, e ele e a bolinha estão livres."""
        body, bola, st = self.pet.body, self.ball.body, self.pet_state
        if not (self.perms["convite"] and self.ball.isVisible() and self.behavior.play.weight("bola") > 0):
            return False
        ocupado = self.keyboard_active or self.activity in ("PROGRAMMING", "DESIGNING", "AWAY")
        if self.fullscreen or self.lembretes.focando(time.time()) or (ocupado and now >= self.brincar_ate):
            return False
        if (self.asleep or self.castigo.dentro or self.castigo.fuga is not None or st.protest_stage or st.at_desk
                or self.behavior.canto or st.dizzy(now) or st.emotion in SEM_CONVITE):
            return False
        if self.convite.ativo:
            return True
        return (body.grounded and body.platform is None and body.upright() and not self.behavior.mission
                and not self.ball.handled_by_user(now) and bola.grounded
                and all(bounds[0] <= x < bounds[2] for x in (bola.x, cursor[0]))
                and bounds[1] <= cursor[1] < bounds[3] + 200)

    def _notebook_perto(self):
        """Diz se o notebook está ao alcance dele: a distância do corpo até o centro do notebook."""
        nb = self.mesa.caderno
        dx = nb.x() + nb.width() / 2 - self.pet.body.x
        dy = nb.y() + nb.height() / 2 - self.pet.body.y
        return math.hypot(dx, dy) <= ALCANCE_NOTEBOOK

    def _atualizar_mesa(self, now):
        """O neurônio SENTAR decide se ele senta no notebook. Aqui só entram as condições do corpo."""
        rates = self.brain.pool_rates()
        motores = self._motores()
        pode_sentar = (not self.asleep and self.pet.body.grounded and not self.pet.body.held
                       and not self.behavior.mission and not self.in_flight
                       and not self.castigo.dentro and self.castigo.fuga is None)   # preso ou fugindo não senta
        if not self._notebook_perto() and motores["SENTAR"] >= LIMIAR_SENTAR_HZ and pode_sentar and not self.mesa.sentado:
            self.pet_state.exclamacao_until = now + EXCLAMACAO_SEGUNDOS     # quer trabalhar, mas o notebook está longe
        pode_sentar = pode_sentar and self._notebook_perto()
        levantou = self.pet_state.at_desk and not self.mesa.sentado
        sentar = motores["SENTAR"] * self.costumes.ganho("notebook", self.activity)
        mudou = self.mesa.tick(now, rates, sentar, pode_sentar, self.behavior.play)
        if mudou:
            self.sentou_em = now if self.mesa.sentado else None
        elif self.sentou_em is not None and now - self.sentou_em >= SENTADO_EM_PAZ_S:
            self.sentou_em = None                    # uma vez por sentada
            self.costumes.aprender("notebook", self.activity, 0.4)
        if mudou and self.mesa.sentado:
            self.agiu("Sentou no notebook", "SENTAR")
        elif mudou and pode_sentar:
            self.agiu("Saiu do notebook", "SENTAR", contra=True)
        if levantou:
            self.pet.raise_()                      # o notebook ficou na frente dele: ele volta para a frente
        self.pet_state.at_desk = self.mesa.sentado
        self.pet_state.desk_top = self.mesa.caderno.y() if self.mesa.sentado else None
        self.behavior.play_pull = pull(rates)
        if self.mesa.pop_recusa():                 # pediram para trabalhar e ele não quis
            self.pulso_recusa = min(1.0, 0.4 + 0.2 * self.mesa.pedidos_recentes())
            if self.debugging():
                log(f"[notebook] recusou o pedido (pedidos recentes: {self.mesa.pedidos_recentes()})")

    def _pode_soltar_fogo(self):
        """Diz se pode soltar fogos de artifício agora (permitido, acordado e pet visível)."""
        return self.perms["fogos"] and not self.asleep and self.pet.isVisible()

    def _obstaculos_da_mesa(self):
        """Retângulos dos post-its e objetos, onde a bolinha de papel bate."""
        return [(g.x(), g.y(), g.width(), g.height())
                for g in (t.geometry() for t in self.mischief.things if not t.carried)]

    def maybe_mischief(self, now, dt, bounds, cursor, motores):
        """Decide se vai aprontar uma travessura agora (não aprontar de castigo nem dormindo)."""
        if self.castigo.dentro:                      # de castigo não apronta (e não deixa objeto solto)
            return
        if self.lembretes.focando(time.time()):      # sessão de foco: nada de travessura
            return
        pedido = self.mischief_ctl.pedido_forcado
        acao = self.mischief_ctl.maybe_act(
            now, dt, bounds, cursor, self.pet.body, motores=motores,
            activity=self.activity, emotion=self.pet_state.emotion, perms=self.perms, prof=self.prof,
            fullscreen=self.fullscreen, asleep=self.asleep, protest_stage=self.protest.stage,
            working=self.activity in ("PROGRAMMING", "DESIGNING") and not self.mesa.sentado,
            ganho=1.0 if self.protest.stage == 4 else self.costumes.ganho("travessura", self.activity),
        )
        if acao in TRAVESSURAS:                      # "nada" também é uma escolha, mas não se vê
            self.agiu(TRAVESSURAS[acao], "TRAVESSURA", "você pediu pelo menu" if pedido else None)

    # ---------------- interação ----------------

    # ---------------- controles ----------------

    # ---------------- menu do botão direito ----------------

