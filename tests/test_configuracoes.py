"""Janela de configurações: os interruptores funcionam com mouse e teclado, e um caminho comprido não corta as opções."""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pytest  # noqa: E402
from PySide6.QtCore import QPoint, Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QLabel  # noqa: E402

from pestinha import config  # noqa: E402
from pestinha.paths import Paths  # noqa: E402
from pestinha.ui.ui import SettingsDialog  # noqa: E402


@pytest.fixture
def janela(tmp_path):
    app = QApplication.instance() or QApplication([])
    raiz = tmp_path / ("pasta_com_nome_comprido_" * 3)          # o caminho aparece na janela
    shutil.copytree(ROOT / "pets", raiz / "pets")
    d = SettingsDialog(dict(config.DEFAULT_PERMISSIONS), Paths(root=raiz), first_run=False)
    d.show()
    app.processEvents()
    yield d
    d.close()


def test_a_linha_toda_liga_e_desliga(janela):
    mudancas = []
    janela.changed.connect(mudancas.append)
    caixa = janela.boxes["travessuras"]
    antes = caixa.isChecked()
    QTest.mouseClick(caixa, Qt.LeftButton, pos=QPoint(caixa.width() - 10, caixa.height() // 2))     # na chave
    QTest.mouseClick(caixa, Qt.LeftButton, pos=QPoint(caixa.width() // 2, caixa.height() // 2))     # no meio da linha
    QTest.keyClick(caixa, Qt.Key_Space)
    assert mudancas == [{"travessuras": v} for v in (not antes, antes, not antes)]


def test_opcao_dependente_apaga_junto_com_a_explicacao(janela):
    for ligado in (True, False):
        janela.boxes["travessuras"].setChecked(ligado)
        assert janela.boxes["memes"].isEnabled() == janela.descricoes["memes"].isEnabled() == ligado


def test_caminho_comprido_nao_alarga_a_janela(janela):
    """O caminho da pasta de dados quebra a linha; sem isso, o lado direito das opções ficava cortado."""
    pasta = next(r for r in janela.findChildren(QLabel) if r.text().startswith("Pasta de dados"))
    assert pasta.text().replace("\u200b", "").endswith(str(janela.paths.memory))
    assert pasta.minimumSizeHint().width() < janela.minimumWidth() / 2
