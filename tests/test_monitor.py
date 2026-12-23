"""Monitor neural e painel de sentimentos: o resumo do raster e a teia de neurônios não perdem disparo, e os dois desenham em qualquer tamanho e estado."""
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
from pestinha.core.grafo import (GIRO, INCLINA, REGIOES, aprendidas, conversa_com, grupo_de, ligacoes, nascidas,  # noqa: E402
                                  projetar)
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
    app.floats.window("neural").grafo.sozinho = False                      # parado: os testes comparam posições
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


def ensinar(brain, canal, alvo, peso):
    brain.learned[brain.sensory_names.index(canal), brain.plastic_posts.index(alvo)] = peso
    brain._apply_learning()


def test_so_conta_como_nascida_a_ligacao_que_valia_zero():
    brain = LIFBrain()
    antes = brain.W != 0
    assert nascidas(brain)[:2] == (0, 0)
    ensinar(brain, "SOUND", "CALM", 0.0001)                                 # fraco demais para contar
    assert nascidas(brain)[0] == 0
    ensinar(brain, "SOUND", "CALM", 0.05)                                   # música já acalma: há ligações dos dois tipos
    ensinar(brain, "SOUND", "GLOOM", -0.03)
    nasceram, mudaram, pares, puxa = nascidas(brain)
    assert nasceram == int(((brain.W != 0) & ~antes).sum()) and mudaram > 0
    assert not antes[pares[:, 0], pares[:, 1]].any()
    assert (np.sign(brain.W[pares[:, 0], pares[:, 1]]) == np.where(puxa, 1, -1)).all() and set(puxa) == {True, False}


def test_botao_mostra_so_o_que_ele_aprendeu(monitor, monkeypatch):
    grafo, brain, textos = monitor.grafo, monitor.app.brain, []
    original = type(monitor)._texto
    monkeypatch.setattr(type(monitor), "_texto", lambda self, p, a, t, *r, **k: (textos.append(t), original(self, p, a, t, *r, **k)))
    monitor.grab()
    clicar(monitor, monitor._botoes["aprendeu"].center())
    assert grafo.so_aprendido and not grafo.aceso.any() and "Nenhuma ligação nova ainda" in textos
    ensinar(brain, "SOUND", "CALM", 0.05)
    ensinar(brain, "SOUND", "GLOOM", -0.03)
    textos.clear()
    monitor.grab()
    assert "música: mais calma, menos desânimo" in textos and any("ligações nasceram" in t for t in textos)
    assert set(np.nonzero(grafo.aceso)[0]) == set(grafo.aprendizado()[1][2].ravel())
    clicar(monitor, monitor._botoes["frente"].center())                     # nada do que aprendeu passa pela frente
    assert not grafo.aceso.any()
    clicar(monitor, monitor._botoes["frente"].center())
    clicar(monitor, monitor._botoes["aprendeu"].center())
    assert not grafo.so_aprendido and grafo.aceso.all()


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


def clicar(monitor, ponto):
    QTest.mouseClick(monitor, Qt.LeftButton, pos=ponto.toPoint())
    monitor.grab()


def test_toda_populacao_tem_uma_area_e_conversa_de_verdade():
    brain = LIFBrain()
    nomes = [n for _titulo, _sobre, pops in REGIOES.values() for n in pops]
    assert sorted(nomes) == sorted(p["name"] for p in brain.pools)
    i = brain.pool("FOCUS")["start"]
    recebe, manda = conversa_com(brain, i)
    assert "WORK" in dict(recebe) and "SENTAR" in dict(manda) and grupo_de(brain, i)["name"] == "FOCUS"
    assert conversa_com(brain, brain.pool("WORK")["start"])[0] == []        # um sentido só ouve o mundo


def test_gira_sozinho_e_para_quando_alguem_mexe_ou_le(monitor):
    grafo = monitor.grafo
    monitor.grab()

    def girou():
        antes = grafo.giro
        grafo.avancar(0.05)
        return grafo.giro != antes
    assert not girou()
    clicar(monitor, monitor._botoes["girar"].center())
    assert grafo.sozinho and girou()
    grafo.girando = True
    assert not girou()
    grafo.girando, grafo.escolhido = False, 5
    assert not girou()
    monitor.grab()


def test_botoes_destacam_as_areas(monitor):
    grafo = monitor.grafo
    monitor.grab()
    clicar(monitor, monitor._botoes["tronco"].center())
    tronco = monitor.app.brain.pool("BOREDOM")["start"]
    assert grafo.areas == {"tronco"} and grafo.aceso[tronco] and grafo.aceso.sum() == grafo.da_area["tronco"].sum()
    clicar(monitor, monitor._botoes["centro"].center())
    assert grafo.areas == {"tronco", "centro"}
    fora = int(np.nonzero(~grafo.aceso)[0][0])
    grafo.escolher(QPointF(*grafo.xy[fora]))
    assert grafo.escolhido != fora                                          # apagado não se escolhe
    for chave in set(REGIOES) - grafo.areas:
        grafo.alternar_area(chave)
    assert grafo.areas == set() and grafo.acesos().all()                    # todas é o mesmo que nenhuma


def test_clique_conta_sobre_o_neuronio_e_no_vazio_desfaz(monitor, monkeypatch):
    grafo, textos = monitor.grafo, []
    monitor.grab()
    alvo = int(np.argmax(grafo.xy[:, 0]))
    original = type(monitor)._texto
    monkeypatch.setattr(type(monitor), "_texto", lambda self, p, a, t, *r, **k: (textos.append(t), original(self, p, a, t, *r, **k)))
    clicar(monitor, QPointF(*grafo.xy[alvo]))
    assert grafo.escolhido is not None and grafo.aceso[grafo.escolhido] and not grafo.aceso.all()
    assert any("neurônio" in t and " de " in t for t in textos) and any(t.startswith("Manda para: ") for t in textos)
    clicar(monitor, monitor._caixa.topLeft() + QPointF(4, 4))
    assert grafo.escolhido is None and grafo.aceso.all()
    meio = monitor._caixa.center().toPoint()                                # arrastar não é clicar
    QTest.mousePress(monitor, Qt.LeftButton, pos=meio)
    QTest.mouseMove(monitor, meio + QPoint(30, 0))
    QTest.mouseRelease(monitor, Qt.LeftButton, pos=meio + QPoint(30, 0))
    assert grafo.escolhido is None
