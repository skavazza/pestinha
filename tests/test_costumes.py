"""Costumes: ele aprende em que situação vale a pena chamar, aprontar ou sentar, devagar e sem nunca desistir de vez."""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pytest  # noqa: E402

from pestinha.ajustes import (ESPERA_CONVITE_S, EVIDENCIA_COSTUME, INTERVALO_CONVITE_S,  # noqa: E402
                              SENTADO_EM_PAZ_S)
from pestinha.core.costumes import HABITOS, SITUACOES, Costumes  # noqa: E402
from pestinha.mind import mischief_ctl  # noqa: E402
from pestinha.mind.motivos import HABITOS as FRASES_HABITO, SITUACOES as FRASES_SITUACAO, aprendido  # noqa: E402
import test_convite  # noqa: E402
import test_monitor  # noqa: E402

mundo = test_convite.mundo
monitor = test_monitor.monitor          # fixtures de outros arquivos


def test_uma_recusa_nao_muda_nada_e_varias_mudam_so_aquela_situacao(tmp_path):
    c = Costumes(tmp_path / "c.json")
    for _ in range(EVIDENCIA_COSTUME - 1):
        c.aprender("convite", "BROWSING", -0.6)
    assert c.ganho("convite", "BROWSING") == 1.0 and aprendido(c) is None
    c.aprender("convite", "BROWSING", -0.6)
    assert c.ganho("convite", "BROWSING") < 0.9
    assert c.ganho("convite", "MUSIC") == c.ganho("travessura", "BROWSING") == 1.0


@pytest.mark.parametrize("habito", HABITOS)
def test_ganho_tem_limites_e_ele_muda_de_ideia(tmp_path, habito):
    c = Costumes(tmp_path / "c.json")
    minimo, maximo = HABITOS[habito]
    for _ in range(500):
        c.aprender(habito, "MUSIC", -1.0)
    assert minimo > 0 and c.ganho(habito, "MUSIC") == pytest.approx(minimo)
    for _ in range(8):
        c.aprender(habito, "MUSIC", 1.0)
    assert c.ganho(habito, "MUSIC") > 1.0
    for _ in range(500):
        c.aprender(habito, "MUSIC", 5.0)
    assert c.ganho(habito, "MUSIC") == pytest.approx(maximo)


def test_ausente_nao_ensina(tmp_path):
    c = Costumes(tmp_path / "c.json")
    for _ in range(9):
        c.aprender("travessura", "AWAY", 1.0)
        c.aprender("convite", None, 1.0)
    assert c.valores == {} and c.ganho("travessura", "AWAY") == 1.0


def test_volta_igual_ao_reabrir_e_item_estragado_nao_leva_os_bons(tmp_path):
    c = Costumes(tmp_path / "c.json")
    for _ in range(4):
        c.aprender("convite", "MUSIC", 1.0)
    c.salvar()
    assert Costumes(tmp_path / "c.json").ganho("convite", "MUSIC") == pytest.approx(c.ganho("convite", "MUSIC"), abs=1e-3)
    dados = json.loads((tmp_path / "c.json").read_text(encoding="utf-8"))
    dados["convite"].update(BROWSING=[7, 3], SOCIAL=[0.1], GAMING="x", IDLE=[0.5, 0])
    dados.update(travessura=3, outro={"MUSIC": [1, 1]})
    (tmp_path / "c.json").write_text(json.dumps(dados), encoding="utf-8")
    assert list(Costumes(tmp_path / "c.json").valores) == [("convite", "MUSIC")]


@pytest.mark.parametrize("conteudo", ["lixo", "[]", "3", '{"convite": [1]}'])
def test_arquivo_estragado_comeca_do_zero(tmp_path, conteudo):
    (tmp_path / "c.json").write_text(conteudo, encoding="utf-8")
    assert Costumes(tmp_path / "c.json").valores == {}


def test_frase_do_monitor_cobre_tudo(tmp_path):
    assert set(FRASES_HABITO) == set(HABITOS) and set(FRASES_SITUACAO) == set(SITUACOES)
    c = Costumes(tmp_path / "c.json")
    for _ in range(5):
        c.aprender("convite", "MUSIC", 1.0)
        c.aprender("travessura", "GAMING", -0.8)
    assert aprendido(c) == ("Aprendeu com você: chama você mais quando você está no programa de música · "
                            "apronta menos quando você joga")


# ---------------- no app ----------------

def test_convite_ignorado_e_aceito_ensinam_a_situacao_certa(mundo):
    b = mundo.b
    b.convite.comecar(mundo.agora(), "BROWSING")
    assert mundo.esperar()
    b.activity = "MUSIC"                                    # trocou de programa enquanto ele esperava
    assert mundo.rodar(ESPERA_CONVITE_S + 1, lambda: b.convite.fase is None)
    assert set(b.costumes.valores) == {("convite", "BROWSING")} and b.costumes.valores["convite", "BROWSING"][0] < 0
    b.convite.comecar(mundo.agora(), "MUSIC")
    for _ in range(2):                                      # duas rodadas, um resultado só
        assert mundo.esperar()
        b.ball.dragging = True
        mundo.rodar(0.1)
        b.ball.dragging = False
    v, n = b.costumes.valores["convite", "MUSIC"]
    assert v > 0 and n == 1


