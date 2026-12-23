"""Habilidades do personagem: nadar, tinta, camuflagem e borda da tela. Começam, acabam e não atrapalham."""
import math
import os
import random
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import pytest  # noqa: E402

import test_convite  # noqa: E402
from pestinha import config  # noqa: E402
from pestinha.ajustes import CAMUFLADO_S, INTERVALO_HABILIDADE_S, OPACIDADE_CAMUFLADO  # noqa: E402
from pestinha.body.desenho_rosto import aparencia_de  # noqa: E402
from pestinha.core.habilidades import NOMES, motor, pesos, validas  # noqa: E402
from pestinha.core.physics import Body  # noqa: E402
from pestinha.mind.motivos import HABILIDADES  # noqa: E402
from pestinha.paths import Paths  # noqa: E402

mundo = test_convite.mundo
TODAS = list(NOMES)
NO_AR = ["nadar", "tinta", "grudar"]


@pytest.fixture
def polvo(mundo):
    """O app com um pet que tem todas as habilidades, parado; `usar` é o menu Habilidades."""
    b = mundo.b
    b.perms.update(habilidades=True, convite=False, brincadeiras=True)
    b.pet_state.emotion = b.behavior.emotion = "contente"
    b.activity = "BROWSING"
    b.habilidades.tem = tuple(NOMES)
    b.brincadeiras.camufla = True
    mundo.h = b.habilidades
    b.behavior.next_roam = 1e12
    mundo.cursor[:] = [400, 60]

    def usar(nome):
        b.behavior.next_roam = 1e12
        b.menu_habilidade(nome)
        assert mundo.rodar(5, lambda: mundo.h.ativo), nome
        assert mundo.h.atual == nome

    mundo.usar = usar
    yield mundo
    mundo.h.recolher()


def normal(b):
    return (b.pet_state.opacidade, b.pet_state.lean, b.pet.body.flutua) == (1.0, 0.0, False)


def test_so_o_kraken_tem_e_lixo_no_json_nao_entra():
    tem = {pet: config.load_pet(Paths(), pet)["habilidades"] for pet in ("kraken", "bryan", "jorge")}
    assert tem == {"kraken": tuple(NOMES), "bryan": (), "jorge": ()}
    assert set(NOMES) == set(HABILIDADES)
    for lixo in (None, "nadar", 7, {"nadar": 1}, [None, 3, ["nadar"], "voar"]):
        assert validas(lixo) == ()
        assert config._pet_valido({"habilidades": lixo}).get("habilidades", ()) == ()
    assert validas(["grudar", "nadar", "nadar"]) == ("nadar", "grudar")


def test_flutuando_nao_ha_gravidade_nem_pouso():
    corpo = Body(100, 100, 60, 45)
    corpo.flutua, corpo.vx = True, 60.0
    for _ in range(60):
        corpo.step(1 / 60, (0, 0, 800, 600), [(1, 0, 800, 150)])
    assert corpo.y == 100 and corpo.x == pytest.approx(160) and not corpo.grounded
    corpo.flutua = False
    corpo.step(1 / 60, (0, 0, 800, 600), [])
    assert corpo.y > 100


@pytest.mark.parametrize("nome", TODAS)
def test_pedida_no_menu_acontece_dentro_da_tela_e_acaba(polvo, nome):
    b, body = polvo.b, polvo.b.pet.body
    polvo.usar(nome)
    esquerda, topo, direita, fundo = b.bounds()
    vistos = []
    assert polvo.rodar(60, lambda: vistos.append((body.x, body.y)) or polvo.h.atual is None)
    assert not b.pet.grab().isNull()
    assert all(esquerda <= x <= direita and topo <= y <= fundo for x, y in vistos)
    subiu = fundo - min(y for _, y in vistos)
    assert subiu > 200 if nome != "camuflar" else subiu < 60
    assert normal(b) and b.behavior.mission is None
    b.behavior.next_roam = 1e12
    assert polvo.rodar(3, lambda: body.grounded)
    polvo.rodar(4)
    assert polvo.h.janelas() == [] and b.pet_state.nado == (0.0, 0.0)


@pytest.mark.parametrize("nome", NO_AR)
def test_descer_nunca_e_uma_batida(polvo, nome):
    b = polvo.b
    batidas = []
    b.senses.impact = batidas.append
    polvo.usar(nome)
    polvo.rodar(4)
    b.fullscreen = True                                  # impedido no meio do caminho
    assert polvo.rodar(8, lambda: polvo.h.atual is None and b.pet.body.grounded)
    assert batidas == []


@pytest.mark.parametrize("nome", TODAS)
@pytest.mark.parametrize("motivo", ["foco", "protesto", "digitando", "permissao", "segurar"])
def test_para_quando_nao_pode(polvo, nome, motivo):
    b = polvo.b
    polvo.usar(nome)
    polvo.rodar(0.5)
    if motivo == "foco":
        b.lembretes.iniciar_foco(25, polvo.parede())
    elif motivo == "protesto":
        b.pet_state.protest_stage = 1
    elif motivo == "digitando":
        b.keyboard_active = True
    elif motivo == "permissao":
        b.perms["habilidades"] = False
    else:
        b.pet.body.held = True
        polvo.rodar(0.1)
        assert polvo.h.atual is None and normal(b)       # na mão, solta na hora
    assert polvo.rodar(6, lambda: polvo.h.atual is None)
    assert normal(b)


