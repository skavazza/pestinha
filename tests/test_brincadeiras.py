"""Bolhas, novelo, caixa, esconde-esconde e pega-pega: começam, acabam, não atrapalham, e ele aprende de qual você gosta."""
import os
import random
import re
import sys
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import pytest  # noqa: E402

import test_convite  # noqa: E402
from pestinha import config, plataforma  # noqa: E402
from pestinha.ajustes import ESPERA_CONVITE_S, ESPERA_ESCONDE_S, SEGURA_CURSOR_S  # noqa: E402
from pestinha.core.brincadeiras import NOMES, Preferencias, combina  # noqa: E402
from pestinha.mind.motivos import BRINCADEIRAS, aprendido  # noqa: E402
from pestinha.ui.ui import SettingsDialog  # noqa: E402

mundo = test_convite.mundo
TODAS = list(BRINCADEIRAS)


@pytest.fixture
def jogo(mundo):
    """O app com as brincadeiras ligadas, o pet parado e `pedir`, que é o menu Brincar."""
    b = mundo.b
    b.perms.update(brincadeiras=True, convite=True)
    b.pet_state.emotion = "contente"
    b.behavior.emotion = "contente"
    mundo.c = b.brincadeiras

    def pedir(nome):
        b.behavior.next_roam = mundo.agora() + 1e6      # nada de pulinho sorteado antes de começar
        b.menu_brincar(nome)
        assert mundo.rodar(5, lambda: mundo.c.ativo), nome
        return mundo.c.atual

    mundo.pedir = pedir
    mundo.fase = lambda nome, ate=30: mundo.rodar(ate, lambda: mundo.c.atual is None or mundo.c.atual.fase == nome) \
        and mundo.c.atual is not None
    yield mundo
    mundo.c.recolher(mundo.agora())


@pytest.fixture
def mao(jogo, monkeypatch):
    """O cursor de mentira que o pet pode mover, e o botão do mouse, na mão do teste."""
    import pestinha.app as app_mod
    movidos, botao = [], [False]

    def mover(x, y):
        movidos.append((x, y))
        jogo.cursor[:] = [x, y]

    monkeypatch.setattr(app_mod, "QCursor", SimpleNamespace(setPos=mover))
    monkeypatch.setattr(plataforma, "TEM_SEGURAR_CURSOR", True)
    monkeypatch.setattr(plataforma, "botao_apertado", lambda: botao[0])
    jogo.movidos, jogo.botao = movidos, botao
    return jogo


def no_chao_ao_lado(m, dx=0):
    """Põe o cursor ao alcance do pet."""
    m.cursor[:] = [m.b.pet.body.x + dx, m.b.pet.body.y]


def normal(b):
    st = b.pet_state
    return (st.desvio, st.visivel, st.opacidade, st.enrolado, st.segurando_cursor) == ((0.0, 0.0), None, 1.0, 0.0, False)


# ---------------- todas ----------------

def test_nomes_e_frases_cobrem_as_mesmas_brincadeiras(jogo):
    assert set(jogo.c.jogos) == set(BRINCADEIRAS) == set(NOMES) - {"bola"}


@pytest.mark.parametrize("nome", TODAS)
def test_pedida_no_menu_comeca_acaba_e_deixa_tudo_no_lugar(jogo, nome):
    jogo.cursor[:] = [400, 60]
    jogo.pedir(nome)
    assert not jogo.b.pet.grab().isNull()
    assert jogo.rodar(100, lambda: jogo.c.atual is None), jogo.c.atual.fase
    assert normal(jogo.b) and jogo.b.behavior.mission is None
    jogo.rodar(14)
    assert jogo.c.janelas() == []                       # nenhum brinquedo esquecido na tela
    esquerda, _, direita, _ = jogo.b.bounds()
    assert esquerda <= jogo.b.pet.body.x <= direita


