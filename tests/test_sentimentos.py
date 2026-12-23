"""Painel de sentimentos: o que pesa agora, o que acalma, a última hora e o desenho em cada estado."""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pytest  # noqa: E402

from pestinha.core.nervous_system import LIFBrain  # noqa: E402
from pestinha.core.protesto import HYSTERESIS, Protesto  # noqa: E402
from pestinha.core.sentimentos import AMOSTRA_S, HORA_S, UltimaHora, ate_acalmar, ate_subir, pesando  # noqa: E402
from pestinha.ui.sentimentos import PainelSentimentos, como_acalmar, duracao  # noqa: E402
import test_lembretes  # noqa: E402
from test_sonhos import pensar  # noqa: E402

mundo = test_lembretes.mundo            # fixture de outro arquivo


def rede(**sentidos):
    b = LIFBrain()
    for _ in range(15):
        b.stimulate(sentidos)
        b.step(100)
    return b


# ---------------- contas ----------------

def test_o_que_pesa_sai_da_rede():
    assert pesando(rede()) == []
    achados = pesando(rede(INCOMODO=1.0, LONELY=1.0, CARESS=1.0))
    assert {(s, q) for s, q, _f in achados} == {("INCOMODO", "raiva"), ("LONELY", "tristeza")}      # carinho não pesa
    assert achados[0][2] == 1.0 and all(0 < f <= 1 for _s, _q, f in achados)


def test_previsao_de_subida():
    assert ate_subir(0.8, 0.75, 1.0, 1800, 3600) is None
    assert ate_subir(0.1, 0.75, 0.5, 1800, 3600) == math.inf                # no equilíbrio, não sobe
    assert ate_subir(0.5, 0.75, 1.0, 1800, 3600) == pytest.approx(900)


@pytest.mark.parametrize("com_carinho", [True, False])
def test_a_conta_do_alivio_bate_com_o_protesto(tmp_path, com_carinho):
    prof = {"grievance_up": 1800.0, "grievance_down": 3600.0, "stage_up": [0.25, 0.5, 0.75, 1.0]}
    pr = Protesto(tmp_path / "c.txt", tmp_path / "p.json")
    pr.grievance, pr.stage = 0.6, 2
    previsto = ate_acalmar(pr.grievance, prof["stage_up"], HYSTERESIS, prof["grievance_down"])[0 if com_carinho else 1]
    passo, tempo = previsto / 200, 0.0
    while pr.stage:
        pr.update(passo, 0.0, prof, com_carinho, tempo)
        tempo += passo
    assert tempo == pytest.approx(previsto, rel=0.02)


def test_como_acalmar_fala_do_sentimento_e_respeita_a_permissao(tmp_path):
    regras = {"grievance_down": 3600.0, "stage_up": [0.25, 0.5, 0.75, 1.0]}
    pr = Protesto(tmp_path / "c.txt", tmp_path / "p.json")
    assert "em paz" in como_acalmar([(pr, regras)], True)
    pr.grievance, pr.stage = 0.6, 2
    assert "2 s de carinho" in como_acalmar([(pr, regras)], True) and "28 min" in como_acalmar([(pr, regras)], True)
    assert "carinho" not in como_acalmar([(pr, regras)], False)
    assert [duracao(s) for s in (0.2, 59, 90, 3600, 5400)] == ["1 s", "59 s", "2 min", "1 h", "1,5 h"]


# ---------------- a última hora ----------------

def test_a_hora_guarda_pouco_e_esquece_o_que_passou():
    h, b = UltimaHora(), LIFBrain()
    for t in range(0, int(HORA_S * 2)):
        h.tick(float(t), 0.1, 0.0, b)
    assert len(h.pontos) <= HORA_S / AMOSTRA_S + 1 and len(h.trechos(HORA_S * 2)) == 1
    assert h.trechos(HORA_S * 9) == [] and h.maior_subida(HORA_S * 2) is None


def test_pausa_interrompe_a_linha_e_nao_vira_subida():
    h, b = UltimaHora(), LIFBrain()
    for t, raiva in ((0, 0.0), (15, 0.0), (600, 0.9), (615, 0.9)):
        h.tick(float(t), raiva, 0.0, b)
    assert [len(t) for t in h.trechos(620)] == [2, 2] and h.maior_subida(620) is None


def test_a_maior_subida_lembra_o_motivo():
    h, b = UltimaHora(), rede(INCOMODO=1.0)
    for t, raiva in ((0, 0.0), (15, 0.05), (30, 0.30), (45, 0.31)):
        h.tick(float(t), raiva, 0.0, b)
    assert h.maior_subida(50) == (30.0, "raiva", "INCOMODO")


# ---------------- no app ----------------

def test_o_painel_desenha_cada_estado_e_no_minimo(mundo, monkeypatch):
    b, textos = mundo.b, []
    original = PainelSentimentos._texto
    monkeypatch.setattr(PainelSentimentos, "_texto", lambda s, p, a, t, *r, **k: (textos.append(t), original(s, p, a, t, *r, **k)))
    pensar(mundo, 2)
    assert len(b.ultima_hora.pontos) == 1
    b.floats.open("greve")
    painel = b.floats.window("greve")
    assert "Painel de sentimentos" in painel.windowTitle()
    for raiva, tristeza, nomes in ((0, 0, ("Em paz",)), (2, 1, ("Manifestação", "Saudade")), (4, 3, ("Revolução", "Abandonado"))):
        b.protest.stage, b.protest.grievance = raiva, raiva * 0.27
        b.sad.stage, b.sad.grievance = tristeza, tristeza * 0.27
        textos.clear()
        painel.grab()
        assert all(nome in textos for nome in nomes)
    painel.resize(painel.minimumSize())
    b.sonhos.cena = {"tipo": "carinho", "sentidos": {}}
    textos.clear()
    painel.grab()
    assert "Está sonhando." in textos
