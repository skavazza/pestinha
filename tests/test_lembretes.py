"""Lembretes e foco: a agenda guarda o que a pessoa pediu, o pet entrega na hora e fechar o aviso não frustra."""
import datetime
import json
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pytest  # noqa: E402
from PySide6.QtWidgets import QApplication, QPushButton  # noqa: E402

from pestinha import config  # noqa: E402
from pestinha.core.lembretes import (LEMBRETES_MAXIMO, TEXTO_MAXIMO, Agenda, por_extenso,  # noqa: E402
                                     proximo_horario)
from pestinha.paths import Paths  # noqa: E402
from pestinha.settings_store import SettingsStore  # noqa: E402

AGORA = datetime.datetime(2026, 3, 10, 14, 0).timestamp()


# ---------------- agenda ----------------

def test_agenda_volta_igual_depois_de_reabrir(tmp_path):
    a = Agenda(tmp_path / "l.json")
    a.adicionar("  ligar para\n a clínica ", AGORA + 600)
    a.adicionar("reunião", AGORA + 60)
    a.iniciar_foco(25, AGORA)
    a.definir_pausas(60)
    b = Agenda(tmp_path / "l.json")
    assert [(i.texto, i.quando) for i in b.lembretes] == [("reunião", AGORA + 60), ("ligar para a clínica", AGORA + 600)]
    assert b.foco_restante(AGORA + 60) == 24 * 60 and b.pausa_minutos == 60


def test_limites_da_agenda(tmp_path):
    a = Agenda(tmp_path / "l.json")
    assert a.adicionar(" \n ", AGORA) is None
    assert len(a.adicionar("x" * 500, AGORA).texto) == TEXTO_MAXIMO
    for _ in range(LEMBRETES_MAXIMO + 5):
        a.adicionar("mais um", AGORA)
    assert len(a.lembretes) == LEMBRETES_MAXIMO


@pytest.mark.parametrize("conteudo", [
    "lixo", "[]", '{"lembretes": 3, "foco": [], "pausa_minutos": "x"}',
    '{"lembretes": [1, {}, {"texto": "a"}, {"texto": "", "quando": 5}, {"texto": "a", "quando": "ontem"}]}',
    '{"foco": {"inicio": 10, "fim": 5}, "pausa_minutos": -4}', '{"foco": {"inicio": 0, "fim": 99999999}}',
], ids=["lixo", "lista", "tipos", "itens", "foco-invertido", "foco-enorme"])
def test_arquivo_estragado_nao_derruba(tmp_path, conteudo):
    (tmp_path / "l.json").write_text(conteudo, encoding="utf-8")
    a = Agenda(tmp_path / "l.json")
    assert a.lembretes == [] and a.foco_fim is None and a.pausa_minutos == 0


def test_item_estragado_nao_leva_os_bons(tmp_path):
    (tmp_path / "l.json").write_text(json.dumps(
        {"lembretes": [{"texto": "bom", "quando": AGORA}, {"texto": None}]}), encoding="utf-8")
    assert [i.texto for i in Agenda(tmp_path / "l.json").lembretes] == ["bom"]


def test_horario_que_ja_passou_fica_para_amanha():
    assert por_extenso(proximo_horario(15, 0, AGORA), AGORA) == "hoje às 15:00"
    assert por_extenso(proximo_horario(14, 0, AGORA), AGORA) == "amanhã às 14:00"
    assert por_extenso(AGORA + 5 * 86400, AGORA) == "15/03 às 14:00"


# ---------------- no app ----------------

