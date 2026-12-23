"""Gosto musical: o que conta como gostar, o estilo, a privacidade do navegador e o que o pet aprende."""
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import pytest  # noqa: E402

import test_convite  # noqa: E402
from pestinha import config, plataforma  # noqa: E402
from pestinha.ajustes import LER_MUSICA_S, MUSICA_OUVIDA_S  # noqa: E402
from pestinha.core.musica import (ESTILOS, GUARDADOS, OUVIU, PULOU, Escuta, Faixa, GostoDaPessoa, GostoDoPet,  # noqa: E402
                                  carregar_conhecidos, chave, estilo_por_regras, faixa_de, resumo_musical)
from pestinha.mind import musica_ctl  # noqa: E402
from pestinha.paths import Paths  # noqa: E402
from pestinha.sense.senses import atividade_da_midia  # noqa: E402

mundo = test_convite.mundo
CONHECIDOS = carregar_conhecidos(Paths().estilos)


def faixa(artista="Queen", titulo="One Vision", certa=True):
    return Faixa(artista, titulo, certa)


# ---------------- estilo e limpeza ----------------


def test_a_lista_de_artistas_e_valida():
    assert len(CONHECIDOS) > 250 and set(CONHECIDOS.values()) <= set(ESTILOS)
    assert CONHECIDOS[chave("LEGIAO  Urbana")] == "rock"


def test_lista_estragada_nao_derruba(tmp_path):
    for lixo in ("", "[]", "{", '{"rock": 3, "samba": [1, "", "Fulano"], "inventado": ["x"]}'):
        (tmp_path / "e.json").write_text(lixo, encoding="utf-8")
        assert carregar_conhecidos(tmp_path / "e.json") in ({}, {"fulano": "samba"})


@pytest.mark.parametrize("artista,generos,esperado", [
    ("Desconhecido", ["Pop Rock"], "rock"), ("Desconhecido", ["Funk Carioca"], "funk"), ("Desconhecido", ["Coisa"], None),
    ("Marília Mendonça & Fulano", [], "sertanejo"), ("Tyler, The Creator", [], "rap"), ("Zé Ninguém", [], None)])
def test_estilo_pelo_genero_ou_pela_lista(artista, generos, esperado):
    assert estilo_por_regras(Faixa(artista, "x", True, tuple(generos)), CONHECIDOS) == esperado


def test_limpa_os_enfeites_e_acha_quem_canta():
    f = faixa_de("QueenVEVO", "One Vision (Official Video)", True, [], CONHECIDOS)
    assert (f.artista, f.titulo) == ("Queen", "One Vision")
    f = faixa_de("Gravadora X", "Djavan - Oceano", False, [], CONHECIDOS)
    assert (f.artista, f.titulo) == ("Djavan", "Oceano")
    assert faixa_de("", "Reunião", False, [], CONHECIDOS) is None is faixa_de("Queen", " ", True, [], CONHECIDOS)


def test_reconhece_o_programa_pelo_nome_que_o_windows_da():
    casos = {"Spotify.exe": "MUSIC", "SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify": "MUSIC",
             "AppleInc.AppleMusicWin_nzyj5cx40ttqa!App": "MUSIC", "Chrome": "BROWSING", "MSEdge": "BROWSING",
             "308046B0AF4A39CB": "BROWSING", "Discord": "SOCIAL", "Algo": "IDLE"}
    assert {nome: atividade_da_midia(nome) for nome in casos} == casos


# ---------------- escutar ----------------


def ouvir(escuta, f, segundos, passo=3.0):
    return [r for _ in range(int(segundos / passo)) for r in escuta.tick(f, passo)]


def test_ouvir_conta_uma_vez_e_pular_conta_contra():
    e, a, b = Escuta(), faixa(titulo="a"), faixa(titulo="b")
    assert ouvir(e, a, 300) == [(a, OUVIU)]
    assert ouvir(e, b, 12) == [] and e.tick(a, 3) == [(b, PULOU)]


