"""
INTERAÇÃO - o que você faz com o pet: cutucar, arrastar, arremessar, dispensar travessuras,
os comandos do menu do botão direito e o notebook.

Cada interação vira sinal para a rede (sentidos), homeostase, condicionamento e memória.
Pausado ou desligado, as interações não mexem no estado (ver SessaoMixin._congelado).
Mixin de PestinhaApp: usa os atributos criados em PestinhaApp.__init__.
"""

from ..log import log
import time
from PySide6.QtWidgets import QMenu, QSystemTrayIcon
from .. import config, plataforma
from ..body.pet import cursor_pos
from ..core.atalhos import Atalhos
from ..core.brincadeiras import NOMES
from ..core.desejos import NOMES as NOMES_DESEJOS, SOSSEGO
from ..core.habilidades import NOMES as NOMES_HABILIDADES
from ..core.frases import analisar
from ..mind.motivos import entendeu, ouviu
from ..ajustes import (
    DISPENSA_RAPIDA,
    INSATISFACAO_NOTEBOOK,
    COOLDOWN_CUTUCADA as POKE_COOLDOWN,
    ESPERA_MEDIDA_CUTUCADA as POKE_PROBE,
    HZ_RESPOSTA_CHEIA as POKE_FULL_HZ,
    RESPOSTA_MINIMA as POKE_MIN_RESPONSE,
)

FOCO_DO_MENU_MIN = 25
PEDIDO_ESPERA_S = 10.0          # s que o pedido de uma brincadeira espera ele pousar ou se endireitar
PEDIDO_BRINCAR_S = 60.0         # s em que o seu pedido vale mais que "está digitando"


