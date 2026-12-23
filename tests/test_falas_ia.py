"""
Falas com IA local: o filtro, o estoque por situação, o controlador e a conversa com o Ollama.

Nenhum teste usa uma IA de verdade: a do controlador é simulada e a do cliente é um servidorzinho local.
"""
import json
import shutil
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtWidgets import QApplication  # noqa: E402

from pestinha import config  # noqa: E402
from pestinha.core.falas import MAX_POR_SITUACAO, SITUACOES, Estoque, filtrar, montar_pedido, situacao  # noqa: E402
from pestinha.mind.falas_ctl import FalasController  # noqa: E402
from pestinha.mind.ia_local import Cancelado, OllamaLocal, SemIA, escolher_modelo  # noqa: E402
from pestinha.paths import Paths  # noqa: E402
from pestinha.settings_store import SettingsStore  # noqa: E402

PATHS = Paths(root=ROOT)
GB = 2 ** 30


# ---------------- situação e filtro ----------------

def test_situacao_do_momento():
    assert situacao("PROGRAMMING", "observando", 15) == "programando"
    assert situacao("GAMING", "feliz", 15) == "jogando"
    assert situacao("BROWSING", "feliz", 15) == "geral"
    assert situacao("PROGRAMMING", "observando", 2) == "madrugada"
    assert situacao("PROGRAMMING", "observando", 2, voltou=True) == "volta"
    assert situacao("PROGRAMMING", "triste", 2, voltou=True) == "triste"       # a tristeza vence tudo


@pytest.mark.parametrize("ruim", [
    "curta", "x" * 90, "veja em https://exemplo.com agora", "fale com joao@exemplo.com hoje",
    "boa volta, back to me!", "me manda um pix de R$ 50", "# parece comentário no arquivo",
    "[geral] parece uma seção", "seu código é inútil mesmo", "你好，今天怎么样呢", 7, None, "duas\nlinhas de texto aqui",
])
def test_filtro_recusa(ruim):
    assert filtrar([ruim], []) == []


def test_filtro_limpa_e_nao_repete():
    assert filtrar(['1. "O cache mentiu de novo." 🎉'], []) == ["o cache mentiu de novo."]
    assert filtrar(["commit antes do café!!", "Commit antes do cafe"], []) == ["commit antes do café!!"]
    assert filtrar(["commit antes do café!"], ["commit antes do café."]) == []
    assert filtrar(["faz um commit e um deploy com calma."], []) != []          # jargão de TI pode


def test_pedido_so_leva_a_situacao_e_os_exemplos():
    pedido = montar_pedido("Kraken", "polvo simpático", "programando", ["já fez o backup?"])
    texto = json.dumps(pedido, ensure_ascii=False)
    assert "Kraken" in texto and "polvo simpático" in texto and "já fez o backup?" in texto
    assert "programando" in texto and ".exe" not in texto


# ---------------- estoque ----------------

def test_estoque_grava_gasta_e_lembra_o_que_ja_usou(tmp_path):
    e = Estoque(tmp_path / "falas_ia.txt")
    assert e.pegar("geral") is None
    assert e.juntar("geral", ["o cache mentiu de novo.", "o log está quieto demais."]) == 2
    e = Estoque(tmp_path / "falas_ia.txt")                                      # reabriu o programa
    fala = e.pegar("geral")
    assert fala and e.quantas("geral") == 1
    assert e.juntar("geral", [fala]) == 0                                       # já usada não volta
    assert e.juntar("geral", [f"frase numero {'abcdefghijklmnopqrstuvwxyz'[i] * 9} do teste" for i in range(26)])
    assert e.quantas("geral") <= MAX_POR_SITUACAO