@pytest.mark.parametrize("nome", TODAS)
@pytest.mark.parametrize("motivo", ["foco", "tela_cheia", "protesto", "castigo", "segurar", "permissao"])
def test_para_na_hora_quando_nao_pode(jogo, monkeypatch, nome, motivo):
    b = jogo.b
    jogo.pedir(nome)
    jogo.rodar(2.0)
    if motivo == "foco":
        b.lembretes.iniciar_foco(25, jogo.parede())
    elif motivo == "tela_cheia":
        b.fullscreen = True
    elif motivo == "protesto":
        b.pet_state.protest_stage = 1
    elif motivo == "castigo":
        b.castigo.fuga = "fugindo"
        monkeypatch.setattr(b.castigo, "act", lambda *a, **k: None)
    elif motivo == "segurar":
        b.pet.body.held = True
    else:
        b.perms["brincadeiras"] = False
    jogo.rodar(0.1)
    assert jogo.c.atual is None and normal(b)
    b.pet.body.held = False


@pytest.mark.parametrize("nome", TODAS)
@pytest.mark.parametrize("como", ["toggle_pause", "toggle_hidden", "panic"])
def test_pausar_esconder_e_panico_tiram_tudo_da_tela(jogo, nome, como):
    jogo.pedir(nome)
    jogo.rodar(1.5)
    getattr(jogo.b, como)()
    assert jogo.c.atual is None and jogo.c.janelas() == [] and normal(jogo.b)


def test_lembrete_passa_na_frente(jogo):
    b = jogo.b
    b.lembretes.agenda.adicionar("reunião", jogo.parede() + 1)
    jogo.pedir("esconde")
    assert jogo.fase("escondido")
    b.ver_lembretes()
    jogo.rodar(0.1)
    assert jogo.c.atual is None and normal(b)
    assert any(t.aviso for t in b.mischief.things)


def test_pedido_com_ele_no_notebook_faz_levantar(jogo):
    b = jogo.b
    b.mesa.decisao.at_desk = b.pet_state.at_desk = True
    b.pet_state.protest_stage = 0
    jogo.pedir("bolhas")
    assert not b.mesa.sentado and not b.pet_state.at_desk


def test_o_menu_diz_por_que_nao_da(jogo):
    from PySide6.QtWidgets import QMenu

    def itens():
        menu = QMenu()
        jogo.b._menu_de_brincadeiras(menu)
        jogo.menu = menu
        return [(a.text(), a.isEnabled()) for a in menu.actions()[0].menu().actions()]

    assert itens() == [(NOMES[n], True) for n in TODAS]
    jogo.b.perms["cutucar"] = False                     # as que usam o clique nele ficam apagadas
    assert dict(itens())["Esconde-esconde"] is False and dict(itens())["Novelo de lã"] is True
    jogo.b.lembretes.iniciar_foco(25, jogo.parede())
    assert itens()[0] == ("Agora não: você está em foco", False) and not any(ligado for _t, ligado in itens())


# ---------------- cada uma ----------------

def test_as_bolhas_estouram_nele_e_no_cursor(jogo):
    j = jogo.pedir("bolhas")
    jogo.rodar(2)
    bolha = max(j.bolhas, key=lambda x: x.idade)
    jogo.cursor[:] = [round(v) for v in bolha.centro]
    jogo.rodar(0.07)
    assert bolha.estourou is not None
    jogo.cursor[:] = [5, 5]
    assert jogo.rodar(20, lambda: jogo.c.emocao == "feliz" or jogo.b.emotion.override == "feliz")


def test_o_novelo_enrola_e_clicar_ajuda_sem_contar_como_cutucada(jogo):
    b = jogo.b
    jogo.pedir("novelo")
    assert jogo.fase("enrolado", 45)
    jogo.rodar(1)
    assert b.pet_state.enrolado > 0.9 and len(jogo.c.atual.fio.pontos) > 5
    antes = b.last_poke
    b.on_poke()
    jogo.rodar(0.1)
    assert jogo.c.atual.fase == "solto" and b.pet_state.enrolado == 0 and b.last_poke == antes


