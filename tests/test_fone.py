"""Fone de ouvido: quando há música, quando não há, o que ele mostra e o que nunca faz sem permissão."""
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import pytest  # noqa: E402

import test_convite  # noqa: E402
from pestinha import config, plataforma  # noqa: E402
from pestinha.ajustes import DANCA_S, DESCANSO_DANCA_S, MUSICA_DESLIGA_S, MUSICA_LIGA_S, NOTINHA_CADA_S, NOTINHA_DURA_S  # noqa: E402
from pestinha.body.danca import PARADO, olhos_fechados, passo  # noqa: E402
from pestinha.core.musica import CANSADO, ESTILOS, JEITOS, jeito_de_ouvir  # noqa: E402
from pestinha.mind.motivos import OUVINDO  # noqa: E402
from pestinha.sense import som  # noqa: E402
from pestinha.sense.senses import ComputerSenses  # noqa: E402
from pestinha.ui.ui import SettingsDialog  # noqa: E402

mundo = test_convite.mundo


@pytest.fixture
def musica(mundo, monkeypatch):
    """O app com a permissão ligada; `soando` é a lista de programas com som."""
    mundo.soando, mundo.leituras = [], []

    def ler(minimo=0.0):
        mundo.leituras.append(minimo)
        return [(nome, 0.3) for nome in mundo.soando]

    monkeypatch.setattr(plataforma, "TEM_SOM", True)
    monkeypatch.setattr(plataforma, "programas_com_som", ler)
    b = mundo.b
    b.perms.update(fone=True, convite=False, habilidades=False)
    b.behavior.next_roam = 1e12

    def passar(segundos):
        for _ in range(int(segundos * 2)):
            mundo.rodar(0.5)
            b.sense()
            b.think()

    mundo.passar = passar
    return mundo


def seguir(m, som, de, ate):
    """Leituras de meio em meio segundo; devolve a última resposta."""
    return [m.ver(som, de + i / 2) for i in range(int((ate - de) * 2) + 1)][-1]


def test_a_musica_precisa_firmar_e_a_pausa_entre_faixas_nao_conta():
    m = som.Musica()
    assert not seguir(m, True, 0, 1) and not seguir(m, False, 1.5, 6)       # um aviso sonoro
    assert not seguir(m, True, 7, 7 + MUSICA_LIGA_S - 0.5) and m.ver(True, 7 + MUSICA_LIGA_S)
    fim = 7 + MUSICA_LIGA_S
    assert seguir(m, False, fim + 0.5, fim + MUSICA_DESLIGA_S - 0.5) and m.ver(True, fim + MUSICA_DESLIGA_S)
    assert not seguir(m, False, fim + MUSICA_DESLIGA_S + 0.5, fim + 2 * MUSICA_DESLIGA_S)
    assert seguir(m, True, 100, 100 + MUSICA_LIGA_S)
    m.parar()
    assert not m.ver(True, 101 + MUSICA_LIGA_S)


def test_avisos_repetidos_nunca_viram_musica():
    m = som.Musica()
    assert not any(m.ver(t % 5 == 0, t) for t in range(120))


def test_so_programa_de_musica_vale_e_o_navegador_e_opcao(monkeypatch):
    soando = []
    monkeypatch.setattr(plataforma, "programas_com_som", lambda minimo=0.0: [(n, 0.5) for n in soando])
    assert not som.tocando(True)
    for nome, sem, com in (("spotify.exe", True, True), ("chrome.exe", False, True), ("discord.exe", False, False),
                           ("valorant.exe", False, False)):
        soando[:] = [nome]
        assert (som.tocando(), som.tocando(navegador=True)) == (sem, com), nome


def test_vem_desligado_e_sem_permissao_nada_e_lido(musica):
    assert config.DEFAULT_PERMISSIONS["fone"] is False and config.DEFAULT_PERMISSIONS["fone_navegador"] is False
    musica.b.perms["fone"] = False
    musica.soando[:] = ["spotify.exe"]
    musica.passar(8)
    assert musica.leituras == [] and not musica.b.pet_state.ouvindo and musica.b.pet_state.fone == 0