def test_nadando_desvia_do_cursor(polvo):
    body = polvo.b.pet.body
    random.seed(3)
    longe = []
    polvo.usar("nadar")
    polvo.cursor[:] = [400, 300]
    polvo.rodar(16, lambda: longe.append(math.dist((body.x, body.y), polvo.cursor)))
    assert min(longe) > 45                               # nunca em cima dele


def test_esconder_no_meio_do_nado_nao_o_faz_despencar(polvo):
    b = polvo.b
    batidas = []
    b.senses.impact = batidas.append
    polvo.usar("nadar")
    polvo.rodar(5)
    b.toggle_hidden()
    assert polvo.h.atual is None and polvo.h.janelas() == [] and normal(b)
    b.toggle_hidden()
    polvo.rodar(2)
    assert batidas == [] and b.pet.body.grounded


def test_pausa_deixa_ele_onde_esta_e_depois_continua(polvo):
    b = polvo.b
    polvo.usar("nadar")
    polvo.rodar(3)
    b.toggle_pause()
    antes = (b.pet.body.x, b.pet.body.y)
    polvo.rodar(2)
    assert (b.pet.body.x, b.pet.body.y) == antes and polvo.h.janelas() == []
    b.toggle_pause()
    assert polvo.rodar(25, lambda: polvo.h.atual is None) and normal(b)


def test_susto_solta_tinta_e_foge_do_cursor(polvo):
    b = polvo.b
    body = b.pet.body
    body.x = 400
    polvo.cursor[:] = [330, 500]
    b._soltar_tinta(polvo.agora())
    assert polvo.h.atual == "tinta" and len(polvo.h.janelas()) >= 1
    assert not polvo.h.janelas()[0].grab().isNull()
    b.pet_state.emotion = "assustado"                    # assustado, a fuga continua
    polvo.rodar(1)
    assert polvo.h.ativo and body.x > 480


@pytest.mark.parametrize("motivo", ["sem tinta", "digitando", "trabalhando", "desligada", "foco"])
def test_susto_sem_tinta_quando_nao_cabe(polvo, motivo):
    b = polvo.b
    if motivo == "sem tinta":
        polvo.h.tem = ("nadar",)
    elif motivo == "digitando":
        b.keyboard_active = True
    elif motivo == "trabalhando":
        b.activity = "PROGRAMMING"
    elif motivo == "desligada":
        b.perms["habilidades"] = False
    else:
        b.lembretes.iniciar_foco(25, polvo.parede())
    b._soltar_tinta(polvo.agora())
    assert polvo.h.atual is None and polvo.h.janelas() == []


def test_o_susto_da_rede_chama_a_tinta(polvo, monkeypatch):
    b = polvo.b
    chamou = []
    monkeypatch.setattr(b, "_soltar_tinta", chamou.append)
    b.emotion.force("assustado", 2.0, polvo.agora(), 99)
    b.think()
    b.think()
    assert len(chamou) == 1


def test_camuflado_some_e_o_cursor_revela(polvo):
    b = polvo.b
    polvo.usar("camuflar")
    polvo.rodar(3)
    assert b.pet_state.opacidade == pytest.approx(OPACIDADE_CAMUFLADO) and b.pet.body.vx == 0
    polvo.cursor[:] = [b.pet.body.x, b.pet.body.y]
    polvo.rodar(0.2)
    assert b.pet_state.balao_texto == "Me achou!" and b.emotion.override == "feliz"
    assert polvo.rodar(4, lambda: polvo.h.atual is None) and normal(b)


def test_camuflado_com_o_cursor_ja_em_cima_nao_se_entrega_na_hora(polvo):
    polvo.cursor[:] = [polvo.b.pet.body.x, polvo.b.pet.body.y]
    polvo.usar("camuflar")
    polvo.rodar(5)
    assert polvo.h.fase == "camuflado"
    assert polvo.rodar(CAMUFLADO_S, lambda: polvo.h.atual is None)


def test_grudado_da_lugar_ao_cursor(polvo):
    b = polvo.b
    polvo.usar("grudar")
    assert polvo.rodar(40, lambda: polvo.h.fase == "pendurado")
    polvo.rodar(1)
    assert abs(abs(b.pet_state.lean) - 90) < 12
    polvo.cursor[:] = [b.pet.body.x, b.pet.body.y]
    assert polvo.rodar(3, lambda: polvo.h.fase == "descer")


