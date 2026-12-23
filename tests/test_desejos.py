"""Desejos: nascem do que ele precisa, duram, se realizam sozinhos ou com você, e somem sem frustrar."""
import os
import random
import sys
from collections import Counter
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import pytest  # noqa: E402

import test_convite  # noqa: E402
from pestinha import config  # noqa: E402
from pestinha.ajustes import (CAFE_S, DESEJO_CRESCE_S, DESEJO_DURA_S, DESEJO_INTERVALO_S, DESEJO_PRIMEIRO_S,  # noqa: E402
                              FOME_S, SACIEDADE_S)
from pestinha.body.desenho_desejos import TEMAS  # noqa: E402
from pestinha.core.desejos import NOMES, SOSSEGO, Desejos, necessidades  # noqa: E402
from pestinha.mind import motivos  # noqa: E402
from pestinha.paths import Paths  # noqa: E402

mundo = test_convite.mundo
NORMAL = dict(energia=0.9, tedio=0.0, carencia=0.0, fome=0.1, humor=0.0, rates={"CALM": 2.0, "CURIOUS": 8.0},
              trabalhando=False, presente=True)


@pytest.fixture
def d(tmp_path):
    return Desejos(tmp_path / "desejos.json")


@pytest.fixture
def pet(mundo):
    """O app com os desejos ligados e o pet parado; `oferecer` é o menu Sossego."""
    b = mundo.b
    b.perms["desejos"] = True
    b.pet_state.emotion = b.behavior.emotion = "contente"
    mundo.s = b.sossego

    def oferecer(nome):
        b.behavior.next_roam = mundo.agora() + 1e6
        b.menu_sossego(nome)
        assert mundo.rodar(5, lambda: mundo.s.ativo), nome
        return mundo.s.atual

    def querer(nome):
        b.desejos.nome, b.desejos.porque, b.desejos.idade = nome, "teste", DESEJO_CRESCE_S

    mundo.oferecer, mundo.querer = oferecer, querer
    yield mundo
    mundo.s.recolher(mundo.agora())


def normal(b):
    st = b.pet_state
    return st.desvio == (0.0, 0.0) and st.lanche is None and st.visivel is None and st.opacidade == 1.0


# ---------------- a conta ----------------

def test_nomes_temas_e_frases_se_cobrem():
    assert set(necessidades(**NORMAL)) == set(NOMES) == set(TEMAS) | {"carinho", "bola"}
    assert set(SOSSEGO) == set(motivos.SOSSEGO) < set(NOMES)


@pytest.mark.parametrize("muda, desejo", [
    (dict(fome=1.0), "biscoito"), (dict(energia=0.2), "poltrona"), (dict(carencia=1.0), "carinho"),
    (dict(trabalhando=True), "cafe"), (dict(humor=-0.9), "refletir"), (dict(rates={"CALM": 0.0, "CURIOUS": 25.0}), "observar"),
    (dict(tedio=1.0), "novelo")])
def test_a_necessidade_puxa_o_desejo_certo(muda, desejo):
    antes, depois = necessidades(**NORMAL), necessidades(**{**NORMAL, **muda})
    assert depois[desejo][0] > antes[desejo][0] + 0.1


def test_com_voce_longe_nao_quer_carinho_nem_observar():
    longe = necessidades(**{**NORMAL, "carencia": 1.0, "presente": False})
    assert longe["carinho"][0] == longe["observar"][0] == 0


def test_nasce_cresce_e_e_esquecido_sem_consequencia(d):
    d.tick(DESEJO_PRIMEIRO_S - 1, True)
    assert not d.pode_nascer
    d.tick(2, True)
    assert d.pode_nascer and d.nascer({"cafe": (1.0, "sim")}) == "cafe" and d.porque == "sim"
    fraco = d.forca
    d.tick(DESEJO_CRESCE_S, True)
    assert fraco < 0.4 and d.forca == 1.0
    d.tick(DESEJO_DURA_S, False)
    assert d.nome == "cafe"                                  # dormindo, espera
    d.tick(DESEJO_DURA_S, True)
    assert d.nome is None and d.valores == {} and d.saciado == {} and not d.pode_nascer


