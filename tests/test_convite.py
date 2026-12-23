"""Convite para brincar: entediado, ele traz a bolinha, espera, e aceitar ou ignorar tem o efeito certo."""
import os
import random
import sys
import time
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pytest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from pestinha import config  # noqa: E402
from pestinha.ajustes import ESPERA_CONVITE_S, INTERVALO_CONVITE_S, RODADAS_CONVITE  # noqa: E402
from pestinha.paths import Paths  # noqa: E402
from pestinha.settings_store import SettingsStore  # noqa: E402


@pytest.fixture
def mundo(monkeypatch, tmp_path):
    """O app inteiro com o relógio na mão do teste, o cursor parado no meio da tela e a bolinha no chão."""
    qt = QApplication.instance() or QApplication([])
    import pestinha.app as app_mod
    monkeypatch.setattr(app_mod, "PanicHotkey", lambda: SimpleNamespace(ok=True, pressed=SimpleNamespace(connect=id)))
    monkeypatch.setattr(app_mod.senses, "list_windows", lambda exclude, escala=1.0: [])
    monkeypatch.setattr(app_mod.senses, "get_active_app", lambda: "explorer.exe")
    monkeypatch.setattr(app_mod.senses, "get_idle_seconds", lambda: 1.0)
    monkeypatch.setattr(app_mod.senses, "is_fullscreen", lambda: False)
    monkeypatch.setattr(QApplication, "quit", lambda *a: None)
    cursor, mono, parede = [500, 300], [time.monotonic()], [time.time()]
    monkeypatch.setattr(app_mod, "cursor_pos", lambda: tuple(cursor))
    monkeypatch.setattr(time, "monotonic", lambda: mono[0])
    monkeypatch.setattr(time, "time", lambda: parede[0])
    random.seed(7)
    paths = Paths(root=tmp_path)
    store = SettingsStore(paths)
    store.update(dict(config.DEFAULT_PERMISSIONS, travessuras=False, brincadeiras=False))
    b = app_mod.PestinhaApp(store, paths)
    for timer in b.findChildren(app_mod.QTimer):
        timer.stop()

    def rodar(segundos, ate=lambda: False):
        for _ in range(int(segundos * 30)):
            mono[0] += 1 / 30
            parede[0] += 1 / 30
            b.frame()
            if ate():
                return True
        return False

    rodar(4)                                        # os dois caem no chão
    m = SimpleNamespace(b=b, rodar=rodar, cursor=cursor, agora=lambda: mono[0], parede=lambda: parede[0], qt=qt)
    m.esperar = lambda: rodar(45, lambda: b.convite.fase == "esperar")
    yield m
    b.mischief.clear(avisos=True)


def entediar(b, monkeypatch):
    """Tédio e vontade no máximo: a rede é testada à parte, aqui interessa a regra."""
    b.drives.stimulation = 0.0
    monkeypatch.setattr(b.brain, "pool_rates", lambda: dict.fromkeys(("PLAYFUL", "CURIOUS", "FOCUS"), 1e6))


def test_traz_a_bolinha_para_perto_do_cursor_sem_encostar(mundo):
    b = mundo.b
    b.convite.comecar(mundo.agora())
    assert mundo.esperar()
    assert 60 < abs(b.ball.body.x - mundo.cursor[0]) < 200
    mundo.rodar(1)
    assert b.pet_state.balao_until > mundo.agora() and mundo.cursor == [500, 300]
    assert not b.pet.grab().isNull()                # o balão desenha sem erro


@pytest.mark.parametrize("x", [5, 90, 400, 700, 795])
def test_com_o_cursor_no_canto_ele_continua_na_tela(mundo, x):
    mundo.cursor[0] = x
    b = mundo.b
    b.convite.comecar(mundo.agora())
    assert mundo.esperar()
    esquerda, _, direita, _ = b.bounds()
    assert esquerda <= b.ball.body.x <= direita and esquerda <= b.pet.body.x <= direita
    assert abs(b.ball.body.x - x) > 60


def test_ignorado_desiste_sem_frustracao_e_demora_mais_para_chamar(mundo):
    b = mundo.b
    antes = (b.protest.grievance, b.sad.grievance)
    b.convite.comecar(mundo.agora())
    assert mundo.esperar()
    assert mundo.rodar(ESPERA_CONVITE_S + 1, lambda: b.convite.fase is None)
    assert b.behavior.mission is None and b.convite.ignorados == {None: 1}
    assert (b.protest.grievance, b.sad.grievance) == antes
    assert b.convite.proximo(None) - mundo.agora() == pytest.approx(2 * INTERVALO_CONVITE_S, abs=1)