def test_pausar_nao_e_pular_e_suspender_o_computador_nao_e_ouvir():
    e, a = Escuta(), faixa()
    ouvir(e, a, 12)
    assert ouvir(e, None, 60) == [] and e.tick(faixa(titulo="outra"), 3) == []
    e.tick(a, 3)
    assert e.tick(a, 9999) == [] and e.segundos < MUSICA_OUVIDA_S


# ---------------- gosto da pessoa e do pet ----------------


def test_quem_volta_sempre_vira_favorito_e_quem_e_pulado_nao(tmp_path):
    g = GostoDaPessoa(tmp_path / "m.json", True)
    assert "Ainda não dá" in g.resumo()
    for i in range(6):
        g.aprender(faixa(titulo=str(i % 2)), OUVIU, "rock")
        g.aprender(faixa("Fulano", str(i)), PULOU, "funk")
    assert g.favoritos(g.artistas) == ["Queen"] and g.estilos()["rock"] > 0.6 > 0 > g.estilos()["funk"]
    assert "rock" in g.resumo() and "Fulano" not in g.resumo()
    g.salvar()
    lido = GostoDaPessoa(tmp_path / "m.json", True)
    assert lido.resumo() == g.resumo() and lido.estilo_de("QUEEN") == "rock"
    assert GostoDaPessoa(tmp_path / "m.json", False).artistas == {}


def test_guarda_no_maximo_o_combinado_e_fica_com_os_queridos(tmp_path):
    g = GostoDaPessoa(tmp_path / "m.json", True)
    for _ in range(4):
        g.aprender(faixa(), OUVIU, "rock")
    for i in range(GUARDADOS + 50):
        g.aprender(faixa(f"a{i}", "x"), OUVIU)
    assert len(g.artistas) == len(g.musicas) == GUARDADOS and g.gosto("Queen") > 0.5


@pytest.mark.parametrize("lixo", ["", "3", "[]", '{"artistas": 3}', '{"artistas": [3, [], ["a", 2, 1, null], ["a", 0, 0, null], '
                                  '["", 0, 1, null], ["a", 0, 1, "xx"], ["a", 0, 1, []], [null, 0, 1, null]]}'])
def test_arquivo_estragado_e_ignorado(tmp_path, lixo):
    (tmp_path / "m.json").write_text(lixo, encoding="utf-8")
    assert GostoDaPessoa(tmp_path / "m.json", True).artistas == {}
    assert GostoDoPet(tmp_path / "m.json", {"rock": 0.2}, True).valores == {"rock": 0.2}


def test_o_pet_aprende_a_gostar_ouvindo_com_voce(tmp_path):
    def depois(vezes, seu_gosto, carinhos=0):
        p = GostoDoPet(tmp_path / "p.json", {"funk": -0.3}, True)
        for _ in range(vezes):
            p.ouviu("funk", seu_gosto)
        for _ in range(carinhos):
            p.carinho("funk")
        return p.gosto("funk")

    assert -0.3 < depois(10, 0.0) < depois(10, 1.0) < depois(10, 1.0, carinhos=3) < 1
    assert depois(60, 1.0) > 0.5
    p = GostoDoPet(tmp_path / "p.json", {"rock": 0.9}, True)
    assert "Kraken está gostando de rock" in resumo_musical(GostoDaPessoa(tmp_path / "m.json", True), p, "Kraken")


def test_cada_pet_nasce_com_um_gosto_valido():
    for pet in ("kraken", "bryan", "jorge"):
        gosto = config.load_pet(Paths(), pet)["musica"]
        assert gosto and set(gosto) <= set(ESTILOS) and all(-1 <= v <= 1 for v in gosto.values())
    assert config._pet_valido({"musica": {"rock": 9, "voar": 1, "pop": "x"}})["musica"] == {"rock": 1.0}


# ---------------- controlador ----------------


class IA:
    """Responde o estilo combinado; guarda o que perguntaram."""
    perguntas, resposta = [], {"estilo": "samba"}

    def conversar(self, mensagens, *_resto):
        IA.perguntas.append(mensagens[-1]["content"])
        if isinstance(IA.resposta, Exception):
            raise IA.resposta
        return IA.resposta

    def cancelar(self):
        pass