def test_na_caixa_ele_espia_e_dorme_se_tiver_sono(jogo):
    b = jogo.b
    b.drives.energy = 1.0
    jogo.pedir("caixa")
    assert jogo.fase("dentro")
    alturas = set()
    jogo.rodar(20, lambda: alturas.add(b.pet_state.desvio[1]))
    assert min(alturas) < -30 and max(alturas) > 0 and not b.asleep
    b.drives.energy = 0.05
    for _ in range(30):
        jogo.rodar(0.1)
        b.think()
    assert b.asleep and jogo.c.na_caixa                  # dormiu lá dentro, sem sair
    jogo.rodar(60)
    assert jogo.c.na_caixa
    b.on_poke()                                          # cutucar acorda, como sempre
    assert not b.asleep


def test_bater_na_caixa_chama_ele(jogo):
    jogo.pedir("caixa")
    assert jogo.fase("dentro")
    jogo.rodar(1)
    jogo.c.atual.caixa.batida.emit()
    jogo.rodar(0.1)
    assert not jogo.b.pet.body.grounded and jogo.c.ativo


def test_esconde_esconde_tres_rodadas(jogo):
    b = jogo.b
    b.platforms = [(77, 150, 600, 250)]
    lugares = []
    jogo.pedir("esconde")
    antes = b.last_poke
    for rodada in range(3):
        assert jogo.fase("escondido"), rodada
        jogo.rodar(1)
        lugares.append(jogo.c.atual.lugar[0])
        assert b.pet_state.visivel is not None and b.pet_state.desvio != (0.0, 0.0)
        assert not b.pet.grab().isNull()
        b.on_poke()
        jogo.rodar(0.1)
        assert jogo.c.atual.rodada == rodada + 1 and normal(b)
    assert jogo.rodar(5, lambda: jogo.c.atual is None) and b.last_poke == antes


def test_ninguem_achou_ele_aparece_sozinho(jogo):
    jogo.pedir("esconde")
    assert jogo.fase("escondido")
    assert jogo.rodar(ESPERA_ESCONDE_S + 4, lambda: jogo.c.atual is None) and normal(jogo.b)


def test_se_a_janela_fecha_ele_e_descoberto(jogo, monkeypatch):
    jogo.b.platforms = [(77, 150, 600, 250)]
    monkeypatch.setattr(random, "choice", lambda opcoes: opcoes[0])
    jogo.pedir("esconde")
    assert jogo.fase("escondido") and jogo.b.pet.body.platform == 77
    jogo.rodar(1)
    jogo.b.platforms = []
    assert jogo.fase("saiu", 1) and normal(jogo.b)


# ---------------- pega-pega e o cursor ----------------

def test_a_permissao_do_cursor_vem_desligada():
    assert config.DEFAULT_PERMISSIONS["segurar_cursor"] is False


def test_sem_a_permissao_o_cursor_nunca_e_movido(mao):
    mao.pedir("pega")
    for _ in range(400):
        no_chao_ao_lado(mao)
        mao.rodar(0.1)
        if mao.c.atual is None:
            break
    assert mao.c.jogos["pega"].pegadas >= 3 and mao.movidos == []


def segurar(m):
    m.b.perms["segurar_cursor"] = True
    m.pedir("pega")
    assert m.rodar(20, lambda: no_chao_ao_lado(m, 40) or m.b.pet_state.segurando_cursor)


def test_com_a_permissao_segura_pouco_tempo_e_poucas_vezes(mao):
    segurar(mao)
    assert mao.rodar(SEGURA_CURSOR_S + 0.2, lambda: not mao.b.pet_state.segurando_cursor) and mao.movidos
    esquerda, topo, direita, fundo = mao.b.bounds()
    for _ in range(600):
        if not mao.b.pet_state.segurando_cursor:
            no_chao_ao_lado(mao)
        mao.rodar(0.1)
        if mao.c.atual is None:
            break
    assert mao.c.jogos["pega"].seguradas == 3
    assert all(esquerda <= x < direita and topo <= y < fundo for x, y in mao.movidos)