def test_poe_o_fone_balanca_e_tira_quando_a_musica_para(musica):
    st = musica.b.pet_state
    musica.soando[:] = ["spotify.exe"]
    musica.passar(10)
    assert st.ouvindo and st.fone == 1 and st.embalo > 0.5
    assert musica.b.intensities["SOUND"] > 0.5                      # com outro programa na frente
    musica.soando.clear()
    musica.passar(MUSICA_DESLIGA_S + 4)
    assert not st.ouvindo and st.fone == 0 and st.embalo == 0


def test_desligar_a_permissao_tira_o_fone_na_hora(musica):
    musica.soando[:] = ["spotify.exe"]
    musica.passar(8)
    musica.b.apply_perms({"fone": False})
    musica.passar(3)
    assert not musica.b.pet_state.ouvindo and musica.b.pet_state.fone == 0


def test_com_voce_trabalhando_fica_so_o_fone(musica, monkeypatch):
    import pestinha.app as app_mod
    st = musica.b.pet_state
    monkeypatch.setattr(app_mod.senses, "get_active_app", lambda: "code.exe")
    musica.soando[:] = ["spotify.exe"]
    musica.passar(10)
    assert st.fone == 1 and st.embalo == 0


@pytest.mark.parametrize("situacao", ["digitando", "bravo", "protesto", "arrastado", "dormindo"])
def test_quando_ele_nao_balanca(musica, monkeypatch, situacao):
    b = musica.b
    b.sense()
    assert b._pode_curtir()
    if situacao == "digitando":
        b.senses.typing = 0.9
    elif situacao == "bravo":
        b.pet_state.emotion = "bravo"
    elif situacao == "protesto":
        b.pet_state.protest_stage = 2
    elif situacao == "arrastado":
        b.pet.body.held = True
    else:
        b.sleep.asleep = True
    assert not b._pode_curtir()


def test_o_canal_de_musica_sobe_junto_com_o_do_trabalho(monkeypatch):
    s = ComputerSenses()
    agora = s.last
    monkeypatch.setattr("time.monotonic", lambda: agora)
    for _ in range(100):
        agora += 0.1
        sentidos = s.update("PROGRAMMING", 1.0, {}, musica=True)
    assert sentidos["SOUND"] > 0.9 and sentidos["WORK"] > 0.9


@pytest.mark.parametrize("pet", ["kraken", "bryan", "jorge"])
def test_o_fone_e_as_notinhas_aparecem_no_desenho_de_cada_um(musica, monkeypatch, pet):
    from pestinha.body.desenho_rosto import aparencia_de
    from pestinha.paths import Paths
    janela, st = musica.b.pet, musica.b.pet_state
    janela.aparencia = aparencia_de(config.load_pet(Paths(), pet).get("aparencia"))
    agora = NOTINHA_CADA_S * 100 + NOTINHA_DURA_S / 3
    monkeypatch.setattr("time.monotonic", lambda: agora)

    def foto(fone, embalo):
        st.fone, st.embalo = fone, embalo
        return janela.grab().toImage()

    sem, com, notas = foto(0, 0), foto(1, 0), foto(1, 1)
    assert sem != com and com != notas


def test_cada_estilo_tem_um_jeito_so():
    todos = [e for estilos in JEITOS.values() for e in estilos]
    assert len(todos) == len(set(todos)) and set(todos) == set(ESTILOS) - {"outro"} and set(OUVINDO) == set(JEITOS)
    assert [jeito_de_ouvir(e, 0.2, 0.9, 0) for e in ("eletronica", "forro", "metal", "classica", "outro", None)] == [
        "dancar", "gingar", "agitar", "relaxar", "curtir", "curtir"]