@pytest.fixture
def mundo(monkeypatch, tmp_path):
    """O app inteiro, com o relógio (os dois) andando só quando o teste manda."""
    qt = QApplication.instance() or QApplication([])
    import pestinha.app as app_mod
    monkeypatch.setattr(app_mod, "PanicHotkey", lambda: SimpleNamespace(ok=True, pressed=SimpleNamespace(connect=id)))
    monkeypatch.setattr(app_mod.senses, "list_windows", lambda exclude, escala=1.0: [])
    monkeypatch.setattr(app_mod.senses, "get_active_app", lambda: "explorer.exe")
    monkeypatch.setattr(app_mod.senses, "get_idle_seconds", lambda: 1.0)
    monkeypatch.setattr(app_mod.senses, "is_fullscreen", lambda: False)
    monkeypatch.setattr(QApplication, "quit", lambda *a: None)
    relogio, mono = [AGORA], [time.monotonic()]
    monkeypatch.setattr(time, "time", lambda: relogio[0])
    monkeypatch.setattr(time, "monotonic", lambda: mono[0])
    paths = Paths(root=tmp_path)
    store = SettingsStore(paths)
    store.update(dict(config.DEFAULT_PERMISSIONS, travessuras=False))       # aviso não depende de travessura
    b = app_mod.PestinhaApp(store, paths)
    for timer in b.findChildren(app_mod.QTimer):
        timer.stop()
    notas = []
    b.lembretes.notificar = lambda titulo, texto: notas.append((titulo, texto))

    def rodar(segundos):
        for k in range(int(segundos * 20)):
            relogio[0] += 0.05
            mono[0] += 0.05
            b.frame()
            if k % 20 == 0:
                b.ver_lembretes()

    def pular(segundos):
        relogio[0] += segundos
        mono[0] += segundos

    rodar(4)                                        # cai no chão
    yield SimpleNamespace(b=b, rodar=rodar, pular=pular, notas=notas, agora=lambda: relogio[0])
    b.mischief.clear(avisos=True)
    qt.processEvents()


def avisos(m):
    return [t for t in m.b.mischief.things if t.aviso is not None]


def test_entrega_na_hora_uma_vez_e_o_clique_da_por_visto(mundo):
    m, b = mundo, mundo.b
    levados, levar = [], b.behavior.start_mission
    b.behavior.start_mission = lambda plano, *a: (levados.append(plano), levar(plano, *a))
    b.lembretes.agenda.adicionar("reunião", m.agora() + 10)
    m.rodar(5)
    assert avisos(m) == []
    m.rodar(7)
    (post,) = avisos(m)
    assert (post.titulo, post.texto) == ("Lembrete · 14:00", "reunião")
    assert levados == [("deliver", post)]                               # foi ele quem trouxe
    m.rodar(40)
    assert avisos(m) == [post] and b.behavior.mission is None and b.lembretes.agenda.lembretes
    antes, pulso = b.protest.grievance, b.senses.pulse["DISMISS"]
    post.clicked.emit(post)
    assert avisos(m) == [] and b.lembretes.agenda.lembretes == []
    assert (b.protest.grievance, b.senses.pulse["DISMISS"]) == (antes, pulso)      # fechar não é dispensar
    m.rodar(5)
    assert avisos(m) == [] and m.notas == []


def test_sem_ser_visto_volta_ao_reabrir(mundo):
    m = mundo
    m.b.lembretes.agenda.adicionar("remédio", m.agora() + 1)
    m.rodar(30)
    m.b.quit()
    assert avisos(m) == []
    assert [i.texto for i in Agenda(m.b.paths.lembretes).lembretes] == ["remédio"]


@pytest.mark.parametrize("como", ["pausado", "dormindo", "sentado"])
def test_sem_poder_carregar_aparece_num_canto(mundo, como):
    m, b = mundo, mundo.b
    if como == "pausado":
        b.toggle_pause()
    elif como == "dormindo":
        b.sleep.asleep = True
    else:
        b.mesa.decisao.at_desk = True
    b.lembretes.agenda.adicionar("água da planta", m.agora())
    m.rodar(1)
    assert len(avisos(m)) == 1 and b.behavior.mission is None and avisos(m)[0].isVisible()


def test_muitos_de_uma_vez_aparecem_todos(mundo):
    m, b = mundo, mundo.b
    b.sleep.asleep = True
    for i in range(7):
        b.lembretes.agenda.adicionar(f"coisa {i}", m.agora())
    m.rodar(2)
    assert len(avisos(m)) == 7


def test_escondido_notifica_uma_vez_e_o_post_it_espera(mundo):
    m, b = mundo, mundo.b
    b.toggle_hidden()
    b.lembretes.agenda.adicionar("reunião", m.agora())
    m.rodar(5)
    assert m.notas == [("Lembrete", "reunião")] and avisos(m) == []
    b.toggle_hidden()
    m.rodar(3)
    assert len(avisos(m)) == 1


def test_em_tela_cheia_a_notificacao_nao_mostra_o_texto(mundo):
    m, b = mundo, mundo.b
    b.fullscreen = True
    b.update_visibility()
    b.lembretes.definir_pausas(30, m.agora() - 1801)
    b.lembretes.agenda.adicionar("consulta médica", m.agora())
    m.rodar(3)
    assert len(m.notas) == 1 and "médica" not in str(m.notas)           # nem interrompe o filme pela água