@pytest.fixture
def ctl(tmp_path, monkeypatch):
    """O controlador com o sistema e a IA de mentira; `passar` toca o que está em `tocando`."""
    IA.perguntas, IA.resposta = [], {"estilo": "samba"}
    c = musica_ctl.MusicaController(GostoDaPessoa(tmp_path / "m.json", True), GostoDoPet(tmp_path / "p.json", {}, True),
                                    CONHECIDOS, IA)
    c.tocando, c.leituras, c.agora = [], 0, 0.0

    def ler():
        c.leituras += 1
        return [dict({"generos": []}, programa=p, artista=a, titulo=t) for p, a, t in c.tocando]

    monkeypatch.setattr(plataforma, "midia_tocando", ler)

    def passar(segundos, navegador=False, pode_ia=False):
        festas = []
        for _ in range(int(segundos / LER_MUSICA_S)):
            c.agora += LER_MUSICA_S
            for _ in range(2):
                festas.append(c.tick(c.agora, navegador, pode_ia))
                for tarefa in (c._leitura, c._tarefa_ia):
                    if tarefa is not None:
                        tarefa._thread.join(5)
        return [f for f in festas if f]

    c.passar = passar
    return c


def test_programa_de_musica_ensina_e_passa_na_frente_do_navegador(ctl):
    ctl.tocando = [("Chrome", "Alguém", "Vídeo"), ("Spotify.exe", "Queen", "One Vision")]
    ctl.passar(80, navegador=True)
    assert set(ctl.pessoa.artistas) == {"queen"} and ctl.pet.gosto("rock") > 0
    assert IA.perguntas == []


def test_o_navegador_so_conta_com_a_opcao(ctl):
    ctl.tocando = [("Chrome", "Queen", "One Vision")]
    ctl.passar(80)
    assert ctl.faixa is None and not ctl.pessoa.artistas
    ctl.passar(80, navegador=True)
    assert set(ctl.pessoa.artistas) == {"queen"}


def test_video_que_nao_e_musica_nunca_e_guardado(ctl):
    IA.resposta = {"estilo": "nao_e_musica"}
    ctl.tocando = [("Chrome", "Canal do Fulano", "Reunião secreta")]
    ctl.passar(80, navegador=True)
    assert not ctl.pessoa.artistas and IA.perguntas == []            # você no teclado: a IA nem foi chamada
    ctl.passar(80, navegador=True, pode_ia=True)
    assert len(IA.perguntas) == 1 and not ctl.pessoa.artistas and not ctl._esperando and ctl.faixa is None


def test_a_ia_reconhece_a_musica_do_navegador_e_o_que_esperava_entra(ctl):
    ctl.tocando = [("Chrome", "Grupo Novo", "Sambinha")]
    ctl.passar(80, navegador=True)
    ctl.tocando = []
    ctl.passar(9, navegador=True, pode_ia=True)
    assert ctl.pessoa.gosto("Grupo Novo") > 0 and ctl.pessoa.estilo_de("Grupo Novo") is None     # o estilo ela erra
    ctl.pessoa.classificar("Grupo Novo", "samba")                   # você disse
    ctl.tocando = [("Chrome", "Grupo Novo", "Outra")]
    ctl.passar(80, navegador=True)
    assert ctl.pet.gosto("samba") > 0 and len(IA.perguntas) == 1


@pytest.mark.parametrize("resposta", [{"estilo": "xx"}, {"estilo": []}, {}, OSError("sem ollama")])
def test_ia_estranha_ou_desligada_nao_atrapalha_nem_e_perguntada_de_novo(ctl, resposta):
    IA.resposta = resposta
    ctl.tocando = [("Chrome", "Banda Nova", "Canção")]
    ctl.passar(100, navegador=True, pode_ia=True)
    ctl.tocando = [("Chrome", "Banda Nova", "Outra")]
    ctl.passar(100, navegador=True, pode_ia=True)
    assert len(IA.perguntas) == 1 and not ctl.pessoa.artistas