@pytest.mark.parametrize("como", ["botao", "puxao", "permissao", "panico", "digitar"])
def test_ele_solta_o_cursor_na_hora(mao, como):
    segurar(mao)
    mao.rodar(0.1)
    assert mao.b.pet_state.segurando_cursor
    if como == "botao":
        mao.botao[0] = True
        mao.rodar(0.04)
    elif como == "puxao":
        for _ in range(4):                              # uns 40 px por quadro, contra ele
            mao.cursor[0] += 40
            mao.rodar(0.04)
    elif como == "permissao":
        mao.b.perms["segurar_cursor"] = False
        mao.rodar(0.04)
    elif como == "panico":
        mao.b.panic()
    else:
        mao.b.keyboard_active = True
        mao.rodar(1.0)
        assert mao.c.atual is None
    assert not mao.b.pet_state.segurando_cursor
    quantos = len(mao.movidos)
    mao.rodar(0.5)
    assert len(mao.movidos) == quantos


def test_com_o_botao_apertado_nem_comeca_a_segurar(mao):
    mao.b.perms["segurar_cursor"] = mao.botao[0] = True
    mao.pedir("pega")
    for _ in range(100):
        no_chao_ao_lado(mao)
        mao.rodar(0.1)
    assert mao.c.jogos["pega"].pegadas and mao.movidos == []


def test_o_cursor_levado_por_ele_nao_e_carinho(mao):
    pet = mao.b.pet
    for segurando in (True, False):
        pet.state.segurando_cursor = segurando
        pet.state.caress_until = 0.0
        for k in range(40):
            pet._track_rub(100 + 30 * (k % 2))
        assert (pet.state.caress_until > 0) is not segurando


def test_ninguem_mais_no_codigo_move_ou_clica_o_cursor():
    codigo = {p: p.read_text(encoding="utf-8") for p in (ROOT / "pestinha").rglob("*.py")}
    assert [p.name for p, t in codigo.items() if "setPos" in t] == ["app.py"]
    assert not [p.name for p, t in codigo.items() if re.search(r"SetCursorPos|mouse_event|SendInput|QCursor\(", t)]


def test_um_clique_parado_nao_parece_teclado(jogo):
    b = jogo.b
    jogo.pedir("pega")
    b.keyboard_active = True                            # é assim que um clique sem mexer o mouse aparece, por 0,3 s
    jogo.rodar(0.3)
    b.keyboard_active = False
    jogo.rodar(0.3)
    assert jogo.c.ativo


# ---------------- quem chama, e o que ele aprende ----------------

def so_esta(m, monkeypatch, nome):
    """Entediado, e com uma brincadeira só para escolher."""
    test_convite.entediar(m.b, monkeypatch)
    m.b.behavior.play.w = {"bola": 0.0, **{n: float(n == nome) for n in TODAS}}
    m.b.behavior.next_roam = m.agora() + 1e6


def test_entediado_chama_e_recusar_ensina_sem_frustrar(jogo, monkeypatch):
    b = jogo.b
    so_esta(jogo, monkeypatch, "esconde")
    b.activity = "BROWSING"
    antes = (b.protest.grievance, b.sad.grievance)
    assert jogo.rodar(3, lambda: jogo.c.ativo)
    assert jogo.c.atual.fase == "convidar"
    jogo.rodar(0.2)
    assert b.pet_state.balao_texto == "Esconde-esconde?"
    assert jogo.rodar(ESPERA_CONVITE_S + 1, lambda: jogo.c.atual is None)
    assert b.preferencias.valores["esconde"][0] < 0 and b.costumes.valores
    assert b.convite.ignorados["BROWSING"] == 1 and (b.protest.grievance, b.sad.grievance) == antes
    assert not jogo.rodar(20, lambda: jogo.c.ativo)      # respeita o intervalo


def test_aceitar_o_convite_e_clicar_nele(jogo, monkeypatch):
    b = jogo.b
    so_esta(jogo, monkeypatch, "pega")
    assert jogo.rodar(3, lambda: jogo.c.ativo)
    b.on_poke()
    jogo.rodar(0.1)
    assert jogo.c.atual.fase == "folego" and b.preferencias.valores["pega"][0] > 0
    assert b.emotion.override == "feliz"