def test_realizar_ensina_sacia_e_mata_a_fome(d):
    d.fome = 0.9
    d.nascer({"biscoito": (1.0, "")})
    assert not d.realizar("cafe") and d.nome == "biscoito" and "cafe" not in d.valores
    assert d.realizar("biscoito") and d.fome == 0 and d.valores["biscoito"] > 0 and d.nome is None
    assert d.nascer({"biscoito": (1.0, "")}) is None          # acabou de comer
    d.tick(SACIEDADE_S + 1, True)
    assert d.nascer({"biscoito": (1.0, "")}) == "biscoito"
    d.tick(FOME_S * 2, False)
    assert 0 < d.fome <= 1


def test_o_jeito_do_personagem_pesa_e_zero_desliga(tmp_path):
    random.seed(3)
    d = Desejos(tmp_path / "x.json", {"cafe": 4.0, "refletir": 0.0})
    vezes = Counter()
    for _ in range(300):
        vezes[d.nascer({"cafe": (1.0, ""), "poltrona": (1.0, ""), "refletir": (1.0, "")})] += 1
        d.esquecer()
    assert vezes["refletir"] == 0 and vezes["cafe"] > 2 * vezes["poltrona"] > 0


def test_salva_e_le_de_volta(d):
    d.nascer({"cafe": (1.0, "motivo")})
    d.tick(100, True)
    d.valores["poltrona"], d.saciado["bola"] = 0.5, 0.25
    d.salvar()
    outro = Desejos(d.arquivo)
    assert (outro.nome, outro.porque, outro.idade) == ("cafe", "motivo", 100)
    assert outro.valores == {"poltrona": 0.5} and outro.saciado["bola"] == pytest.approx(0.25, abs=0.01)
    assert outro.fome == pytest.approx(d.fome, abs=0.001)


@pytest.mark.parametrize("lixo", ["", "[]", "null", "{", '{"fome": "x", "valores": [1], "saciado": 3, "quer": 5}',
                                  '{"fome": NaN, "valores": {"cafe": 9, "xx": 1, "bola": null}, "quer": "xx", "porque": ""}',
                                  '{"quer": "cafe", "porque": "a", "idade": "ontem"}', '{"quer": ["cafe"], "porque": "a"}'])
def test_arquivo_estragado_nao_atrapalha(tmp_path, lixo):
    arquivo = tmp_path / "desejos.json"
    arquivo.write_text(lixo, encoding="utf-8")
    d = Desejos(arquivo)
    assert 0 <= d.fome <= 1 and d.valores == {} and d.nome is None


def test_os_personagens_tem_o_seu_jeito_e_o_campo_e_validado(tmp_path):
    for pet_id in ("kraken", "bryan", "jorge"):
        assert config.load_pet(Paths(), pet_id)["desejos"]
    valido = config._pet_valido({"desejos": {"cafe": 2, "xx": 1, "bola": -1, "poltrona": "a"}})
    assert valido["desejos"] == {"cafe": 2.0} and "desejos" not in config._pet_valido({"desejos": [1]})


# ---------------- as cenas ----------------

@pytest.mark.parametrize("nome", list(SOSSEGO))
def test_oferecido_no_menu_comeca_acaba_e_deixa_tudo_no_lugar(pet, nome):
    pet.oferecer(nome)
    cursor = list(pet.cursor)
    pet.rodar(6)
    assert not pet.b.pet.grab().isNull() and all(not w.grab().isNull() for w in pet.s.janelas())
    assert pet.rodar(180, lambda: pet.s.atual is None)
    assert normal(pet.b) and pet.b.behavior.mission is None and pet.cursor == cursor
    assert pet.b.desejos.saciado[nome] == 1.0                # levou até o fim
    pet.rodar(3)
    assert pet.s.janelas() == []