def test_o_nome_da_musica_nunca_vai_para_o_log(ctl, monkeypatch):
    linhas = []
    monkeypatch.setattr(musica_ctl, "log", linhas.append)
    IA.resposta = OSError("Banda Nova")
    ctl.tocando = [("Chrome", "Banda Nova", "Canção")]
    ctl.passar(80, navegador=True, pode_ia=True)
    assert linhas and not any("Banda" in linha or "Canção" in linha for linha in linhas)


def test_reconhece_a_querida_uma_vez_e_o_carinho_ensina(ctl):
    for i in range(6):
        ctl.tocando = [("Spotify.exe", "Queen", f"m{i}")]
        festas = ctl.passar(80)
    antes = ctl.pet.gosto("rock")
    ctl.carinho()
    ctl.carinho()
    assert ctl.pet.gosto("rock") == pytest.approx(antes + 0.12 * (1 - antes))
    assert ctl.animo > 0.3 and len(festas) == 1
    ctl.parar()
    assert ctl.animo == 0 and ctl.pessoa.artistas


# ---------------- no app ----------------


def test_vem_desligado_nada_e_lido_e_desligar_apaga_o_de_todos(mundo, monkeypatch):
    b, lidas = mundo.b, []
    monkeypatch.setattr(plataforma, "TEM_SOM", True)
    monkeypatch.setattr(plataforma, "programas_com_som", lambda minimo=0.0: [("spotify.exe", 0.3)])
    monkeypatch.setattr(plataforma, "midia_tocando", lambda: lidas.append(1) or [])
    assert config.DEFAULT_PERMISSIONS["gosto_musical"] is False

    def passar():
        for _ in range(20):
            mundo.rodar(0.5)
            b.sense()

    b.perms["fone"] = True
    passar()
    assert b.pet_state.ouvindo and lidas == []
    b.save()
    assert not b.paths.musica.exists()
    b.perms["gosto_musical"] = True
    passar()
    assert lidas
    b.gosto_musical.pessoa.aprender(faixa(), OUVIU, "rock")
    b.save()
    outro = b.paths.pet("bryan").musica
    outro.parent.mkdir(parents=True, exist_ok=True)
    outro.write_text("{}", encoding="utf-8")
    assert b.paths.musica.exists() and b.pet_paths.musica.exists()
    b.apply_perms({"gosto_musical": False})
    b.save()
    assert not b.paths.musica.exists() and not b.pet_paths.musica.exists() and not outro.exists()
    assert not b.gosto_musical.pessoa.artistas


def test_a_janela_mostra_corrige_o_estilo_e_esquece(mundo):
    from PySide6.QtWidgets import QPushButton
    from pestinha.ui.estilo import Lista
    b = mundo.b
    b.perms["gosto_musical"] = True
    pessoa = b.gosto_musical.pessoa
    for f, estilo in ((faixa(), "rock"), (faixa("Banda <b>Nova</b>", "x"), None)):
        for _ in range(4):
            pessoa.aprender(f, OUVIU, estilo)
    b.open_gosto_musical()
    j = b.janela_gosto
    nova = next(e for e in j.findChildren(Lista) if "Nova" in e.accessibleName())
    nova.activated.emit(nova.findData("samba"))
    assert pessoa.estilo_de("Banda <b>Nova</b>") == "samba" and "samba" in j.resumo.text()
    next(x for x in j.findChildren(QPushButton) if x.accessibleName() == "Esquecer Queen").click()
    assert set(pessoa.artistas) == {"banda <b>nova</b>"} and len(pessoa.musicas) == 1
    j.tudo.click()
    assert not pessoa.artistas and not b.paths.musica.exists()
    b.apply_perms({"gosto_musical": False})
    assert not j.isVisible()


@pytest.mark.skipif(sys.platform != "win32", reason="só no Windows")
def test_leitura_real_do_windows():
    tarefa = musica_ctl._Tarefa(plataforma.midia_tocando)            # como no app: fora da thread do Qt
    tarefa._thread.join(10)
    achadas = tarefa.resposta
    if isinstance(achadas, OSError):
        pytest.skip(f"este Windows não informa o que toca: {achadas}")
    for a in achadas:
        assert set(a) == {"programa", "artista", "titulo", "generos"}