def test_brincar_sozinho_quase_nao_ensina(jogo, monkeypatch):
    jogo.cursor[:] = [400, 60]
    so_esta(jogo, monkeypatch, "caixa")
    assert jogo.rodar(3, lambda: jogo.c.ativo)
    assert jogo.rodar(80, lambda: jogo.c.atual is None)
    assert -0.1 < jogo.b.preferencias.valores["caixa"][0] < 0 and not jogo.b.convite.ignorados


@pytest.mark.parametrize("motivo", ["digitando", "trabalhando", "convite", "brincadeiras"])
def test_nao_comeca_sozinho_quando_atrapalha(jogo, monkeypatch, motivo):
    so_esta(jogo, monkeypatch, "bolhas")
    if motivo == "digitando":
        jogo.b.keyboard_active = True
    elif motivo == "trabalhando":
        jogo.b.activity = "PROGRAMMING"
    else:
        jogo.b.perms[motivo] = False
    assert not jogo.rodar(3, lambda: jogo.c.ativo)


def test_ele_passa_a_escolher_a_que_voce_gosta(tmp_path):
    random.seed(1)
    p = Preferencias(tmp_path / "b.json")
    gostos = dict.fromkeys(NOMES, 1.0)
    for _ in range(12):
        p.aprender("novelo", 1.0)
        p.aprender("pega", -0.5)
    vezes = [p.escolher(gostos) for _ in range(3000)]
    assert vezes.count("novelo") > 1.8 * vezes.count("caixa") > 1.8 * vezes.count("pega") > 0
    assert p.preferida() == "novelo de lã" and p.escolher({"bola": 0.0}) is None
    p.salvar()
    assert Preferencias(tmp_path / "b.json").valores.keys() == p.valores.keys()
    assert "novelo de lã" in aprendido(SimpleNamespace(marcantes=lambda n: []), preferida=p.preferida())


@pytest.mark.parametrize("lixo", [
    "", "[]", "não é json", '{"bola": 3}', '{"bola": ["x", 1]}', '{"bola": [NaN, 2]}', '{"bola": [1, 2, 3]}',
    '{"bola": null, "outra": [1, 1]}', '{"bola": [true, 1]}'])
def test_arquivo_estragado_nao_derruba(tmp_path, lixo):
    arquivo = tmp_path / "b.json"
    arquivo.write_text(lixo, encoding="utf-8")
    p = Preferencias(arquivo)
    assert p.preferida() is None and p.escolher({"bola": 1.0}) == "bola"
    assert all(-1 <= v <= 1 and n >= 1 for v, n in p.valores.values()) and set(p.valores) <= set(NOMES)


def test_gravado_junto_com_o_resto_e_por_pet(jogo):
    jogo.pedir("bolhas")
    jogo.rodar(0.1)
    jogo.b.save()
    assert "bolhas" in jogo.b.pet_paths.brincadeiras.read_text(encoding="utf-8")


def test_a_opcao_do_cursor_depende_das_brincadeiras(jogo, monkeypatch):
    monkeypatch.setattr(plataforma, "TEM_SEGURAR_CURSOR", True)
    d = SettingsDialog(dict(config.DEFAULT_PERMISSIONS), jogo.b.paths, first_run=False)
    assert d.boxes["segurar_cursor"].isEnabled() and not d.boxes["segurar_cursor"].isChecked()
    d.boxes["brincadeiras"].click()
    assert not d.boxes["segurar_cursor"].isEnabled()
    d.close()


@pytest.mark.parametrize("nome,playful,curious,energia", [
    ("caixa", 1.5, 9.0, 0.2), ("pega", 10.0, 4.0, 0.9), ("novelo", 1.0, 24.0, 0.9)])
def test_o_estado_dele_puxa_a_brincadeira_que_combina(tmp_path, nome, playful, curious, energia):
    random.seed(2)
    p, gostos = Preferencias(tmp_path / "b.json"), dict.fromkeys(NOMES, 1.0)
    calmo = combina({"PLAYFUL": 2.0, "CURIOUS": 9.0}, 0.9)
    assert set(calmo.values()) == {1.0}                  # sem nada de especial, não muda o sorteio
    estado = combina({"PLAYFUL": playful, "CURIOUS": curious}, energia)
    assert estado[nome] == pytest.approx(3.0) and all(v > 0 for v in estado.values())
    vezes = [p.escolher(gostos, estado) for _ in range(3000)]
    assert max(NOMES, key=vezes.count) == nome and set(vezes) == set(NOMES)


