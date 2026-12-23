"""Memes da internet: o que a busca aceita, para onde ela pode ir, e nada gravado sem você clicar em Guardar."""
import json
import shutil
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pytest  # noqa: E402
from PySide6.QtCore import QBuffer, QIODevice  # noqa: E402
from PySide6.QtGui import QImage  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from pestinha import config  # noqa: E402
from pestinha.ajustes import TAMANHO_MEME, TAMANHO_MEME_BAIXADO  # noqa: E402
from pestinha.mind import memes_web  # noqa: E402
from pestinha.paths import Paths  # noqa: E402
from pestinha.ui.busca_memes import LADO_MAXIMO, BuscaDeMemes, abrir_imagem  # noqa: E402
from pestinha.world.mischief import MischiefEngine  # noqa: E402


@pytest.fixture(autouse=True)
def sem_internet(monkeypatch):
    """Nenhum teste sai para a internet, nem por engano."""
    QApplication.instance() or QApplication([])

    def proibido(*_a, **_k):
        raise AssertionError("o teste tentou usar a internet")
    monkeypatch.setattr("urllib.request.OpenerDirector.open", proibido)


def item(nome="abc123", **extra):
    return {"url": f"https://i.redd.it/{nome}.png", "title": "um título", "nsfw": False, "spoiler": False, **extra}


def png(w=60, h=40):
    imagem = QImage(w, h, QImage.Format_RGB32)
    imagem.fill(0x3987E5)
    imagem.setText("Comment", "segredo-do-arquivo")
    saida = QBuffer()
    saida.open(QIODevice.WriteOnly)
    imagem.save(saida, "PNG")
    return bytes(saida.data())


# ---------------- o que a busca aceita ----------------

@pytest.mark.parametrize("ruim", [
    item(nsfw=True), item(spoiler=True), item(nsfw=None), {"url": "https://i.redd.it/a.png"},
    item(url="http://i.redd.it/a.png"), item(url="https://outro.com/a.png"), item(url="https://i.redd.it.outro.com/a.png"),
    item(url="https://x@i.redd.it/a.png"), item(url="https://i.redd.it/a.gif"), item(url="https://i.redd.it/a.exe"),
    item(url="https://i.redd.it/../../a.png"), item(url="https://i.redd.it/a%2F..%2Fb.png"), item(url="https://[::1/a.png"),
    item(url=3), "texto", None,
])
def test_recusa(ruim):
    assert memes_web.escolher({"memes": [ruim, item("bom")]}) == [("bom", "um título", "https://i.redd.it/bom.png")]


def test_resposta_estranha_e_repetidos():
    for estranho in (None, [], {}, {"memes": 3}, {"memes": None}):
        assert memes_web.escolher(estranho) == []
    assert [b[0] for b in memes_web.escolher({"memes": [item("a"), item("a"), item("b"), item("c")]}, {"c"})] == ["a", "b"]


@pytest.mark.parametrize("url", ["http://i.redd.it/a.png", "https://outro.com/a.png", "file:///c:/a.png",
                                 "https://i.redd.it:8080/a.png"])
def test_so_vai_aos_enderecos_fixos(url):
    with pytest.raises(ValueError):
        memes_web.baixar(url, memes_web.HOST_IMAGEM, 10)


def test_nao_segue_redirecionamento():
    assert memes_web._SemRedirecionar().redirect_request(None, None, 302, "", {}, "https://outro.com") is None


def coletar(busca):
    saida = []
    while not saida or saida[-1][0] == "meme":
        saida.append(busca.fila.get(timeout=5))
    return saida


def test_pedido_nao_leva_nada_alem_do_assunto_e_um_erro_nao_para_o_resto():
    pedidos = []

    def baixar(url, host, _limite):
        pedidos.append((url, host))
        if host == memes_web.HOST_LISTA:
            return json.dumps({"memes": [item("a"), item("b")]}).encode()
        if "a.png" in url:
            raise OSError("caiu")
        return b"imagem"
    saida = coletar(memes_web.Busca("MemesBR", baixar=baixar))
    assert [s[0] for s in saida] == ["meme", "fim"] and saida[0][1].nome == "b"
    assert pedidos[0] == ("https://meme-api.com/gimme/MemesBR/10", "meme-api.com")


