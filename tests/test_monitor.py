"""Monitor neural e painel de protesto: o resumo do raster e a teia de neurônios não perdem disparo, e os dois desenham em qualquer tamanho e estado."""
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from PySide6.QtCore import QPoint, QPointF, Qt  # noqa: E402
from PySide6.QtGui import QWheelEvent  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from pestinha import config  # noqa: E402
from pestinha.core.grafo import GIRO, INCLINA, aprendidas, ligacoes, projetar  # noqa: E402
from pestinha.core.grafo_posicoes import CASCA, POSICOES  # noqa: E402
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


def test_teia_tem_todo_neuronio_e_so_ligacoes_de_verdade():
    brain = LIFBrain()
    assert len(POSICOES) == brain.N, "a rede mudou: rode python ferramentas/gerar_cerebro.py"
    linhas = ligacoes(brain)
    assert (brain.W[linhas[:, 0], linhas[:, 1]] != 0).all()
    assert set(linhas.ravel()) == set(range(brain.N))
    assert len(aprendidas(brain)) == 0
    brain.learned[brain.sensory_names.index("WORK"), brain.plastic_posts.index("CALM")] = 0.05
    brain._apply_learning()
    novas = aprendidas(brain)
    work, calm = brain.pool("WORK"), brain.pool("CALM")
    assert len(novas) and set(novas[:, 0]) <= set(range(work["start"], work["start"] + work["n"]))
    assert set(novas[:, 1]) <= set(range(calm["start"], calm["start"] + calm["n"]))


def test_teia_acende_quem_disparou_e_apaga_sozinha(monitor):
    grafo, brain = monitor.grafo, monitor.app.brain
    brain.stimulate({"PLAY": 1.0})
    brain.step(100)
    disparou = np.logical_or.reduce(list(brain.raster))
    for _ in range(12):
        grafo.avancar(0.033)
    assert disparou.any() and ((grafo.brilho > 0) == disparou).all()       # nem falta nem sobra neurônio
    assert len(grafo.fase) > 0 and grafo.fila == []
    monitor.grab()
    for _ in range(60):
        grafo.avancar(0.033)
    assert grafo.brilho.max() < 0.01 and len(grafo.fase) == 0


def test_teia_alcanca_a_rede_se_ficar_para_tras(monitor):
    grafo, brain = monitor.grafo, monitor.app.brain
    for _ in range(10):
        brain.step(400)
    for _ in range(45):
        grafo.avancar(0.033)
    assert grafo.fila == []


def test_clicar_no_titulo_troca_a_vista(monitor):
    monitor.grab()
    antes = monitor.pos()
    for vista in ("disparos", "cérebro"):
        QTest.mouseClick(monitor, Qt.LeftButton, pos=monitor._abas[vista].center().toPoint())
        assert monitor.vista == vista
        monitor.grab()
    QTest.mouseClick(monitor, Qt.LeftButton, pos=QPoint(400, 20))
    assert monitor.vista == "cérebro" and monitor.pos() == antes


def test_monitor_fechado_nao_gasta_nada(monitor):
    assert monitor.timer.isActive() and monitor.app.brain.recording
    monitor.app.floats.close("neural")
    assert not monitor.timer.isActive() and not monitor.app.brain.recording
    monitor.app.floats.open("neural")
    assert monitor.timer.isActive()


def test_projecao_cabe_na_vista_e_gira_sem_deformar():
    pontos = np.array(CASCA + POSICOES) / 1000.0
    for giro in np.linspace(0, 6.28, 9):
        for inclina in (-1.5, 0.0, 1.5):
            plano, aumento, prof = projetar(pontos, giro, inclina)
            assert np.abs(plano).max() < 1.15 and (aumento > 0).all()
            sem_perspectiva = np.column_stack([plano / aumento[:, None], prof])
            assert np.allclose(np.linalg.norm(sem_perspectiva, axis=1), np.linalg.norm(pontos, axis=1))


def test_arrastar_no_cerebro_gira_e_fora_dele_move_o_painel(monitor):
    monitor.grab()
    grafo, meio, lugar = monitor.grafo, monitor._caixa.center().toPoint(), monitor.pos()
    QTest.mousePress(monitor, Qt.LeftButton, pos=meio)
    QTest.mouseMove(monitor, meio + QPoint(40, 10))
    monitor.grab()
    assert (grafo.giro, grafo.inclina) != (GIRO, INCLINA) and grafo.girando and monitor.pos() == lugar
    QTest.mouseRelease(monitor, Qt.LeftButton, pos=meio + QPoint(40, 10))
    giro = grafo.giro
    QTest.mouseMove(monitor, meio)
    assert not grafo.girando and grafo.giro == giro                        # solto, o mouse não gira mais
    QTest.mouseDClick(monitor, Qt.LeftButton, pos=meio)
    assert (grafo.giro, grafo.inclina, grafo.zoom) == (GIRO, INCLINA, 1.0)
    QTest.mousePress(monitor, Qt.LeftButton, pos=QPoint(400, 20))
    QTest.mouseMove(monitor, QPoint(430, 30))
    assert monitor.pos() != lugar and grafo.giro == GIRO
    QTest.mouseRelease(monitor, Qt.LeftButton, pos=QPoint(400, 20))


def roda(monitor, ponto, cliques):
    monitor.wheelEvent(QWheelEvent(ponto, monitor.mapToGlobal(ponto), QPoint(), QPoint(0, 120 * cliques), Qt.NoButton,
                                   Qt.NoModifier, Qt.NoScrollPhase, False))


def test_roda_aproxima_o_que_esta_sob_o_cursor(monitor):
    monitor.grab()
    grafo = monitor.grafo
    alvo = int(np.argmax(grafo.xy[:, 0]))
    ponto = QPointF(*grafo.xy[alvo])
    roda(monitor, ponto, 3)
    monitor.grab()
    assert grafo.zoom > 1.4 and np.allclose(grafo.xy[alvo], (ponto.x(), ponto.y()), atol=0.5)
    for cliques in (100, -200):
        roda(monitor, ponto, cliques)
        monitor.grab()
    assert grafo.zoom == 0.6
    roda(monitor, QPointF(900, 300), 3)                                    # nos cartões, a roda não faz nada
    assert grafo.zoom == 0.6