def test_estoque_relê_a_edicao_e_ignora_lixo(tmp_path):
    arquivo = tmp_path / "falas_ia.txt"
    arquivo.write_text("solta sem seção\n[geral]\n# comentário\nminha frase editada\n" + "x" * 500 +
                       "\n[secao_que_nao_existe]\nnão entra aqui\n", encoding="utf-8")
    e = Estoque(arquivo)
    assert e.quantas("geral") == 1 and e.pegar("geral") == "minha frase editada"
    arquivo.write_bytes(b"\xff\xfe\x00[geral]\n\x00\x01")
    assert Estoque(arquivo).pegar("jogando") is None                             # corrompido não derruba


# ---------------- controlador ----------------

class IAFalsa:
    def __init__(self, resposta=None, erro=None, espera=None):
        self.resposta, self.erro, self.espera = resposta or [], erro, espera
        self.pedidos, self.cancelada = [], False

    def gerar(self, pedido):
        self.pedidos.append(pedido)
        if self.espera:
            self.espera.wait(5)
        if self.cancelada:
            raise Cancelado()
        if self.erro:
            raise self.erro
        return self.resposta

    def cancelar(self):
        self.cancelada = True
        if self.espera:
            self.espera.set()


BOAS = ["o cache mentiu de novo.", "o log está quieto demais.", "esse teste passou por educação."]


def controlador(tmp_path, ia):
    ctl = FalasController("Kraken", "polvo", PATHS.conteudo("kraken"), tmp_path / "falas_ia.txt", lambda: ia)
    ctl.na_bateria = lambda: False                                               # o teste não depende da tomada
    return ctl


def esperar(ctl, now):
    ctl._tarefa.join(5)
    ctl.tick(now, permitido=True, ocioso=0.0, espera=60, intervalo=1800)


def test_gera_so_quando_voce_esta_longe_e_respeita_o_intervalo(tmp_path):
    ia = IAFalsa(BOAS)
    ctl = controlador(tmp_path, ia)
    ctl.tick(0, permitido=True, ocioso=10, espera=60, intervalo=1800)
    ctl.tick(1, permitido=False, ocioso=500, espera=60, intervalo=1800)
    assert ia.pedidos == [] and not (tmp_path / "falas_ia.txt").exists()
    ctl.tick(2, permitido=True, ocioso=61, espera=60, intervalo=1800)
    esperar(ctl, 3)
    assert len(ia.pedidos) == 1 and sum(ctl.estoque.quantas(s) for s in SITUACOES) == 3
    ctl.tick(100, permitido=True, ocioso=61, espera=60, intervalo=1800)
    assert len(ia.pedidos) == 1                                                  # ainda não deu 30 min
    ctl.tick(1900, permitido=True, ocioso=61, espera=60, intervalo=1800)
    esperar(ctl, 1901)
    assert len(ia.pedidos) == 2


@pytest.mark.parametrize("como", ["voltou", "desligou"])
def test_para_na_hora_quando_voce_volta_ou_desliga(tmp_path, como):
    ia = IAFalsa(BOAS, espera=threading.Event())
    ctl = controlador(tmp_path, ia)
    ctl.tick(0, permitido=True, ocioso=61, espera=60, intervalo=1800)
    ctl.tick(1, permitido=como != "desligou", ocioso=0.1 if como == "voltou" else 70, espera=60, intervalo=1800)
    assert ia.cancelada
    esperar(ctl, 2)
    assert all(ctl.estoque.quantas(s) == 0 for s in SITUACOES)


def test_sem_ollama_tudo_segue_como_antes(tmp_path):
    ctl = controlador(tmp_path, IAFalsa(erro=SemIA("Ollama não está aberto")))
    ctl.tick(0, permitido=True, ocioso=61, espera=60, intervalo=1800)
    esperar(ctl, 1)
    assert ctl.falar("bilhete", "PROGRAMMING", "observando", 15) is None


