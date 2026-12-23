"""Pequenas ações úteis: anotações, programas no menu e o aviso de bateria. Nada abre nem avisa sem você pedir."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pytest  # noqa: E402
from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QMenu, QPushButton  # noqa: E402

from pestinha import config, plataforma  # noqa: E402
from pestinha.core import anotacoes as anotacoes_mod  # noqa: E402
from pestinha.core.anotacoes import NOTA_MAXIMA, NOTAS_MAXIMO, Anotacoes  # noqa: E402
from pestinha.core.atalhos import ATALHOS_MAXIMO, Atalhos  # noqa: E402
from pestinha.sense import senses  # noqa: E402
from pestinha.ui import ui as ui_mod  # noqa: E402
from pestinha.ui.anotacoes import JanelaAnotacoes  # noqa: E402
import test_configuracoes  # noqa: E402
import test_lembretes  # noqa: E402

janela = test_configuracoes.janela
avisos = test_lembretes.avisos
mundo = test_lembretes.mundo          # fixtures de outros arquivos


def botao(raiz, texto):
    return next(b for b in raiz.findChildren(QPushButton) if b.text() == texto)


# ---------------- anotações ----------------

def test_notas_voltam_ao_reabrir_a_mais_nova_primeiro(tmp_path):
    a = Anotacoes(tmp_path / "a.json")
    assert a.adicionar("  \n", 1) is None
    a.adicionar("primeira", 1)
    a.adicionar("x" * 900, 2)
    b = Anotacoes(tmp_path / "a.json")
    assert [(n.texto, n.quando) for n in b.notas] == [("x" * NOTA_MAXIMA, 2), ("primeira", 1)]
    b.remover(b.notas[0].id)
    assert [n.texto for n in Anotacoes(tmp_path / "a.json").notas] == ["primeira"]


def test_lista_de_notas_tem_limite_e_nao_apaga_as_antigas(tmp_path):
    (tmp_path / "a.json").write_text(json.dumps([{"texto": "n", "quando": 1}] * NOTAS_MAXIMO), encoding="utf-8")
    a = Anotacoes(tmp_path / "a.json")
    assert a.adicionar("mais uma", 2) is None and len(a.notas) == NOTAS_MAXIMO


@pytest.mark.parametrize("conteudo", ["lixo", "{}", '[1, {}, {"texto": 3, "quando": 1}, {"texto": "a", "quando": "x"}]'])
def test_arquivos_estragados_nao_derrubam(tmp_path, conteudo):
    (tmp_path / "a.json").write_text(conteudo, encoding="utf-8")
    assert Anotacoes(tmp_path / "a.json").notas == []
    (tmp_path / "a.json").write_text(conteudo, encoding="utf-8")
    assert Atalhos(tmp_path / "a.json").itens == []


def test_janela_escreve_copia_e_apaga(tmp_path):
    QApplication.instance() or QApplication([])
    j = JanelaAnotacoes(Anotacoes(tmp_path / "a.json"))
    j.show()
    j.texto.setText("comprar <b>café</b>")
    QTest.keyClick(j.texto, Qt.Key_Return)
    assert j.texto.text() == "" and [n.texto for n in j.anotacoes.notas] == ["comprar <b>café</b>"]
    botao(j, "Copiar").click()
    assert QApplication.clipboard().text() == "comprar <b>café</b>" and botao(j, "Copiado")
    botao(j, "Apagar").click()
    assert j.anotacoes.notas == []


def test_sem_conseguir_gravar_o_texto_fica_no_campo(tmp_path, monkeypatch):
    QApplication.instance() or QApplication([])

    def falha(*_a, **_k):
        raise OSError("disco cheio")
    monkeypatch.setattr(anotacoes_mod, "write_json", falha)
    j = JanelaAnotacoes(Anotacoes(tmp_path / "a.json"))
    j.texto.setText("importante")
    j.guardar.click()
    assert j.texto.text() == "importante" and j.anotacoes.notas == [] and "Não consegui" in j.aviso.text()


# ---------------- programas ----------------

def test_atalhos_sem_repetir_em_ordem_e_com_limite(tmp_path):
    a = Atalhos(tmp_path / "p.json")
    assert a.adicionar("/x/zeta.exe") and a.adicionar("/x/Alfa.lnk") and not a.adicionar("/x/zeta.exe")
    assert [n for n, _c in Atalhos(tmp_path / "p.json").itens] == ["Alfa", "zeta"]
    for i in range(ATALHOS_MAXIMO + 3):
        a.adicionar(f"/x/p{i}.exe")
    assert len(a.itens) == ATALHOS_MAXIMO


def test_escolher_e_tirar_nas_configuracoes(janela, monkeypatch, tmp_path):
    monkeypatch.setattr(plataforma, "EXTENSOES", (".exe", ".lnk"))
    escolha = [str(tmp_path / "Editor.lnk")]
    monkeypatch.setattr(ui_mod.QFileDialog, "getOpenFileName", lambda *a, **k: (escolha[0], ""))
    janela.programa_novo.click()
    for escolha[0] in (str(tmp_path / "script.bat"), ""):       # tipo recusado e escolha cancelada
        janela.programa_novo.click()
    assert [n for n, _c in Atalhos(janela.paths.atalhos).itens] == ["Editor"]
    botao(janela, "Tirar").click()
    assert Atalhos(janela.paths.atalhos).itens == []


def test_so_abre_com_o_clique_e_avisa_se_falhar(mundo, monkeypatch):
    m, b = mundo, mundo.b
    abertos, recados = [], []
    monkeypatch.setattr(plataforma, "abrir_programa", abertos.append)
    monkeypatch.setattr(b.tray.icon, "showMessage", lambda *a: recados.append(a[1]))
    Atalhos(b.paths.atalhos).adicionar("/x/Tom & Jerry.exe")
    menu = QMenu()
    b._menu_de_programas(menu)
    (acao,) = menu.actions()[0].menu().actions()
    m.rodar(5)
    assert abertos == [] and acao.text() == "Tom && Jerry"
    acao.trigger()
    assert abertos == [str(Path("/x/Tom & Jerry.exe"))] and recados == []

    def sumiu(_caminho):
        raise FileNotFoundError
    monkeypatch.setattr(plataforma, "abrir_programa", sumiu)
    acao.trigger()
    assert "Tom & Jerry" in recados[0]


def test_programa_que_nao_existe_da_oserror(tmp_path):
    if sys.platform == "darwin":
        pytest.skip("no macOS quem avisa é o próprio `open`")
    with pytest.raises(OSError):
        plataforma.abrir_programa(str(tmp_path / "nao_existe.exe"))


# ---------------- bateria ----------------

def test_leitura_da_bateria(monkeypatch):
    def leitura(valor):
        monkeypatch.setattr(senses, "psutil", SimpleNamespace(sensors_battery=lambda: valor))
        return senses.bateria()
    assert leitura(None) is None                                            # computador de mesa
    assert leitura(SimpleNamespace(percent=15, power_plugged=False)) == (15, False)
    assert leitura(SimpleNamespace(percent=15, power_plugged=None)) == (15, True)       # na dúvida, não avisa
    monkeypatch.setattr(senses, "psutil", SimpleNamespace())                # sistema sem suporte
    assert senses.bateria() is None


def test_bateria_avisa_uma_vez_por_descarga(mundo, monkeypatch):
    m, b = mundo, mundo.b
    estado = [(15.0, False)]
    monkeypatch.setattr(senses, "bateria", lambda: estado[0])

    def passar_um_minuto():
        m.pular(61)
        m.rodar(2)
    passar_um_minuto()
    assert config.DEFAULT_PERMISSIONS["aviso_bateria"] is False and avisos(m) == []     # vem desligado
    b.apply_perms({"aviso_bateria": True})
    m.rodar(2)
    (post,) = avisos(m)
    assert (post.titulo, post.texto) == ("Bateria", "15% de bateria. Hora da tomada?")
    m.rodar(25)
    post.clicked.emit(post)
    passar_um_minuto()
    assert avisos(m) == []                                                  # visto: não repete
    estado[0] = (30.0, True)
    passar_um_minuto()
    estado[0] = (21.0, False)
    passar_um_minuto()
    assert avisos(m) == []
    estado[0] = (20.0, False)
    passar_um_minuto()
    assert len(avisos(m)) == 1                                              # outra descarga, outro aviso
    estado[0] = (20.0, True)
    passar_um_minuto()
    assert avisos(m) == []                                                  # na tomada, ele recolhe
