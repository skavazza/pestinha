"""Monitor neural e painel de protesto: o resumo do raster não perde disparo e os dois desenham em qualquer tamanho e estado."""
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from pestinha import config  # noqa: E402
from pestinha.core.nervous_system import LIFBrain  # noqa: E402
from pestinha.core.protesto import STAGE_UP  # noqa: E402
from pestinha.paths import Paths  # noqa: E402
from pestinha.settings_store import SettingsStore  # noqa: E402
from pestinha.ui.monitor import LINHAS, efeito_no_corpo, resumir  # noqa: E402


def test_resumo_mostra_o_disparo_de_qualquer_neuronio():
    brain = LIFBrain()
    for i, pool in enumerate(brain.pools):
        for n in range(pool["start"], pool["start"] + pool["n"]):
            disparos = np.zeros((brain.N, 2), dtype=bool)
            disparos[n, 1] = True
            linhas, colunas = np.nonzero(resumir(disparos, brain.pools))
            assert list(colunas) == [1] and linhas[0] // LINHAS == i        # só na faixa da população dele


@pytest.fixture
def monitor(tmp_path, monkeypatch):
    QApplication.instance() or QApplication([])
    import pestinha.app as app_mod
    shutil.copytree(ROOT / "pets", tmp_path / "pets")
    paths = Paths(root=tmp_path)
    SettingsStore(paths).update(dict(config.DEFAULT_PERMISSIONS))
    monkeypatch.setattr(app_mod, "PanicHotkey", lambda: SimpleNamespace(ok=True, pressed=Mock()))
    app = app_mod.PestinhaApp(SettingsStore(paths), paths)
    for timer in app.findChildren(app_mod.QTimer):
        timer.stop()
    app.floats.open("neural")
    return app.floats.window("neural")


def test_desenha_vazio_ativo_e_no_tamanho_minimo(monitor):
    app = monitor.app
    vazio = monitor.grab().toImage()                                       # antes do primeiro disparo
    app.intensities = {"WORK": 1.0, "TYPING": 0.8, "POKE": 5.0}
    app.brain.stimulate(app.intensities)
    app.brain.step(400)
    app.pet_state.tone.update(app.brain.motor_activity(), 1.0)
    app.last_poke_response = 0.5
    assert monitor.grab().toImage() != vazio
    monitor.resize(monitor.minimumSize())
    monitor.grab()
    assert all(efeito_no_corpo(m, app.behavior.tone) for m in app.behavior.tone.r)


def test_painel_de_protesto_desenha_todos_os_estagios(monitor):
    app = monitor.app
    app.floats.open("greve")
    painel = app.floats.window("greve")
    imagens = []
    for estagio, insatisfacao in enumerate((0.0, *app.prof.get("stage_up", STAGE_UP))):
        app.protest.stage, app.protest.grievance = estagio, insatisfacao
        imagens.append(painel.grab().toImage())
    assert all(a != b for a, b in zip(imagens, imagens[1:]))
    painel.resize(painel.minimumSize())
    painel.grab()