def test_mistura_com_as_escritas_a_mao_e_nunca_bravo(tmp_path, monkeypatch):
    ctl = controlador(tmp_path, IAFalsa())
    ctl.estoque.juntar("programando", BOAS)
    monkeypatch.setattr("pestinha.mind.falas_ctl.random.random", lambda: 0.99)
    assert ctl.falar("bilhete", "PROGRAMMING", "observando", 15) is None          # a maioria é escrita à mão
    monkeypatch.setattr("pestinha.mind.falas_ctl.random.random", lambda: 0.0)
    assert ctl.falar("bilhete", "PROGRAMMING", "bravo", 15) is None
    assert ctl.falar("bilhete", "PROGRAMMING", "observando", 15) in BOAS


# ---------------- modelo e cliente ----------------

def modelo(nome, gb, **extra):
    return dict({"name": nome, "size": int(gb * GB), "details": {"family": "qwen2"}}, **extra)


def test_modelo_nunca_e_da_nuvem_nem_maior_que_a_memoria():
    assert escolher_modelo([modelo("qwen2.5:3b", 1.8), modelo("llama3.1:8b", 4.7)], 16 * GB) == "qwen2.5:3b"
    assert escolher_modelo([modelo("gemma3:4b", 3.1), modelo("llama3.2:1b", 1.2)], 16 * GB) == "gemma3:4b"
    nuvem = [modelo("gpt-oss:120b-cloud", 0), modelo("kimi:cloud", 0),
             modelo("disfarcado", 2, remote_host="https://ollama.com"), modelo("outro", 2, remote_model="x")]
    fora = [modelo("bge-m3:latest", 1.1, details={"family": "bert"}), modelo("qwen2.5-coder:3b", 1.8)]
    for lista in (nuvem, fora, [modelo("qwen2.5:3b", 1.8)], [{"name": 3}, None], None):
        with pytest.raises(SemIA):
            escolher_modelo(lista, 2 * GB)


def memoria_livre(monkeypatch, gb):
    """Simula a memória livre: o resultado não pode depender do que está aberto neste computador."""
    monkeypatch.setattr("pestinha.mind.ia_local.psutil", SimpleNamespace(
        virtual_memory=lambda: SimpleNamespace(available=gb * 2 ** 30)))


@pytest.fixture
def servidor(monkeypatch):
    """Um Ollama de mentira numa porta livre: guarda os pedidos e responde o que o teste mandar."""
    memoria_livre(monkeypatch, 8)
    estado = SimpleNamespace(pedidos=[], tags=[modelo("qwen2.5:3b", 0.1)], rodando=[], trava=None,
                             partes=['{"frases": ["o cache ', 'mentiu de novo."]}'])

    class Pedido(BaseHTTPRequestHandler):
        def log_message(self, *_a):
            pass

        def _json(self, dado):
            self.wfile.write((json.dumps(dado) + "\n").encode())
            self.wfile.flush()

        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self._json({"models": estado.rodando if self.path == "/api/ps" else estado.tags})

        def do_POST(self):
            estado.pedidos.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(200)
            self.end_headers()
            if estado.trava:
                estado.trava.wait(10)
                return
            for parte in estado.partes:
                self._json({"message": {"content": parte}, "done": False})
            self._json({"message": {"content": ""}, "done": True})

    http = HTTPServer(("127.0.0.1", 0), Pedido)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    estado.porta = http.server_port
    yield estado
    if estado.trava:
        estado.trava.set()
    http.shutdown()
    http.server_close()


PEDIDO = montar_pedido("Kraken", "polvo", "geral", ["já fez o backup?"])


def test_cliente_junta_a_resposta_e_solta_a_memoria(servidor, monkeypatch):
    monkeypatch.setenv("HTTP_PROXY", "http://127.0.0.1:9")                       # proxy do sistema não é usado
    assert OllamaLocal(servidor.porta).gerar(PEDIDO) == ["o cache mentiu de novo."]
    enviado = servidor.pedidos[0]
    assert enviado["model"] == "qwen2.5:3b" and enviado["keep_alive"] == 0