def test_costume_encurta_e_alonga_o_intervalo(mundo):
    k = mundo.b.convite
    k.comecar(mundo.agora(), "MUSIC")
    k.cancelar(mundo.agora())
    espera = {g: k.proximo("MUSIC", g) - mundo.agora() for g in (0.5, 1.0, 1.5)}
    assert espera == pytest.approx({0.5: 2 * INTERVALO_CONVITE_S, 1.0: INTERVALO_CONVITE_S,
                                    1.5: INTERVALO_CONVITE_S / 1.5})
    k.ignorados["MUSIC"] = 3
    assert k.proximo("BROWSING") < k.proximo("MUSIC")       # ignorado numa situação não atrasa a outra


def test_travessura_ensina_pelo_resultado(mundo):
    b = mundo.b
    for acao, valencia in (("nada", 0.5), ("meme", 0.0), ("meme", -0.1), ("meme", -0.8)):
        b.memory.start("GAMING|feliz", acao)
        b.memory._resolve(b.memory.open[0], "teste", valencia)
    assert b.costumes.valores == {("travessura", "GAMING"): (pytest.approx(-0.16), 1)}


def test_ganho_muda_a_frequencia_das_travessuras(mundo, monkeypatch):
    b, pedidos = mundo.b, []
    monkeypatch.setattr(b.mischief_ctl, "maybe_act", lambda *a, **k: pedidos.append(k["ganho"]))
    b.activity = "GAMING"
    b.costumes.valores["travessura", "GAMING"] = (-1.0, 9)
    mundo.rodar(0.1)
    b.protest.stage = 4                                     # na revolução o costume não vale
    b.maybe_mischief(mundo.agora(), 0.1, b.bounds(), (0, 0), {})
    assert pedidos[0] == pytest.approx(0.35) and pedidos[-1] == 1.0


def test_sorteio_da_travessura_usa_o_ganho(mundo, monkeypatch):
    b = mundo.b
    monkeypatch.setattr(b.mischief_ctl.engine, "allowed", lambda *a: True)
    monkeypatch.setattr(b.mischief_ctl.engine, "available", lambda *a, **k: ["nada"])
    monkeypatch.setattr(mischief_ctl, "GANHO_TRAVESSURA", 0.05)
    b.pet.body.grounded, b.behavior.mission = True, None

    def vezes(ganho):
        random.seed(1)
        return sum(b.mischief_ctl.maybe_act(
            0.0, 0.1, b.bounds(), (0, 0), b.pet.body, motores={"TRAVESSURA": 10.0}, activity="IDLE", emotion="feliz",
            perms=b.perms, prof=b.prof, fullscreen=False, asleep=False, protest_stage=0, ganho=ganho) is not None
            for _ in range(3000))
    assert vezes(0.35) * 1.5 < vezes(1.0) and vezes(1.0) * 1.3 < vezes(1.8)


def test_notebook_aprende_com_paz_pedido_e_com_quem_tira(mundo, monkeypatch):
    b = mundo.b
    b.activity = "PROGRAMMING"
    monkeypatch.setattr(b.brain, "motor_activity", lambda: dict.fromkeys(b.brain.motor_names, 0.0) | {"SENTAR": 20.0})
    monkeypatch.setattr(b, "_notebook_perto", lambda: True)
    b.behavior.mission = None
    b.pet.body.grounded = True
    agora = mundo.agora()
    b._atualizar_mesa(agora)
    assert b.mesa.sentado
    for depois in (SENTADO_EM_PAZ_S - 1, SENTADO_EM_PAZ_S + 1, 3 * SENTADO_EM_PAZ_S):
        b._atualizar_mesa(agora + depois)
    v, n = b.costumes.valores["notebook", "PROGRAMMING"]
    assert v > 0 and n == 1                                 # uma vez por sentada
    b.arrancar_notebook(agora)
    assert b.costumes.valores["notebook", "PROGRAMMING"][0] < v
    b.menu_pedir_trabalho()
    b.menu_pedir_trabalho()
    assert b.costumes.valores["notebook", "PROGRAMMING"][1] == 3       # insistir não conta de novo


def test_o_app_grava_e_o_monitor_mostra(monitor):
    app = monitor.app
    antes = monitor.grab().toImage()
    for _ in range(6):
        app.costumes.aprender("convite", "MUSIC", 1.0)
    monitor._cortados.clear()
    assert monitor.grab().toImage() != antes
    app.save()
    assert Costumes(app.pet_paths.costumes).valores.keys() == {("convite", "MUSIC")}