def test_sentado_ele_sobe_no_assento_e_o_cafe_acaba(pet):
    pet.oferecer("cafe")
    assert pet.rodar(20, lambda: pet.s.atual.fase == "dentro")
    pet.rodar(CAFE_S / 2)
    st = pet.b.pet_state
    assert st.desvio[1] < -20 and st.lanche[0] == "cafe" and 0.4 < st.lanche[1] < 0.6
    energia = pet.b.drives.energy = 0.5
    pet.rodar(CAFE_S, lambda: pet.s.atual is None)
    assert pet.b.drives.energy > energia


def test_na_poltrona_ele_cochila_e_nao_e_expulso(pet):
    b = pet.b
    pet.oferecer("poltrona")
    assert pet.rodar(20, lambda: pet.s.pode_dormir)
    b.drives.energy = 0.05
    b.think()
    assert b.asleep
    pet.rodar(120)
    assert b.asleep and pet.s.pode_dormir
    b.sleep.wake(startled=False)
    assert pet.rodar(20, lambda: pet.s.atual is None) and normal(b)


@pytest.mark.parametrize("nome", list(SOSSEGO))
@pytest.mark.parametrize("motivo", ["foco", "tela_cheia", "protesto", "segurar", "permissao", "pausa", "panico"])
def test_para_na_hora_quando_nao_pode(pet, nome, motivo):
    b = pet.b
    pet.oferecer(nome)
    pet.rodar(5)
    {"foco": lambda: b.lembretes.iniciar_foco(25, pet.parede()), "tela_cheia": lambda: setattr(b, "fullscreen", True),
     "protesto": lambda: setattr(b.pet_state, "protest_stage", 1), "segurar": lambda: setattr(b.pet.body, "held", True),
     "permissao": lambda: b.perms.update(desejos=False), "pausa": b.toggle_pause, "panico": b.panic}[motivo]()
    pet.rodar(0.1)
    assert pet.s.atual is None and normal(b)
    if motivo in ("pausa", "panico"):
        assert pet.s.janelas() == []
    b.pet.body.held = False


def test_pedir_outra_coisa_troca_sem_deixar_nada_para_tras(pet):
    b = pet.b
    b.perms["brincadeiras"] = True
    pet.oferecer("cafe")
    pet.rodar(12)
    b.menu_brincar("bolhas")
    assert pet.rodar(5, lambda: b.brincadeiras.ativo) and pet.s.atual is None and b.pet_state.lanche is None
    b.menu_sossego("poltrona")
    assert pet.rodar(5, lambda: pet.s.ativo)
    pet.rodar(0.1)
    assert b.brincadeiras.atual is None and pet.s.ativo
    pet.oferecer("observar")                                 # de uma poltrona para outra: ela continua na tela
    pet.rodar(3)
    assert len(pet.s.janelas()) == 1


def test_observar_so_olha_para_o_cursor(pet, monkeypatch):
    pet.oferecer("observar")
    assert pet.rodar(20, lambda: pet.s.atual.fase == "dentro")
    olhou = []
    monkeypatch.setattr(pet.b.behavior, "look_at", lambda x, y, now: olhou.append((x, y)))
    pet.cursor[:] = [321, 123]
    pet.rodar(1)
    assert set(olhou) == {(321, 123)}


# ---------------- no app ----------------

def test_o_desejo_forte_se_realiza_sozinho_e_deixa_ele_feliz(pet):
    b = pet.b
    pet.querer("biscoito")
    antes = b.humor.valor
    assert pet.rodar(1500, lambda: b.desejos.nome is None)
    b.think()
    assert b.humor.valor > antes and b.emotion.current == "feliz" and b.desejos.fome < 0.001
    assert "biscoito" in b.motivos.texto


@pytest.mark.parametrize("onde", ["notebook", "dormindo", "missao", "foco"])
def test_nao_comeca_sozinho_em_hora_ruim(pet, monkeypatch, onde):
    b = pet.b
    monkeypatch.setattr(b.desejos, "resolveu", lambda dt: True)
    pet.querer("cafe")
    if onde == "notebook":
        b.pet_state.at_desk = True
        monkeypatch.setattr(b.mesa, "pin", lambda *a: None)
    elif onde == "dormindo":
        b.sleep.asleep = True
    elif onde == "missao":
        b.behavior.mission = ("cross", 700, pet.agora() + 100)
    else:
        b.lembretes.iniciar_foco(25, pet.parede())
    pet.rodar(0.5)
    assert pet.s.atual is None