def test_camuflagem_vale_no_esconde_esconde(polvo):
    b = polvo.b
    jogo = b.brincadeiras.jogos["esconde"]
    cena = b._cena(b.bounds(), tuple(polvo.cursor))
    assert ("camuflado", None) in jogo.lugares(cena)
    b.brincadeiras.camufla = False
    assert ("camuflado", None) not in jogo.lugares(cena)
    b.brincadeiras.camufla = True
    jogo.lugares = lambda _cena: [("camuflado", None)]
    b.menu_brincar("esconde")
    assert polvo.rodar(10, lambda: jogo.fase == "escondido")
    polvo.rodar(1)
    assert b.pet_state.opacidade < 0.35 and b.pet_state.desvio == (0.0, 0.0)
    b.on_poke()
    polvo.rodar(0.1)
    assert jogo.fase == "achado" and b.pet_state.opacidade == 1.0


def test_a_rede_escolhe_qual_e_quando(polvo, monkeypatch):
    h, hz = polvo.h, {"WANDER": 8.0, "WATCH": 0.5, "SETTLE": 0.0}
    curioso, a_vontade = pesos({"WANDER": 12.0, "WATCH": 3.0, "SETTLE": 0.0}), pesos({"WANDER": 0.0, "WATCH": 0.0, "SETTLE": 9.0})
    assert max(a_vontade, key=a_vontade.get) == "camuflar" and curioso["grudar"] > 5 * curioso["camuflar"]
    assert "tinta" not in curioso
    assert motor("camuflar", {"WANDER": 0, "WATCH": 0, "SETTLE": 9}) == "SETTLE" and motor("nadar", hz) == "WANDER"
    monkeypatch.setattr(random, "random", lambda: 0.0)
    h.proxima = 0.0
    assert h.sortear(0.016, polvo.agora(), hz, False) in ("nadar", "grudar", "camuflar")
    assert h.sortear(0.016, polvo.agora(), dict.fromkeys(hz, 0.0), False) is None       # sem vontade, nada
    h.descansar(polvo.agora(), False)
    assert h.sortear(0.016, polvo.agora() + INTERVALO_HABILIDADE_S - 1, hz, False) is None


@pytest.mark.parametrize("impede", [None, "digitando", "trabalhando", "desligada", "nao tem"])
def test_por_conta_propria_so_quando_nao_atrapalha(polvo, monkeypatch, impede):
    b, h = polvo.b, polvo.h
    monkeypatch.setattr(b, "_motores", lambda: {**dict.fromkeys(b.brain.motor_names, 0.0), "WANDER": 1e6})
    b.brincadeiras.recolher(polvo.agora())
    h.proxima = 0.0
    if impede == "digitando":
        b.keyboard_active = True
    elif impede == "trabalhando":
        b.activity = "PROGRAMMING"
    elif impede == "desligada":
        b.perms["habilidades"] = False
    elif impede == "nao tem":
        h.tem = ()
    assert polvo.rodar(1, lambda: h.ativo) is (impede is None)


def test_pedir_outra_coisa_no_meio_do_nado(polvo):
    b = polvo.b
    polvo.usar("nadar")
    polvo.rodar(4)
    b.menu_brincar("bolhas")
    assert polvo.rodar(9, lambda: b.brincadeiras.ativo) and polvo.h.atual is None and normal(b)


@pytest.mark.parametrize("abre", [0.0, 0.5, 1.0])
def test_nadando_os_tentaculos_esticam_e_cabem_na_janela_em_qualquer_angulo(polvo, abre):
    pet, st = polvo.b.pet, polvo.b.pet_state
    pet.aparencia = aparencia_de(config.load_pet(Paths(), "kraken")["aparencia"])
    st.emotion, st.lean = "observando", 0.0

    def limites():
        tela = pet.grab().toImage()
        pontos = [(x, y) for y in range(tela.height()) for x in range(tela.width()) if tela.pixelColor(x, y).alpha() > 100]
        return [f(p[eixo] for p in pontos) for eixo in (0, 1) for f in (min, max)], tela

    st.nado = (0.0, 0.0)
    parado = limites()[0]
    st.nado = (1.0, abre)
    assert limites()[0][3] > parado[3] + 10
    for graus in (-90, -45, 60, 90, 180):
        st.lean = graus
        (esq, dir_, topo, base), tela = limites()
        assert esq > 0 and topo > 0 and dir_ < tela.width() - 1 and base < tela.height() - 1, graus


def test_parar_a_camuflagem_pelo_menu_conta_o_intervalo(polvo):
    polvo.usar("camuflar")
    polvo.rodar(2)
    polvo.h.proxima = 0.0
    polvo.h.parar(polvo.agora())
    polvo.rodar(0.1)
    assert polvo.h.proxima == pytest.approx(polvo.agora() + INTERVALO_HABILIDADE_S, abs=0.2)


def test_dormindo_na_caixa_ele_nao_sai_nadando(polvo):
    b = polvo.b
    b.menu_brincar("caixa")
    assert polvo.rodar(20, lambda: b.brincadeiras.na_caixa)
    b.sleep.asleep = True
    b.menu_habilidade("nadar")
    polvo.rodar(0.5)
    assert polvo.h.atual is None and b.brincadeiras.na_caixa
