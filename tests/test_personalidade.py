"""Personalidade ajustável: os controles mudam a rede na hora, só do pet escolhido, sem apagar o que ele aprendeu."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from PySide6.QtCore import QPoint, QPointF, Qt  # noqa: E402
from PySide6.QtGui import QWheelEvent  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from pestinha import config  # noqa: E402
from pestinha.core.nervous_system import LIFBrain  # noqa: E402
from pestinha.paths import Paths  # noqa: E402
from pestinha.settings_store import SettingsStore  # noqa: E402
from pestinha.ui.ui import SettingsDialog  # noqa: E402
import test_configuracoes  # noqa: E402
import test_monitor  # noqa: E402

janela = test_configuracoes.janela
monitor = test_monitor.monitor          # fixtures de outros arquivos


def taxa(populacao, niveis, sentidos):
    pet = config.load_pet(Paths(root=ROOT), "kraken")
    brain = LIFBrain(seed=pet["seed"], temperament=pet["temperamento"])
    brain.ajustar(config.ganhos_da_personalidade(niveis))
    soma = 0.0
    for k in range(40):
        brain.stimulate(sentidos)
        brain.step(100)
        soma += brain.pool_rates()[populacao] if k >= 10 else 0.0
    return soma / 30


@pytest.mark.parametrize("traco, populacao, sentidos, cresce", [
    ("curiosidade", "CURIOUS", {"WEB": 1.0}, True),
    ("brincadeira", "PLAYFUL", {"TOY_NEAR": 1.0}, True),
    ("paciencia", "FRUSTRATION", {"INCOMODO": 1.0}, False),
])
def test_cada_controle_muda_a_vontade_certa(traco, populacao, sentidos, cresce):
    zero = dict.fromkeys(("curiosidade", "brincadeira", "paciencia"), 0)
    pouco, normal, muito = (taxa(populacao, {**zero, traco: n}, sentidos) for n in (-2, 0, 2))
    assert (pouco < normal < muito) if cresce else (pouco > normal > muito)
    if traco == "paciencia":
        assert muito > 2.0                          # muito paciente ainda se irrita com insistência de verdade


def test_no_meio_a_rede_e_a_original_e_o_aprendizado_fica():
    brain = LIFBrain(seed=3)
    original = brain.W.copy()
    brain.learned[0, 0] = 0.05
    brain._apply_learning()
    aprendido = brain.W - original
    brain.ajustar({"CURIOUS": 1.6, "PLAYFUL": 0.55, "FRUSTRATION": 1.3})
    assert not np.allclose(brain.W, original + aprendido)
    brain.ajustar({"CURIOUS": 1.0, "PLAYFUL": 1.0, "FRUSTRATION": 1.0})      # ajustar de novo não acumula
    assert np.allclose(brain.W, original + aprendido)
    assert np.allclose(brain.W_lif, brain.W[:, brain.Ns:])


@pytest.mark.parametrize("salvo", [
    {}, {"kraken": 3}, {"kraken": {"curiosidade": 9}}, {"kraken": {"curiosidade": "2"}},
    {"kraken": {"curiosidade": True}}, {"kraken": {"curiosidade": [1]}}, {"outro": {"curiosidade": 2}}])
def test_valor_estragado_vira_o_jeito_dele(salvo):
    assert set(config.personalidade({"personalidade": salvo}, "kraken").values()) == {0}


def test_controle_grava_so_o_pet_escolhido(janela):
    mudancas = []
    janela.changed.connect(mudancas.append)
    controle, valor = janela.tracos["curiosidade"]
    controle.setFocus()
    QTest.keyClick(controle, Qt.Key_Right)
    assert mudancas[-1]["personalidade"]["bryan"]["curiosidade"] == 1 and valor.text() == "mais"
    janela.pet_combo.setCurrentIndex(janela.pet_combo.findData("kraken"))
    assert controle.value() == 0 and mudancas[-1] == {"pet": "kraken"}        # trocar de pet não grava nada nele
    controle.setValue(-2)
    assert {p: n["curiosidade"] for p, n in janela.perms["personalidade"].items()} == {"bryan": 1, "kraken": -2}
    janela.personalidade_zerar.click()
    assert controle.value() == 0 and not janela.personalidade_zerar.isEnabled()
    assert janela.perms["personalidade"]["bryan"]["curiosidade"] == 1
    assert config.DEFAULT_PERMISSIONS["personalidade"] == {}


def test_a_roda_do_mouse_nao_muda_o_controle(janela):
    controle, _ = janela.tracos["paciencia"]
    centro = QPointF(controle.rect().center())
    QApplication.sendEvent(controle, QWheelEvent(centro, controle.mapToGlobal(centro), QPoint(), QPoint(0, -240),
                                                 Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False))
    assert controle.value() == 0


def test_na_primeira_vez_a_janela_nao_mostra_personalidade(tmp_path):
    QApplication.instance() or QApplication([])
    d = SettingsDialog(dict(config.DEFAULT_PERMISSIONS), Paths(root=tmp_path), first_run=True)
    assert d.tracos == {}
    d._trocar_pet(0)                                # e trocar de personagem continua funcionando


def test_vale_na_hora_e_na_proxima_abertura(monitor):
    app = monitor.app
    antes = app.brain.W.copy()
    app.apply_perms({"personalidade": {"kraken": {"curiosidade": 2}}})        # outro pet: não muda este
    assert np.allclose(app.brain.W, antes)
    app.apply_perms({"personalidade": {app.pet_id: {"curiosidade": 2}}})
    assert not np.allclose(app.brain.W, antes)
    assert config.personalidade(SettingsStore(app.paths).perms, app.pet_id)["curiosidade"] == 2
    import pestinha.app as app_mod
    outro = app_mod.PestinhaApp(SettingsStore(app.paths), app.paths)
    for timer in outro.findChildren(app_mod.QTimer):
        timer.stop()
    assert outro.niveis["curiosidade"] == 2 and np.allclose(outro.brain.W_base, app.brain.W_base)