def test_cansado_relaxa_do_que_nao_gosta_so_curte_e_descansa_entre_dancas():
    assert jeito_de_ouvir("funk", 1.0, CANSADO - 0.01, 0) == "relaxar"
    assert jeito_de_ouvir("funk", -0.1, 0.9, 0) == "curtir"
    assert jeito_de_ouvir("funk", 1.0, 0.9, DANCA_S + 1) == "curtir" != jeito_de_ouvir("funk", 1.0, 0.9, DANCA_S + DESCANSO_DANCA_S)
    assert jeito_de_ouvir("jazz", 0.0, 0.9, DANCA_S + 1) == "relaxar"


@pytest.mark.parametrize("jeito", ["curtir", *JEITOS])
def test_o_movimento_cabe_na_janela_e_comeca_do_parado(jeito):
    instantes = [i / 20 for i in range(400)]
    assert all(passo(jeito, 0, t) == PARADO for t in instantes)
    passos = [passo(jeito, 1.0, t, animo=1.0) for t in instantes]
    assert all(abs(x) <= 15 and abs(y) <= 15 and abs(g) <= 10 and 0.8 <= a <= 1 for x, y, g, a in passos)
    assert len(set(passos)) > 50
    quase = [passo(jeito, 0.01, t, animo=1.0) for t in instantes]
    assert all(abs(x) < 0.5 and abs(y) < 0.5 and abs(g) < 0.5 and a > 0.99 for x, y, g, a in quase)
    assert any(olhos_fechados(jeito, 1.0, t) for t in instantes) is (jeito == "relaxar")


def test_no_app_o_estilo_vira_danca_e_so_troca_de_jeito_parado(musica, monkeypatch):
    b, st = musica.b, musica.b.pet_state
    tocando = [("Spotify.exe", "Alok", "a")]
    monkeypatch.setattr(plataforma, "midia_tocando", lambda: [
        dict(programa=p, artista=a, titulo=t, generos=[]) for p, a, t in tocando])
    monkeypatch.setattr("pestinha.app.jeito_de_ouvir", lambda e, a, en, now: jeito_de_ouvir(e, a, en, 0))
    b.gosto_musical.conhecidos = {"alok": "eletronica"}      # a pasta do teste não tem a lista
    b.perms["gosto_musical"] = True
    b.drives.energy = 0.9
    musica.soando[:] = ["spotify.exe"]
    musica.passar(16)
    assert st.jeito == "dancar" and st.embalo > 0.5
    b.drives.energy = 0.1
    b._escolher_jeito(musica.agora(), "eletronica")
    assert st.jeito_pedido == "relaxar" and st.jeito == "dancar"
    embalos = []
    while st.jeito == "dancar":
        musica.rodar(1 / 30)
        embalos.append(st.embalo)
    assert min(embalos) < 0.05 and st.jeito == "relaxar"
    st.at_desk = True
    b._escolher_jeito(musica.agora(), "eletronica")
    assert st.jeito_pedido == "curtir"


def test_a_tela_so_oferece_onde_funciona(mundo, monkeypatch):
    b = mundo.b
    for tem in (True, False):
        monkeypatch.setattr(plataforma, "TEM_SOM", tem)
        d = SettingsDialog(dict(config.DEFAULT_PERMISSIONS), b.paths, first_run=False)
        assert d.boxes["fone"].isEnabled() is tem and not d.boxes["fone_navegador"].isEnabled()
    monkeypatch.setattr(plataforma, "TEM_SOM", True)
    d = SettingsDialog(dict(config.DEFAULT_PERMISSIONS), b.paths, first_run=False)
    d._set("fone", True)
    assert d.boxes["fone_navegador"].isEnabled() and d.boxes["gosto_musical"].isEnabled()
    assert d.musica_resumo.isHidden()
    d._set("gosto_musical", True)
    assert not d.musica_resumo.isHidden() and "Ainda não dá" in d.musica_resumo.text()


@pytest.mark.skipif(sys.platform != "win32", reason="só no Windows")
def test_leitura_real_do_windows_nao_falha():
    achados = plataforma.programas_com_som()                        # pode ser vazia: servidor sem saída de som
    assert all(isinstance(nome, str) and nome == nome.lower() and 0 <= volume <= 1.5 for nome, volume in achados)