def test_aceito_ele_fica_feliz_busca_de_novo_e_uma_hora_cansa(mundo):
    b = mundo.b
    b.drives.contact, b.drives.stimulation = 0.8, 0.1
    b.convite.comecar(mundo.agora())
    for rodada in range(1, RODADAS_CONVITE + 1):
        assert mundo.esperar(), rodada
        b.ball.dragging = True
        mundo.rodar(0.1)
        b.ball.dragging = False
        assert b.convite.rodadas == rodada and b.convite.brincando(mundo.agora())
        b.ball.kick(500.0, -400.0)
    assert not b.convite.ativo and b.emotion.override == "feliz"
    assert b.drives.contact < 0.8 and b.drives.stimulation > 0.1


def test_levar_a_bolinha_na_brincadeira_nao_e_tirar_dele(mundo):
    b = mundo.b
    pulsos = []
    b.senses.kick = lambda canal, valor: pulsos.append(canal)
    for brincando in (True, False):
        b.convite.jogou_em = mundo.agora() if brincando else -1e9
        b.toy_tracker.away = False
        b.ball.dragging = True
        b.ball.body.x = b.pet.body.x - 600
        b.think()
        assert ("TOY_TAKEN" in pulsos) is not brincando


def test_so_chama_com_tedio(mundo, monkeypatch):
    b = mundo.b
    entediar(b, monkeypatch)
    b.drives.stimulation = 1.0
    assert not mundo.rodar(1, lambda: b.convite.ativo)
    b.drives.stimulation = 0.0
    assert mundo.rodar(1, lambda: b.convite.ativo)


@pytest.mark.parametrize("motivo", [
    "foco", "digitando", "trabalhando", "ausente", "tela_cheia", "sem_permissao", "bolinha_guardada", "protesto",
    "castigo", "bravo", "dormindo"])
def test_nao_chama_e_para_na_hora_quando_nao_pode(mundo, monkeypatch, motivo):
    b = mundo.b
    b.convite.comecar(mundo.agora())
    mundo.rodar(0.1)
    assert b.convite.ativo
    if motivo == "foco":
        b.lembretes.iniciar_foco(25, mundo.parede())
    elif motivo == "digitando":
        b.keyboard_active = True
    elif motivo in ("trabalhando", "ausente"):
        b.activity = {"trabalhando": "PROGRAMMING", "ausente": "AWAY"}[motivo]
    elif motivo == "tela_cheia":
        b.fullscreen = True
    elif motivo == "sem_permissao":
        b.perms["convite"] = False
    elif motivo == "bolinha_guardada":
        b.menu_store_ball()
    elif motivo == "protesto":
        b.pet_state.protest_stage = 1
    elif motivo == "castigo":
        b.castigo.fuga = "fugindo"
        monkeypatch.setattr(b.castigo, "act", lambda *a, **k: None)
    elif motivo == "bravo":
        b.pet_state.emotion = "bravo"
    else:
        b.sleep.asleep = True
    entediar(b, monkeypatch)
    mundo.rodar(0.1)
    assert not b.convite.ativo and not b.convite.ignorados
    b.convite.terminou = -1e9
    assert not mundo.rodar(1, lambda: b.convite.ativo)


def test_pegar_o_pet_ou_pausar_encerra_sem_contar_como_ignorado(mundo):
    b = mundo.b
    b.convite.comecar(mundo.agora())
    b.pet.body.held = True
    mundo.rodar(0.2)
    b.pet.body.held = False
    assert b.convite.fase is None
    b.convite.comecar(mundo.agora())
    b.toggle_pause()
    b.toggle_pause()
    assert b.convite.fase is None and not b.convite.ignorados


def test_lembrete_passa_na_frente_do_convite(mundo):
    b = mundo.b
    b.lembretes.agenda.adicionar("reunião", mundo.parede() + 1)
    b.convite.comecar(mundo.agora())
    mundo.rodar(1.5)
    assert mundo.rodar(5, lambda: b.pet.body.grounded)
    b.ver_lembretes()
    assert b.behavior.mission[0] == "deliver"
    b.behavior.mission = (*b.behavior.mission[:2], 100, b.behavior.mission[3])     # longe, para dar tempo de ver
    mundo.rodar(0.1)
    assert not b.convite.ativo and b.behavior.mission[0] == "deliver"