class InteracaoMixin:
    """Ações do usuário sobre o pet: cutucar, arrastar, arremessar, dispensar travessuras e o menu do botão direito. Vira atributo de PestinhaApp."""
    def on_poke(self):
        """Você cutucou o pet: ele reage e a rede recebe o toque (ignorado na pausa)."""
        if self._congelado():
            return
        now = time.monotonic()
        if not self.asleep and self.brincadeiras.tocou():
            return                                   # era uma jogada (achou, aceitou, ajudou), não uma cutucada
        if now - self.last_poke < POKE_COOLDOWN:
            return
        self.sad.grievance = max(0.0, self.sad.grievance - 0.25)     # cutucar alegra um pouco
        self.last_poke = now
        self.conditioning.outcome(now)
        self.senses.poke()
        self.timeline.note_interaction()
        self.drives.stimulate("poke")
        self.drives.touched("poke")
        self.memory.on_interaction()
        if self.asleep:
            self.sleep.wake(startled=True)
            self.senses.acordado()
        # a reação NÃO é fixa: mede-se o que a rede fez com a cutucada (ver poke_reflex)
        self.poke_probe = (now + POKE_PROBE, self.brain.motor_activity()["CHEER"])

    def poke_reflex(self, delta_hz):
        """
        Tamanho da reação = aumento real de CHEER causado pela cutucada.
        Com cutucadas repetidas a sinapse de POKE habitua e a resposta encolhe:
        pulo grande, pulo menor, só os olhos, quase nada. Volta depois de minutos.
        """
        self.poke_probe = None
        response = max(0.0, min(1.0, delta_hz / POKE_FULL_HZ))
        if self.protest.stage == 3:
            response *= 0.2                         # em greve: mal responde
        self.last_poke_response = response
        body = self.pet.body
        if response >= POKE_MIN_RESPONSE and body.grounded:
            body.jump(0.0, -(150.0 + 650.0 * response))
            self.agiu("Deu um pulo", causa="você cutucou")
        else:
            self.pet_state.blink_until = time.monotonic() + 0.13       # só pisca e olha
            cx, cy = cursor_pos()
            self.behavior.look_at(cx, cy, time.monotonic())
        if self.debugging():
            eff = self.brain.efficacy()["POKE"]
            log(f"[cutucada] resposta da rede {response:.2f} "
                  f"(+{delta_hz:.1f} Hz em CHEER, eficácia POKE {eff:.2f})")

    def on_drag_started(self):
        """Você pegou o pet: ele sente o arraste e a insatisfação baixa um pouco (você está interagindo)."""
        if self._congelado():
            return
        self.sad.grievance = max(0.0, self.sad.grievance - 0.1)
        self.conditioning.outcome(time.monotonic())
        self.senses.set_dragging(True)
        self.timeline.note_interaction()
        self.drives.stimulate("drag")
        self.drives.touched("drag")
        self.memory.on_interaction()
        if self.asleep:
            self.sleep.wake(startled=True)
            self.senses.acordado()

    def on_thrown(self, speed):
        """Você arremessou o pet: a velocidade vira intensidade do arremesso; ele não aprende com isso na pausa."""
        if self._congelado():
            return
        self.conditioning.outcome(time.monotonic())
        self.senses.thrown(min(1.0, speed / 2000.0))
        self.timeline.note_interaction()
        self.drives.stimulate("throw")
        self.drives.touched("throw")
        self.in_flight = True

    def on_dismissed(self, thing, elapsed):
        """Você dispensou uma travessura: ela some, e o tempo até você fechar vira aprendizado (fechar rápido é pior)."""
        if thing.aviso is not None:
            self.lembretes.visto(thing)              # um aviso que você pediu: fechar não é dispensar o pet
            return
        if self._congelado():
            return                                   # o objeto some, mas não vira aprendizado na pausa
        self.notas.dispensou(thing, elapsed < DISPENSA_RAPIDA)
        self.humor.aconteceu("dispensa")
        self.palavras.aconteceu("dispensa")
        self.mischief_ctl.on_dismissed(thing, elapsed, self.prof, time.monotonic())

    def arrancar_notebook(self, now):
        """Arrancaram o notebook dele: ele levanta e fica bravo ou triste, conforme o pet."""
        self.mesa.levantar_arrancado(now)
        self.sentou_em = None
        self.costumes.aprender("notebook", self.activity, -0.8)
        self.agiu("Saiu do notebook", causa="o notebook foi levado")
        self.senses.dismissed()                    # a dispensa entra na rede como frustração
        alvo = self.sad_ctl if self.reacao_notebook == "triste" else self.protest_ctl
        alvo.provoke(INSATISFACAO_NOTEBOOK)
        if self.debugging():
            log(f"[notebook] arrancado: reação {self.reacao_notebook}")

    def show_pet_menu(self, pos):
        """Mostra o menu do botão direito no pet; cada item fica desativado se não fizer sentido agora."""
        menu = QMenu()
        perms = self.perms

        def item(text, fn, enabled=True):
            """Cria um item do menu; `enabled=False` deixa o item visível mas sem ação."""
            act = menu.addAction(text)
            act.setEnabled(enabled)
            act.triggered.connect(fn)

        if perms["desejos"] and self.desejos.nome is not None and not self.asleep:
            item(f"{self.nome} quer {NOMES_DESEJOS[self.desejos.nome]}", lambda: None, False)
            menu.addSeparator()
        item("Cutucar", self.menu_poke, perms["cutucar"])
        item("Dar carinho", self.menu_caress, perms["carinho"])
        item("Falar com ele...", self.open_conversa)
        menu.addSeparator()
        item("Jogar a bolinha perto dele", self.menu_place_ball, perms["bolinha"])
        item("Guardar a bolinha", self.menu_store_ball, perms["bolinha"] and not self.ball_stored)
        self._menu_de_brincadeiras(menu)
        self._menu_de_habilidades(menu)
        self._menu_de_sossego(menu)
        menu.addSeparator()
        item("Pedir para dormir", self.menu_sleep, not self.asleep)
        item("Pedir para trabalhar", self.menu_pedir_trabalho)
        item("Mostrar o notebook" if self.mesa.escondido else "Esconder o notebook",
             self.menu_alternar_notebook)
        focando = self.lembretes.focando(time.time())
        item("Fazer uma travessura agora", self.menu_mischief, perms["travessuras"] and not focando)
        menu.addSeparator()
        item("Lembretes e foco...", self.open_lembretes)
        if focando:
            item("Encerrar o foco", self.lembretes.agenda.encerrar_foco)
        else:
            item(f"Foco de {FOCO_DO_MENU_MIN} minutos", self.menu_foco)
        item("Anotações...", self.open_anotacoes)
        if perms["gosto_musical"]:
            item("Gosto musical...", self.open_gosto_musical)
        self._menu_de_programas(menu)
        menu.addSeparator()
        item("Cantinho do castigo", lambda: self.castigo.toggle(self.bounds()))
        item("Painel de sentimentos", lambda: self.floats.toggle("greve"))
        item("Monitor neural", lambda: self.floats.toggle("neural"))
        item("Configurações...", self.open_settings)
        menu.addSeparator()
        item("Esconder (volta pela bandeja)", self.toggle_hidden)
        item("Fechar", self.menu_close)
        menu.exec(pos)

    def dizer(self, texto):
        """Você falou com ele. Devolve uma frase curta sobre o que ele fez com isso."""
        if self._congelado():
            return f"{self.nome} está em pausa e não ouviu."
        if self.asleep:
            return f"{self.nome} está dormindo e não ouviu."
        contaram = self.palavras.ouvir(texto)
        self.ouvido.cancelar()                       # vale a última fala
        com_ia = self.perms["entender_frases"]
        if not contaram and not com_ia:
            return "Nenhuma palavra que ele aprenda aí. Números e palavras soltas como \"de\" e \"não\" ficam de fora."
        self.timeline.note_interaction()
        self.behavior.look_at(*cursor_pos(), time.monotonic())
        pedido = analisar(texto)[2]
        atendeu = " " + self._atender(pedido) if pedido else ""
        if com_ia:
            self.frase_ouvida = [p for p in contaram if p not in self.palavras.negadas]
            self.ouvido.ouvir(texto)
            return f"{self.nome} está pensando no que você disse...{atendeu}"
        return ouviu(self.palavras) + atendeu

    def _atender(self, pedido):
        """Um pedido de frases.PEDIDOS: só coisas que o menu dele já faz. Devolve o que aconteceu."""
        now = time.monotonic()
        if pedido == "dormir":
            self.menu_sleep()
            return "Vai tirar um cochilo."
        if pedido == "trabalhar":
            self.menu_pedir_trabalho()
            return "Vai pensar em trabalhar."
        self.brincar_ate = now + PEDIDO_BRINCAR_S
        if self.convite.ativo or not self._pode_convidar(now, self.bounds(), cursor_pos()):
            return "Agora não dá para buscar a bolinha."
        self.convite.comecar(now, self.activity)
        return "Foi buscar a bolinha."

    def _entender_frase(self):
        """Recolhe a resposta da IA, se chegou: ele sente a frase, e a janela conta o que ele entendeu."""
        sentimento = self.ouvido.tick()
        if sentimento is None:
            return
        if sentimento and not self.asleep:
            self.palavras.entender(self.frase_ouvida, sentimento)
        if self.janela_conversa and self.janela_conversa.isVisible():
            self.janela_conversa.mostrar(entendeu(sentimento, self.palavras))

    def _por_que_nao(self):
        """Por que ele não atenderia agora a um pedido de brincadeira ou habilidade, ou None."""
        if self._congelado():
            return "está em pausa"
        return "está dormindo" if self.asleep else self.impedido_de_brincar(time.monotonic())

    def _menu_de_brincadeiras(self, menu):
        """Submenu Brincar: as cinco brincadeiras ou, se agora não dá, o motivo."""
        brincar = menu.addMenu("Brincar")
        motivo = ("ligue \"Outras brincadeiras\" nas configurações" if not self.perms["brincadeiras"]
                  else self._por_que_nao())
        if motivo:
            brincar.addAction(f"Agora não: {motivo}").setEnabled(False)
        if self.brincadeiras.ativo:
            brincar.addAction("Parar a brincadeira").triggered.connect(lambda: self.brincadeiras.recolher(time.monotonic()))
        for nome, jogo in self.brincadeiras.jogos.items():
            acao = brincar.addAction(NOMES[nome])
            acao.setEnabled(not motivo and (self.perms["cutucar"] or not jogo.convida))
            acao.triggered.connect(lambda _=False, n=nome: self.menu_brincar(n))

    def _menu_de_habilidades(self, menu):
        """Submenu Habilidades, só para o personagem que tem alguma."""
        if not self.habilidades.tem:
            return
        habilidades = menu.addMenu("Habilidades")
        motivo = ("ligue \"Habilidades do personagem\" nas configurações" if not self.perms["habilidades"]
                  else self._por_que_nao())
        if motivo:
            habilidades.addAction(f"Agora não: {motivo}").setEnabled(False)
        elif self.habilidades.ativo:
            habilidades.addAction("Parar").triggered.connect(lambda: self.habilidades.parar(time.monotonic()))
        for nome in self.habilidades.tem:
            acao = habilidades.addAction(NOMES_HABILIDADES[nome])
            acao.setEnabled(not motivo)
            acao.triggered.connect(lambda _=False, n=nome: self.menu_habilidade(n))

    def _menu_de_sossego(self, menu):
        """Submenu Sossego: oferecer a poltrona, um café, um biscoito..."""
        sossego = menu.addMenu("Sossego")
        motivo = "ligue \"Desejos\" nas configurações" if not self.perms["desejos"] else self._por_que_nao()
        if motivo:
            sossego.addAction(f"Agora não: {motivo}").setEnabled(False)
        elif self.sossego.ativo:
            sossego.addAction("Parar").triggered.connect(lambda: self.sossego.encerrar(time.monotonic()))
        for nome, texto in SOSSEGO.items():
            acao = sossego.addAction(texto)
            acao.setEnabled(not motivo)
            acao.triggered.connect(lambda _=False, n=nome: self.menu_sossego(n))

    def menu_sossego(self, nome):
        """Menu: 'Sossego' (levanta do notebook; no ar ou tombado, espera uns segundos)."""
        if self._congelado():
            return
        now = time.monotonic()
        self._largar_tudo(now)
        self.sossego_pedido = (nome, now + PEDIDO_ESPERA_S)

    def menu_habilidade(self, nome):
        """Menu: 'Habilidades' (levanta do notebook; no ar ou tombado, espera uns segundos)."""
        if self._congelado():
            return
        now = time.monotonic()
        self._largar_tudo(now)
        self.habilidade_pedida = (nome, now + PEDIDO_ESPERA_S)

    def menu_brincar(self, nome):
        """Menu: 'Brincar' (levanta do notebook; no ar ou tombado, espera uns segundos)."""
        if self._congelado():
            return
        now = time.monotonic()
        self._largar_tudo(now)
        self.brincadeira_pedida = (nome, now + PEDIDO_ESPERA_S)

    def _largar_tudo(self, now):
        """Você pediu outra coisa: vale o último pedido, ele desce se estiver nadando e sai do notebook."""
        self.brincadeira_pedida = self.habilidade_pedida = self.sossego_pedido = None
        self.habilidades.parar(now)
        self.sossego.encerrar(now)
        if self.mesa.sentado:
            self.mesa.levantar_arrancado(now)
            self.sentou_em = None
            self.pet_state.at_desk, self.pet_state.desk_top = False, None
            self.pet_state.para_frente = True

    def _menu_de_programas(self, menu):
        """Submenu com os programas que você escolheu nas configurações."""
        programas = menu.addMenu("Abrir programa")
        for nome, caminho in Atalhos(self.paths.atalhos).itens:
            acao = programas.addAction(nome.replace("&", "&&"))
            acao.triggered.connect(lambda _=False, n=nome, c=caminho: self.abrir_programa(n, c))
        if programas.isEmpty():
            programas.addAction("Escolher nas configurações...").triggered.connect(self.open_settings)

    def abrir_programa(self, nome, caminho):
        """Abre o programa em que você clicou; se não der (foi movido ou desinstalado), avisa."""
        try:
            plataforma.abrir_programa(caminho)
        except OSError as erro:
            log(f"[atalhos] não abriu {nome}: {erro}")
            self.tray.icon.showMessage(config.APP_NOME, f"Não consegui abrir {nome}. Ele pode ter mudado de lugar.",
                                       QSystemTrayIcon.Warning, 5000)

    def menu_poke(self):
        """Menu: 'Cutucar' (ignora o intervalo mínimo entre cutucadas)."""
        self.last_poke = 0.0
        self.on_poke()

    def menu_caress(self):
        """Menu: 'Fazer carinho' (conta como carinho na rede, se não estiver pausado)."""
        if self._congelado():
            return
        self.pet_state.mark_caress()
        self.drives.touched("caress")
        self.memory.on_interaction()
        self.timeline.note_interaction()

    def menu_place_ball(self):
        """Menu: 'Pôr a bolinha' (coloca a bolinha perto do pet, no chão)."""
        self.ball_stored = False
        self.ball.body.x = self.pet.body.x + 130
        self.ball.body.y = self.bounds()[3] - 40
        self.ball.body.vx = self.ball.body.vy = 0.0
        self.update_visibility()

    def menu_store_ball(self):
        """Menu: 'Guardar a bolinha' (some com a bolinha até você pedir de novo)."""
        self.ball_stored = True
        self.update_visibility()

    def menu_sleep(self):
        """Menu: 'Dormir' (baixa a energia: ele cochila em vez de ficar acordado)."""
        if self._congelado():
            return
        now = time.monotonic()
        self.brincadeira_pedida = self.habilidade_pedida = self.sossego_pedido = None
        self.habilidades.parar(now)
        if self.sossego.ativo and self.sossego.atual.nome != "poltrona":     # na poltrona também
            self.sossego.encerrar(now)
        if self.brincadeiras.ativo and self.brincadeiras.atual.nome != "caixa":      # na caixa ele pode dormir
            self.brincadeiras.encerrar(now)
        self.drives.energy = min(self.drives.energy, 0.1)

    def menu_foco(self):
        """Menu: 'Foco de 25 minutos' (ele não apronta e tenta trabalhar junto)."""
        self.lembretes.iniciar_foco(FOCO_DO_MENU_MIN, time.time())

    def menu_mischief(self):
        """Menu: 'Aprontar' (pede uma travessura agora)."""
        self.convite.cancelar(time.monotonic())
        self.brincadeiras.encerrar(time.monotonic())
        self.habilidades.parar(time.monotonic())
        self.sossego.encerrar(time.monotonic())
        self.mischief_ctl.pedir(time.monotonic())

    def menu_alternar_notebook(self):
        """Menu: mostra ou esconde o notebook; sem o notebook, ele não pode sentar nele."""
        if self.mesa.sentado:
            self.sentou_em = None
            self.costumes.aprender("notebook", self.activity, -0.6)     # tirou enquanto ele trabalhava
        self.mesa.alternar_notebook()
        self.pet_state.at_desk = self.mesa.sentado
        if not self.mesa.sentado:
            self.pet_state.desk_top = None

    def menu_pedir_trabalho(self):
        """Menu: 'Pedir para trabalhar' (ele pode aceitar, ou recusar com frustração)."""
        if not self.mesa.em_pedido:                  # insistir não conta de novo
            self.costumes.aprender("notebook", self.activity, 0.6)
        self.brincadeiras.encerrar(time.monotonic())
        self.habilidades.parar(time.monotonic())
        self.sossego.encerrar(time.monotonic())
        self.mesa.pedir(time.monotonic())