@pytest.mark.parametrize("resposta", [OSError("sem rede"), ValueError(), b"<html>", b"[" * 100_000],
                         ids=["sem rede", "endereco", "html", "aninhada"])
def test_sem_internet_ou_resposta_ruim_vira_aviso(resposta):
    def baixar(*_a):
        if isinstance(resposta, Exception):
            raise resposta
        return resposta
    assert coletar(memes_web.Busca("MemesBR", baixar=baixar))[-1][0] in ("erro", "fim")


def test_cancelar_nao_baixa_mais_nada():
    soltar, baixados = threading.Event(), []

    def baixar(url, host, _limite):
        if host == memes_web.HOST_LISTA:
            return json.dumps({"memes": [item("a"), item("b")]}).encode()
        baixados.append(url)
        soltar.wait(5)
        return b"x"
    busca = memes_web.Busca("MemesBR", baixar=baixar)
    while not baixados:
        time.sleep(0.01)
    busca.cancelar()
    soltar.set()
    busca._thread.join(5)
    assert len(baixados) == 1 and busca.fila.empty()


# ---------------- a janela ----------------

@pytest.fixture
def paths(tmp_path):
    shutil.copytree(ROOT / "pets", tmp_path / "pets")
    return Paths(root=tmp_path)


def janela(paths, imagens):
    def nova(assunto, vistos):
        def baixar(_url, host, _limite, fila=iter(imagens)):
            if host == memes_web.HOST_LISTA:
                return json.dumps({"memes": [item(f"m{i}") for i in range(len(imagens))]}).encode()
            return next(fila)
        return memes_web.Busca(assunto, vistos, baixar)
    d = BuscaDeMemes(paths, "kraken", nova_busca=nova)
    assert d.busca is None                              # abrir a janela não busca nada
    d.buscar()
    d.busca._thread.join(5)
    d._receber()
    return d


def arquivos(paths):
    return sorted(p.relative_to(paths.memory).as_posix() for p in paths.memory.rglob("*") if p.is_file())


def test_so_grava_o_que_voce_guarda(paths):
    d = janela(paths, [png(), png(), b"isto nao e imagem"])
    assert arquivos(paths) == [] and d.guardar_botao.isEnabled()
    d.proximo()                                         # descarta o primeiro
    d.onde.setCurrentIndex(d.onde.findData("trabalhando"))
    d.aprovar()
    assert arquivos(paths) == ["memes/kraken/trabalhando/m1.png"]
    assert not d.guardar_botao.isEnabled() and "Guardados agora: 1" in d.previa.text()
    assert b"segredo-do-arquivo" not in (paths.memory / "memes/kraken/trabalhando/m1.png").read_bytes()
    d.reject()
    assert d.espera == [] and d.busca is None


def test_falha_ao_gravar_avisa_e_continua_no_meme(paths, monkeypatch):
    d = janela(paths, [png()])

    def cheio(*_a):
        raise OSError("disco cheio")
    monkeypatch.setattr("pestinha.store.write_bytes", cheio)
    d.aprovar()
    assert d.atual is not None and "disco cheio" in d.legenda.text() and d.guardados == 0


def test_imagem_grande_e_reduzida_e_formato_estranho_e_recusado():
    assert max(abrir_imagem(png(2000, 1000)).width(), 0) == LADO_MAXIMO
    assert abrir_imagem(b"GIF89a" + b"\0" * 50) is None
    assert abrir_imagem(b'<svg xmlns="http://www.w3.org/2000/svg" width="9" height="9"/>') is None


def test_o_pet_traz_o_guardado_e_so_o_dono(paths):
    d = janela(paths, [png(900, 600)])
    d.onde.setCurrentIndex(d.onde.findData("trabalhando"))
    d.aprovar()
    perms = dict(config.DEFAULT_PERMISSIONS, travessuras=True, bilhetes=False)
    motor = MischiefEngine(paths.conteudo("kraken"))
    assert "meme_trabalho" in motor.available("observando", perms, working=True)
    _tipo, coisa = motor.plan("meme_trabalho", "observando")
    assert coisa.pix.width() == TAMANHO_MEME_BAIXADO > TAMANHO_MEME
    assert config.list_memes(paths.conteudo("jorge"), "trabalhando") == config.list_images(
        paths.conteudo("jorge").memes / "trabalhando")