def test_nasce_aparece_na_nuvem_e_no_monitor(pet, monkeypatch):
    b = pet.b
    b.desejos.espera = 0.0
    b.think()
    nome = b.desejos.nome
    assert nome in NOMES and b.pet_state.pensamento == nome and b.pet_state.pensamento_ate > pet.agora()
    assert not b.pet.grab().isNull()
    assert NOMES[nome] in motivos.querendo(b.desejos)
    monitor, escrito = b.floats.window("neural"), []
    escrever = monitor._texto
    monkeypatch.setattr(monitor, "_texto", lambda p, area, texto, *a, **k: (escrito.append(texto), escrever(p, area, texto, *a, **k)))
    monkeypatch.setattr("pestinha.ui.monitor.time.monotonic", lambda: 160000.0)      # a vez do desejo na linha de baixo
    monitor.grab()
    assert motivos.querendo(b.desejos) in escrito


def test_o_menu_conta_o_que_ele_quer_e_oferece(pet, monkeypatch):
    import pestinha.controle.interacao as inter
    textos = []

    class Menu(inter.QMenu):
        def exec(self, *_a):
            textos.extend(a.text() for a in self.actions())
            textos.extend(a.text() for m in self.actions() if m.menu() for a in m.menu().actions())

    monkeypatch.setattr(inter, "QMenu", Menu)
    pet.querer("cafe")
    pet.b.show_pet_menu(None)
    assert textos[0].endswith("quer um cafezinho") and set(SOSSEGO.values()) <= set(textos)


def test_so_quer_o_que_esta_ligado_e_o_que_sabe_fazer(pet):
    b = pet.b
    b.perms.update(brincadeiras=False, bolinha=False, carinho=False, gosto_musical=False)
    b.habilidades.tem = ()
    assert set(b._opcoes_de_desejo()) == set(SOSSEGO)
    b.perms.update(brincadeiras=True, cutucar=False)
    assert "novelo" in b._opcoes_de_desejo() and "esconde" not in b._opcoes_de_desejo()


def test_carinho_realiza_e_a_brincadeira_desejada_e_a_escolhida(pet, monkeypatch):
    b = pet.b
    pet.querer("carinho")
    b.pet_state.mark_caress(pet.agora())
    b.think()
    assert b.desejos.nome is None and b.desejos.valores["carinho"] > 0
    pet.querer("caixa")
    monkeypatch.setattr(b, "_brincadeiras_possiveis", lambda *a: {"caixa": 0.01, "bolhas": 99.0})
    assert b._escolher_brincadeira(pet.agora(), b.bounds(), (0, 0)) == "caixa"


def test_nao_conseguir_nunca_frustra(pet):
    b = pet.b
    antes = (b.protest.grievance, b.sad.grievance, b.humor.valor)
    pet.querer("carinho")
    b.desejos.tick(DESEJO_DURA_S, True)
    assert b.desejos.nome is None and (b.protest.grievance, b.sad.grievance, b.humor.valor) == antes
    assert b.desejos.espera == DESEJO_INTERVALO_S


def test_desligado_nada_acontece(pet):
    b = pet.b
    b.perms["desejos"] = False
    b.desejos.espera = 0.0
    fome = b.desejos.fome
    b.think()
    assert b.desejos.nome is None and b.desejos.fome == fome


@pytest.mark.parametrize("tema", list(TEMAS) + ["carinho", "bola", "brincadeira", "dispensa", "castigo"])
def test_todo_tema_desenha(pet, tema):
    vazio = pet.b.pet.grab().toImage()
    pet.b.pet_state.pensamento, pet.b.pet_state.pensamento_ate = tema, pet.agora() + 5
    assert pet.b.pet.grab().toImage() != vazio
