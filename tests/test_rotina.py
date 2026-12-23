"""Rotina: só com permissão, guarda médias por hora, sem datas, e nunca vira cobrança."""
import json
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pytest  # noqa: E402

from pestinha import config  # noqa: E402
from pestinha.ajustes import AUSENCIA_CHEGADA_S, COCHILO_ENERGIA, EVIDENCIA_ROTINA  # noqa: E402
from pestinha.core.homeostasis import Drives  # noqa: E402
from pestinha.core.rotina import Rotina, faixas  # noqa: E402
from pestinha.mind.sleep import SleepController  # noqa: E402
import test_configuracoes  # noqa: E402
import test_convite  # noqa: E402

mundo = test_convite.mundo
janela = test_configuracoes.janela      # fixtures de outros arquivos
SEGUNDA = datetime(2026, 1, 5)


@pytest.fixture
def r(tmp_path):
    return Rotina(tmp_path / "rotina.json", True)


def viver(r, dia, horas, ate=24, desde=0, passo=5):
    """Um dia com o programa aberto de `desde` a `ate` e a pessoa por perto nas `horas`."""
    for m in range(desde * 60, ate * 60):
        q = dia + timedelta(minutes=m)
        for _ in range(60 // passo):
            r.observar(q, passo, q.hour in horas)
    r.observar(dia + timedelta(hours=ate), passo, False)


def as_(hora, dia=0):
    return SEGUNDA + timedelta(days=dia, hours=hora)


def test_aprende_so_depois_de_alguns_dias_e_separa_o_fim_de_semana(r):
    for d in range(EVIDENCIA_ROTINA):
        assert not r.espera_perto(as_(10)) and not r.espera_longe(as_(20))
        viver(r, SEGUNDA + timedelta(days=d), {9, 10, 11})
    assert r.espera_perto(as_(10)) and r.espera_longe(as_(20))
    assert not r.espera_perto(as_(10, 5)) and not r.espera_longe(as_(20, 5))       # sábado: ainda não sabe
    assert r.resumo() == "Ele espera você por perto: dias úteis, das 9h às 12h."


def test_programa_fechado_nao_ensina_nem_computador_suspenso(r):
    for d in range(5):
        viver(r, SEGUNDA + timedelta(days=d), {9}, desde=9, ate=10)
    assert {h for _t, h in r.horas} == {9}
    for d in range(7, 12):
        r.observar(as_(14, d), 5, True)
        r.observar(as_(14.9, d), 3240, True)               # buraco de 54 min
        r.observar(as_(15, d), 5, True)
    assert ("util", 14) not in r.horas


def test_muda_de_ideia_quando_a_rotina_muda(r):
    uteis = [d for d in range(60) if (SEGUNDA + timedelta(days=d)).weekday() < 5]
    for d in uteis[:20]:
        viver(r, SEGUNDA + timedelta(days=d), {9, 10}, desde=8, ate=22, passo=5)
    for d in uteis[20:30]:
        viver(r, SEGUNDA + timedelta(days=d), {19, 20}, desde=8, ate=22, passo=5)
    assert r.espera_perto(as_(19)) and not r.espera_perto(as_(9))


def test_grava_so_medias_e_volta_igual(r):
    for d in range(5):
        viver(r, SEGUNDA + timedelta(days=d), {9})
    r.salvar()
    dados = json.loads(r.arquivo.read_text(encoding="utf-8"))
    assert set(dados) == {"util", "fim"} and dados["util"]["9"] == [1.0, 5] and "2026" not in r.arquivo.read_text()
    assert Rotina(r.arquivo, True).horas == r.horas
    assert Rotina(r.arquivo, False).horas == {}            # desligada, nem lê


@pytest.mark.parametrize("conteudo", ["lixo", "[]", '{"util": 3}', '{"util": {"9": [7, 2], "10": "x", "11": [0.5]}}'])
def test_arquivo_estragado(tmp_path, conteudo):
    (tmp_path / "r.json").write_text(conteudo, encoding="utf-8")
    assert Rotina(tmp_path / "r.json", True).horas == {}


def test_faixas_e_frase_sem_horario_certo(r):
    assert faixas([0, 9, 10, 23]) == ["das 0h às 1h", "das 9h às 11h", "das 23h às 24h"]
    assert "ainda não conhece" in r.resumo()
    for d in range(5):
        viver(r, SEGUNDA + timedelta(days=d), set())
    assert "ainda não achou" in r.resumo()


def test_longe_de_costume_sente_menos_falta_e_cochila():
    prof = config.profile(dict(config.DEFAULT_PERMISSIONS))
    a, b = Drives(), Drives()
    a.update(600, prof, False, 0, 0, True)
    b.update(600, prof, False, 0, 0, True, longe_de_costume=True)
    assert 0 < b.contact < a.contact / 2
    sono = SleepController(SimpleNamespace(current="observando", force=lambda *k: None), b,
                           SimpleNamespace(consolidate=lambda: []), lambda: False)
    corpo = SimpleNamespace(grounded=True, held=False)
    b.energy = COCHILO_ENERGIA - 0.05
    sono.tick(0, corpo, False, 0, None)
    assert not sono.asleep
    sono.tick(0, corpo, False, 0, None, sozinho=True)
    b.energy = 0.7
    sono.tick(0, corpo, False, 0, None, sozinho=True)
    assert sono.asleep                                      # sem ninguém, dorme até encher
    sono.tick(0, corpo, False, 0, None)
    assert not sono.asleep                                  # você voltou: acorda descansado


# ---------------- no app ----------------

def esperar_voce(b, monkeypatch, perto=True):
    monkeypatch.setitem(b.perms, "horarios", True)
    monkeypatch.setattr(b.rotina, "espera_perto", lambda q: perto)
    monkeypatch.setattr(b.rotina, "espera_longe", lambda q: not perto)
    b.behavior.mission, b.fullscreen = None, False
    b.pet.body.grounded, b.pet_state.protest_stage = True, 0


def passar(b, monkeypatch, segundos, ocioso):
    antes = time.time()
    monkeypatch.setattr(time, "time", lambda: antes + segundos)
    b.idle_seconds = ocioso
    b._acompanhar_rotina()


@pytest.mark.parametrize("suspenso", [False, True])
def test_festeja_a_chegada_na_hora_de_costume(mundo, monkeypatch, suspenso):
    b, longe = mundo.b, AUSENCIA_CHEGADA_S + 60
    esperar_voce(b, monkeypatch)
    passar(b, monkeypatch, 1, 0)
    if not suspenso:
        passar(b, monkeypatch, longe, longe)
        assert b.pet.body.grounded
    passar(b, monkeypatch, 1 if not suspenso else longe, 0)
    assert not b.pet.body.grounded and "chegou na hora de costume" in b.motivos.texto


@pytest.mark.parametrize("caso", ["pouco tempo", "outra hora", "desligado", "dormindo", "pausa"])
def test_nao_festeja(mundo, monkeypatch, caso):
    b, longe = mundo.b, AUSENCIA_CHEGADA_S + 60
    esperar_voce(b, monkeypatch, perto=caso != "outra hora")
    if caso == "desligado":
        b.perms["horarios"] = False
    b.sleep.asleep = caso == "dormindo"
    passar(b, monkeypatch, 1, 0)
    if caso == "pausa":
        b.toggle_pause()
        mundo.rodar(0.1)
        b.toggle_pause()
        passar(b, monkeypatch, longe, 0)
    else:
        ausente = AUSENCIA_CHEGADA_S / 2 if caso == "pouco tempo" else longe
        passar(b, monkeypatch, ausente, ausente)
        passar(b, monkeypatch, 1, 0)
    assert b.pet.body.grounded and "costume" not in (b.motivos.texto or "")


def test_vem_desligado_nao_grava_e_desligar_apaga(mundo):
    b = mundo.b
    assert config.DEFAULT_PERMISSIONS["horarios"] is False
    b.sense()
    b.save()
    assert b.rotina._visto == 0 and not b.paths.rotina.exists()
    b.apply_perms({"horarios": True})
    b.rotina.horas["util", 9] = (0.9, 9)
    b.save()
    assert b.paths.rotina.exists()
    b.apply_perms({"horarios": False})
    assert not b.paths.rotina.exists() and b.rotina.horas == {}
    b.save()
    assert not b.paths.rotina.exists()


def test_a_tela_mostra_o_que_ele_sabe(janela):
    assert janela.horarios_resumo.isHidden()
    r = Rotina(janela.paths.rotina, False)
    r.horas = {("util", 9): (0.9, 9)}
    r.salvar()
    janela.boxes["horarios"].setChecked(True)
    assert not janela.horarios_resumo.isHidden() and "das 9h às 10h" in janela.horarios_resumo.text()
    janela.boxes["horarios"].setChecked(False)
    assert janela.horarios_resumo.isHidden()