def test_panico_cala_e_o_lembrete_espera(mundo):
    m, b = mundo, mundo.b
    b.lembretes.agenda.adicionar("reunião", m.agora() + 2)
    b.panic()
    m.rodar(5)
    assert m.notas == [] and avisos(m) == [] and len(b.lembretes.agenda.lembretes) == 1


def test_limpar_travessuras_nao_leva_o_lembrete(mundo):
    m, b = mundo, mundo.b
    b.lembretes.agenda.adicionar("reunião", m.agora())
    m.rodar(2)
    b.clear_things()
    b.update_visibility()
    assert len(avisos(m)) == 1


def test_foco_segura_travessura_chama_para_o_notebook_e_avisa_no_fim(mundo):
    m, b = mundo, mundo.b
    b.apply_perms(dict(b.perms, travessuras=True))
    chamadas = []
    b.mischief_ctl.maybe_act = lambda *a, **k: chamadas.append(1)
    b.menu_foco()
    m.rodar(2)
    b.think()
    assert chamadas == [] and b.intensities["PEDIDO"] > 0
    m.pular(25 * 60)
    m.rodar(2)
    assert [t.texto for t in avisos(m)] == ["25 minutos de foco. Hora de uma pausa!"]
    b.think()
    assert chamadas and b.intensities["PEDIDO"] == 0
    m.rodar(60)
    assert len(avisos(m)) == 1


def test_foco_que_acabou_com_o_computador_suspenso_nao_avisa(mundo):
    m, b = mundo, mundo.b
    b.lembretes.iniciar_foco(25, m.agora())
    m.pular(5 * 3600)
    m.rodar(2)
    assert avisos(m) == [] and b.lembretes.agenda.foco_fim is None


def test_pausa_conta_so_o_tempo_de_uso(mundo):
    m, b = mundo, mundo.b
    m.rodar(2)
    assert avisos(m) == []                                              # desligado por padrão
    b.lembretes.definir_pausas(30, m.agora())
    m.pular(29 * 60)
    b.idle_seconds = 400.0                                              # saiu para um café: já foi a pausa
    m.rodar(2)
    b.idle_seconds = 1.0
    m.pular(28 * 60)
    m.rodar(2)
    assert avisos(m) == []
    m.pular(3 * 60)
    m.rodar(2)
    assert [t.aviso for t in avisos(m)] == ["pausa"]
    m.pular(31 * 60)
    m.rodar(2)
    assert len(avisos(m)) == 1                                          # não empilha
    b.lembretes.definir_pausas(0, m.agora())
    assert avisos(m) == []


def test_pausa_nao_interrompe_o_foco(mundo):
    m, b = mundo, mundo.b
    b.lembretes.definir_pausas(30, m.agora())
    b.lembretes.iniciar_foco(50, m.agora())
    m.pular(35 * 60)
    m.rodar(2)
    assert avisos(m) == []


def test_janela_cria_lista_e_apaga(mundo):
    m, b = mundo, mundo.b
    b.open_lembretes()
    j = b.janela_lembretes
    assert not j.criar.isEnabled()
    j.texto.setText("<b>pão</b>")
    j.quando.setCurrentIndex(0)
    j.criar.click()
    (item,) = b.lembretes.agenda.lembretes
    assert item.texto == "<b>pão</b>" and item.quando == pytest.approx(m.agora() + 300)
    for _ in range(5):
        QApplication.processEvents()
    assert j.area.parentWidget().contentsRect().bottom() >= j.area.geometry().bottom()      # a lista não sai cortada
    assert j.texto.text() == "" and "hoje às 14:05" in str(j.mostrados)
    next(p for p in j.area.findChildren(QPushButton) if p.text() == "Apagar").click()
    assert b.lembretes.agenda.lembretes == []
    j.quando.setCurrentIndex(j.quando.findData(0))
    interno = j.hora.lineEdit()
    assert interno.width() >= interno.fontMetrics().horizontalAdvance("00:00")      # o horário não some no campo
    j.focos[0].click()
    assert "faltam 25 min" in j.estado_foco.text() and j.focos[0].isHidden()
    j.encerrar.click()
    assert b.lembretes.agenda.foco_fim is None
    j.pausas.setCurrentIndex(j.pausas.findData(60))
    assert Agenda(b.paths.lembretes).pausa_minutos == 60


def test_apagar_um_lembrete_que_esta_na_tela_recolhe_o_post_it(mundo):
    m, b = mundo, mundo.b
    item = b.lembretes.agenda.adicionar("reunião", m.agora())
    m.rodar(2)
    assert len(avisos(m)) == 1
    b.lembretes.remover(item.id)
    assert avisos(m) == []