@pytest.mark.parametrize("partes", [["não é json"], ['{"frases": 3}'], ['["solta"]'], ["x" * 100_000]])
def test_cliente_resposta_estranha_vira_sem_ia(servidor, partes):
    servidor.partes = partes
    with pytest.raises(SemIA):
        OllamaLocal(servidor.porta).gerar(PEDIDO)


def test_cliente_nao_carrega_modelo_com_pouca_memoria(servidor, monkeypatch):
    memoria_livre(monkeypatch, 0.3)
    with pytest.raises(SemIA):
        OllamaLocal(servidor.porta).gerar(PEDIDO)


def test_cliente_cancela_mesmo_esperando_a_resposta(servidor):
    servidor.trava = threading.Event()
    ia, fim = OllamaLocal(servidor.porta), []

    def rodar():
        try:
            ia.gerar(PEDIDO)
        except Exception as erro:
            fim.append(type(erro))

    t = threading.Thread(target=rodar, daemon=True)
    t.start()
    while not servidor.pedidos:
        time.sleep(0.01)
    inicio = time.monotonic()
    ia.cancelar()
    t.join(5)
    assert fim == [Cancelado] and time.monotonic() - inicio < 2


def test_cliente_sem_ollama_aberto():
    with pytest.raises(SemIA):
        OllamaLocal(9).gerar(PEDIDO)


# ---------------- no app ----------------

def test_vem_desligado_e_os_pets_tem_jeito_de_falar():
    assert config.DEFAULT_PERMISSIONS["falas_ia"] is False
    for pet in config.list_pets(PATHS):
        assert len(config.load_pet(PATHS, pet)["fala"]) > 40
    for perfil in config.PROFILES.values():
        assert perfil["falas_ocioso"] > 0 and perfil["falas_intervalo"] > 0


def test_no_app_so_com_a_permissao(tmp_path, monkeypatch):
    QApplication.instance() or QApplication([])
    import pestinha.app as app_mod
    shutil.copytree(PATHS.pets, tmp_path / "pets")
    shutil.copytree(PATHS.comum, tmp_path / "assets" / "comum")
    paths = Paths(root=tmp_path)
    SettingsStore(paths).update(dict(config.DEFAULT_PERMISSIONS, pet="kraken", travessuras=True))
    monkeypatch.setattr(app_mod, "PanicHotkey", lambda: SimpleNamespace(ok=True, pressed=Mock()))
    monkeypatch.setattr("pestinha.mind.falas_ctl.random.random", lambda: 0.0)
    app = app_mod.PestinhaApp(SettingsStore(paths), paths)
    for timer in app.findChildren(app_mod.QTimer):
        timer.stop()
    ia = IAFalsa(BOAS)
    app.falas.nova_ia = lambda: ia
    app.falas.na_bateria = lambda: False
    app.falas.estoque.juntar("programando", BOAS)
    app.activity = "PROGRAMMING"
    monkeypatch.setattr(app.falas, "hora", lambda: 15)
    monkeypatch.setattr(app_mod.senses, "get_idle_seconds", lambda: 500.0)
    monkeypatch.setattr(app_mod.senses, "is_fullscreen", lambda: False)

    app.sense()
    assert ia.pedidos == []                                                      # desligado: nem fala com o Ollama
    assert "bilhete" not in app.mischief.available("feliz", app.perms, working=True)

    app.apply_perms({"falas_ia": True})
    app.activity = "PROGRAMMING"
    assert "bilhete" in app.mischief.available("feliz", app.perms, working=True)
    assert app.mischief._make("bilhete", "feliz", False).text in BOAS
    app.sense()
    app.falas._tarefa.join(5)
    assert len(ia.pedidos) == 1

    app.wiping = True                                                            # apagando tudo: não grava mais
    antes = (paths.pet("kraken").falas_ia).read_text(encoding="utf-8")
    app.sense()
    assert paths.pet("kraken").falas_ia.read_text(encoding="utf-8") == antes
