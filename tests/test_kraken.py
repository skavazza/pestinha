"""
O Kraken, terceiro personagem: o primeiro com outro corpo (polvo) em vez da telinha.

O corpo é só desenho: a física, os olhos e as emoções são os mesmos dos outros pets, e o
polvo precisa caber no mesmo espaço da telinha para pousar e sentar no lugar certo.
"""
import re
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtGui import QColor, QImage, QPainter  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from pestinha import config  # noqa: E402
from pestinha.body.desenho_polvo import POSES, draw_polvo  # noqa: E402
from pestinha.body.desenho_rosto import BODY_H, BODY_W, aparencia_de  # noqa: E402
from pestinha.body.pet import CX, CY, WIN  # noqa: E402
from pestinha.core.emotion import EYE_SHAPES  # noqa: E402
from pestinha.core.nervous_system import CONNECTIONS, SENSORY_SPEC  # noqa: E402
from pestinha.core.protesto import DEFAULT_SIGNS, load_signs  # noqa: E402
from pestinha.paths import Paths  # noqa: E402
from pestinha.settings_store import SettingsStore  # noqa: E402

PATHS = Paths(root=ROOT)


def frases(pet_id):
    c = PATHS.conteudo(pet_id)
    textos = {t for lista in load_signs(c.signs).values() for t in lista}
    for arquivo in (c.notes, c.notes_sad):
        textos |= {linha.strip() for linha in arquivo.read_text(encoding="utf-8").splitlines()
                   if linha.strip() and not linha.lstrip().startswith("#")}
    return textos


def pintar(emocao="observando", now=0.0, pose=None, blink=1.0, carinho=False):
    QApplication.instance() or QApplication([])
    a = aparencia_de(config.load_pet(PATHS, "kraken")["aparencia"])
    img = QImage(WIN, WIN, QImage.Format_ARGB32)
    img.fill(0)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(CX, CY)
    draw_polvo(p, dict(EYE_SHAPES[emocao]), (0.0, 0.0), blink, emocao, carinho, a, pose or POSES[emocao], now)
    p.end()
    return img


def limites(img):
    """Retângulo dos pixels pintados, relativo ao centro do corpo: (esquerda, topo, direita, base)."""
    pontos = [(x, y) for y in range(img.height()) for x in range(img.width())
              if QColor.fromRgba(img.pixel(x, y)).alpha() > 100]
    xs, ys = [x for x, _ in pontos], [y for _, y in pontos]
    return min(xs) - CX, min(ys) - CY, max(xs) + 1 - CX, max(ys) + 1 - CY


def test_kraken_existe_com_corpo_de_polvo():
    kraken = config.load_pet(PATHS, "kraken")
    assert "kraken" in config.list_pets(PATHS) and kraken["nome"] == "Kraken"
    assert aparencia_de(kraken["aparencia"]).corpo == "polvo"
    validas = {nome for pre, post, _w, _d in CONNECTIONS if pre in SENSORY_SPEC for nome in (post, f"{pre}->{post}")}
    assert len(kraken["temperamento"]) >= 8 and set(kraken["temperamento"]) <= validas


def test_corpo_desconhecido_vira_telinha():
    for ruim in (None, {}, {"corpo": "dragao"}, {"corpo": 7}, {"corpo": ["polvo"]}):
        assert aparencia_de(ruim).corpo == "telinha"
    assert "corpo" not in config.load_pet(PATHS, "jorge")["aparencia"]


@pytest.mark.parametrize("emocao", list(EYE_SHAPES))
def test_polvo_cabe_no_corpo_e_encosta_no_chao(emocao):
    """A física usa BODY_W x BODY_H: passar disso entraria na barra de tarefas; faltar deixaria ele flutuando."""
    for now in (0.0, 0.7, 1.9):
        esq, topo, direita, base = limites(pintar(emocao, now))
        folga = 3                                          # o contorno da telinha também passa 2,5 px
        assert esq >= -BODY_W / 2 - folga and direita <= BODY_W / 2 + folga
        assert topo >= -BODY_H / 2 - folga
        assert BODY_H / 2 - 4 <= base <= BODY_H / 2 + folga


def test_toda_emocao_tem_pose_e_os_tentaculos_reagem():
    assert set(POSES) == set(EYE_SHAPES)
    assert POSES["triste"][0] < POSES["observando"][0] < POSES["feliz"][0]    # caem na tristeza, sobem na alegria
    assert pintar(now=0.0) != pintar(now=0.7)                                 # balançam
    assert pintar(pose=(0.0, 0.0), now=0.0) == pintar(pose=(0.0, 0.0), now=0.7)
    assert pintar("feliz") != pintar("feliz", carinho=True)                    # olhinhos fechados


def test_kraken_tem_conteudo_proprio_completo():
    c = PATHS.conteudo("kraken")
    secoes = set(re.findall(r"^\[(\w+)\]", c.signs.read_text(encoding="utf-8"), re.M))
    assert secoes == set(DEFAULT_SIGNS) and all(load_signs(c.signs).values())
    neutras = {t for lista in DEFAULT_SIGNS.values() for t in lista}
    for outro in ("bryan", "jorge"):
        assert frases("kraken") & frases(outro) <= neutras
    for texto in frases("kraken"):
        assert not re.search(r"https?://|www\.|\.com\b|R\$|@\w+\.\w+", texto, re.I), texto


def test_kraken_no_app(tmp_path, monkeypatch):
    QApplication.instance() or QApplication([])
    import pestinha.app as app_mod
    shutil.copytree(PATHS.pets, tmp_path / "pets")
    shutil.copytree(PATHS.comum, tmp_path / "assets" / "comum")
    paths = Paths(root=tmp_path)
    SettingsStore(paths).update(dict(config.DEFAULT_PERMISSIONS, pet="kraken"))
    monkeypatch.setattr(app_mod, "PanicHotkey", lambda: SimpleNamespace(ok=True, pressed=Mock()))
    app = app_mod.PestinhaApp(SettingsStore(paths), paths)
    for timer in app.findChildren(app_mod.QTimer):
        timer.stop()
    assert app.nome == "Kraken" and app.pet.aparencia.corpo == "polvo"
    assert app.protest.pick("greve") in frases("kraken")
    app.pet_state.emotion, app.pet_state.forced = "triste", True
    antes = app.pet_state.pose[0]
    for i in range(60):
        app.pet.animate(float(i))
    assert app.pet_state.pose[0] < antes                                       # os tentáculos caem aos poucos
    azul = app.pet.aparencia.casca
    img = app.pet.grab().toImage()
    assert any(QColor(img.pixel(x, y)) == azul for x in range(img.width()) for y in range(0, img.height(), 4))