def test_cansado_ele_escolhe_a_caixa_e_conta_o_motivo(jogo, monkeypatch):
    b = jogo.b
    test_convite.entediar(b, monkeypatch)
    b.drives.energy = 0.3
    vistos = []
    monkeypatch.setattr(b.preferencias, "escolher", lambda gostos, estado: vistos.append((gostos, estado)) or "caixa")
    b.behavior.next_roam = jogo.agora() + 1e6
    assert jogo.rodar(3, lambda: jogo.c.ativo)
    gostos, estado = vistos[0]
    assert set(gostos) == set(NOMES) and estado["caixa"] > 2 and estado["pega"] < estado["novelo"]
    assert "estava com sono" in b.motivos.texto


# ---------------- pelo menu, no meio do caminho ----------------

def test_depois_de_levantar_a_pedido_ele_senta_onde_esta(jogo):
    b = jogo.b
    b.perms["convite"] = False

    def sentar():
        b.mesa.decisao.at_desk, b.mesa.decisao.left_at = False, -1e9
        b.mesa.tick(jogo.agora(), b.brain.pool_rates(), 50.0, True, b.behavior.play)
        b.pet_state.at_desk = True
        jogo.rodar(0.2)

    sentar()
    antigo = b.pet.body.x
    jogo.pedir("bolhas")
    b.brincadeiras.recolher(jogo.agora())
    b.pet.body.x = antigo + (250 if antigo < 400 else -250)
    b.pet.body.vx = 0.0
    agora = b.pet.body.x
    sentar()
    assert b.mesa.sentado and abs(b.pet.body.x - agora) < 20


@pytest.mark.parametrize("como", ["parar", "pausar"])
def test_parar_tambem_da_descanso_antes_da_proxima(jogo, como):
    b = jogo.b
    b.brincadeiras.comecar("bolhas", jogo.agora(), b._cena(b.bounds(), tuple(jogo.cursor)), "IDLE")
    jogo.rodar(1)
    b.convite.terminou = -1e9
    if como == "parar":
        b.brincadeiras.recolher(jogo.agora())
    else:
        b.toggle_pause()
        b.toggle_pause()
    jogo.rodar(0.1)
    assert b.convite.terminou == pytest.approx(jogo.agora(), abs=0.2)


def test_dormindo_na_caixa_o_menu_diz_e_deixa_parar(jogo):
    from PySide6.QtWidgets import QMenu
    b = jogo.b
    jogo.pedir("caixa")
    assert jogo.fase("dentro")
    b.sleep.asleep = True
    b.menu_brincar("bolhas")                            # nem por engano ele sai da caixa dormindo
    jogo.rodar(0.5)
    assert b.asleep and jogo.c.na_caixa
    menu = QMenu()
    b._menu_de_brincadeiras(menu)
    itens = [(a.text(), a.isEnabled()) for a in menu.actions()[0].menu().actions()]
    assert itens[:2] == [("Agora não: está dormindo", False), ("Parar a brincadeira", True)]
    assert not any(ligado for _t, ligado in itens[2:])


@pytest.mark.parametrize("nome", TODAS)
def test_pedir_para_dormir_acaba_com_a_brincadeira_menos_a_caixa(jogo, nome):
    b = jogo.b
    jogo.pedir(nome)
    jogo.rodar(0.5)
    b.menu_sleep()
    jogo.rodar(0.1)
    assert jogo.c.ativo == (nome == "caixa")


def test_com_tudo_em_zero_ele_nao_chama(jogo):
    b = jogo.b
    jogo.cursor[:] = [400, 60]
    assert b._pode_chamar(jogo.agora(), b.bounds(), tuple(jogo.cursor))
    b.ball.hide()
    b.behavior.play.w = dict.fromkeys(NOMES, 0.0)
    assert not b._pode_chamar(jogo.agora(), b.bounds(), tuple(jogo.cursor))
