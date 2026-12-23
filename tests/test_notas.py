"""Anotações que o pet pode ler: só as liberadas, comentário, cobrança, esquecimento e a oferta de lembrete."""
import datetime
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pytest  # noqa: E402
from PySide6.QtWidgets import QApplication, QCheckBox, QPushButton  # noqa: E402

from pestinha.ajustes import COBRANCA_MINIMA_S  # noqa: E402
from pestinha.core.anotacoes import Anotacoes, e_tarefa  # noqa: E402
from pestinha.core.datas import achar  # noqa: E402
from pestinha.core.falas import FORMATO_NOTA, montar_pedido_nota  # noqa: E402
from pestinha.core.lembretes import por_extenso  # noqa: E402
from pestinha.mind import notas_ctl  # noqa: E402
from pestinha.ui.anotacoes import JanelaAnotacoes  # noqa: E402
import test_falas_ia  # noqa: E402
import test_lembretes  # noqa: E402

mundo = test_lembretes.mundo            # fixture de outro arquivo
AGORA = datetime.datetime(2026, 3, 10, 14, 0).timestamp()       # terça-feira


# ---------------- datas ----------------

@pytest.mark.parametrize("texto,resto,quando", [
    ("dentista amanhã às 15h", "dentista", "amanhã às 15:00"), ("reunião 15:30", "reunião", "hoje às 15:30"),
    ("pagar o boleto dia 5", "pagar o boleto", "05/04 às 09:00"),
    ("Prova de História 12/04 às 8h", "Prova de História", "12/04 às 08:00"),
    ("consulta sexta-feira 9h30", "consulta", "13/03 às 09:30"),
    ("ligar para a Ana em 20 minutos", "ligar para a Ana", "hoje às 14:20"),
    ("festa sábado à noite", "festa", "14/03 às 19:00"), ("almoço domingo meio-dia", "almoço", "15/03 às 12:00"),
    ("reunião às 3 da tarde", "reunião", "hoje às 15:00"), ("remédio às 8 e meia", "remédio", "amanhã às 08:30"),
    ("reunião na segunda às 10h com o João", "reunião com o João", "16/03 às 10:00"),
    ("viagem 2 de janeiro", "viagem", "02/01 às 09:00"), ("amanhã às 15h", "amanhã às 15h", "amanhã às 15:00"),
])
def test_acha_a_data_e_tira_do_texto(texto, resto, quando):
    limpo, momento = achar(texto, AGORA)
    assert (limpo, por_extenso(momento, AGORA)) == (resto, quando)


@pytest.mark.parametrize("texto", [
    "", "estou aprendendo violão", "estudar 2h", "comprar as 3 provas", "segunda via do boleto", "tenho 15 anos",
    "médico hoje às 9h", "nada em 31/02", "1/2 xícara de leite", "festa 10/03/2020", "99/99", "dia 0", "25:80"])
def test_sem_data_futura_nao_oferece(texto):
    assert achar(texto, AGORA) is None


# ---------------- a nota e a permissão ----------------

def test_o_que_e_tarefa():
    for t in ("terminar o relatório", "Preciso ligar para o banco", "não esquecer de pagar a luz", "A fazer: comprar pão"):
        assert e_tarefa(t), t
    for t in ("estou aprendendo violão", "mulher do João", "lugar bom", "ideia: viajar", "", "1234"):
        assert not e_tarefa(t), t


def test_notas_antigas_e_novas_nascem_privadas(tmp_path):
    (tmp_path / "a.json").write_text(json.dumps([{"texto": "minha senha", "quando": 1}]), encoding="utf-8")
    a = Anotacoes(tmp_path / "a.json")
    a.adicionar("outra", 2)
    assert a.legiveis() == [] and not any(n.pode_ler for n in a.notas)


def test_desligar_apagar_e_marcar_feita_somem_com_o_que_ele_criou(tmp_path):
    a = Anotacoes(tmp_path / "a.json")
    id_ = a.adicionar("terminar o relatório", 1).id
    assert not a.alterar(id_, falas=("x",))                                 # sem permissão, nada se cria
    def liberar():
        a.permitir(id_, True, 5)
        a.alterar(id_, falas=("e o relatório?",), cobrancas=3, gosto=0.5)
        assert "e o relatório?" in a.arquivo.read_text(encoding="utf-8")
    liberar()
    assert [(n.falas, n.cobrancas, n.gosto) for n in Anotacoes(a.arquivo).legiveis()] == [(("e o relatório?",), 3, 0.5)]
    a.marcar_feita(id_, True, 6)
    assert a.legiveis() == [] and "e o relatório?" not in a.arquivo.read_text(encoding="utf-8")
    liberar()
    a.permitir(id_, False, 7)
    assert json.loads(a.arquivo.read_text(encoding="utf-8")) == [{"texto": "terminar o relatório", "quando": 1.0}]
    liberar()
    a.remover(id_)
    assert json.loads(a.arquivo.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("estrago", [{"pode_ler": "sim"}, {"pode_ler": 1}, {"falas": 3}, {"cobrada": "x"}, {"gosto": 9},
                                     {"cobrancas": None}])
def test_nota_estragada_volta_a_ser_privada(tmp_path, estrago):
    boa = {"texto": "a", "quando": 1, "pode_ler": True, "feita": False, "falas": [], "cobrancas": 0, "cobrada": 1, "gosto": 0}
    (tmp_path / "a.json").write_text(json.dumps([boa, {**boa, **estrago}]), encoding="utf-8")
    assert [n.pode_ler for n in Anotacoes(tmp_path / "a.json").notas] == [True, False]


# ---------------- comentários ----------------

def ligar_notas(tmp_path, monkeypatch, ia=None):
    """Falas e notas de verdade, com a IA e a tela de mentira."""
    monkeypatch.setattr(notas_ctl, "CHANCE_FALA_NOTA", 1.1)
    a = Anotacoes(tmp_path / "a.json")
    ctl = test_falas_ia.controlador(tmp_path, ia)
    engine = SimpleNamespace(things=[], remover=lambda t: engine.things.remove(t))
    ctl.notas = notas_ctl.NotasController(a, SimpleNamespace(extras={}, na_tela={}), engine)
    return a, ctl, ctl.notas


def test_a_ia_so_recebe_a_nota_liberada_e_o_comentario_vira_post_it(tmp_path, monkeypatch):
    ia = test_falas_ia.IAFalsa(["e o violão, já tem música nova?", "toca um violão para mim?", "http://x.com"])
    monkeypatch.setattr(ia, "gerar", lambda pedido, formato=None: (ia.pedidos.append((pedido, formato)), ia.resposta)[1])
    a, ctl, notas = ligar_notas(tmp_path, monkeypatch, ia)
    a.adicionar("senha do banco", 1)
    a.permitir(a.adicionar("estou aprendendo violão", 2).id, True, 3)
    ctl.tick(0.0, permitido=True, ocioso=999, espera=60, intervalo=1800)
    test_falas_ia.esperar(ctl, 1.0)
    (pedido, formato), = ia.pedidos
    assert "violão" in json.dumps(pedido, ensure_ascii=False) and "senha" not in json.dumps(pedido) and formato is FORMATO_NOTA
    assert len(a.legiveis()[0].falas) == 2                                  # o link caiu no filtro
    assert notas.falar("bravo") is None and notas.falar("feliz") == "e o violão, já tem música nova?"
    assert notas.falar("feliz") and notas.falar("feliz") is None and notas.sem_fala()


def test_nota_proibida_enquanto_a_ia_escrevia_nao_guarda_nada(tmp_path, monkeypatch):
    a, _ctl, notas = ligar_notas(tmp_path, monkeypatch)
    id_ = a.adicionar("estou aprendendo violão", 2).id
    a.permitir(id_, True, 3)
    a.permitir(id_, False, 4)
    assert notas.guardar(id_, ["e o violão?"]) == 0 and "e o violão?" not in a.arquivo.read_text(encoding="utf-8")
    assert notas.guardar("sumiu", ["oi"]) == 0


def test_desligar_recolhe_o_post_it_que_ja_estava_na_tela(tmp_path, monkeypatch):
    a, _ctl, notas = ligar_notas(tmp_path, monkeypatch)
    id_ = a.adicionar("estou aprendendo violão", 2).id
    a.permitir(id_, True, 3)
    notas.guardar(id_, ["e o violão?"])
    outro = SimpleNamespace(text="um bilhete comum")
    notas.engine.things += [SimpleNamespace(text=notas.falar("feliz")), outro]
    notas.sincronizar()
    assert len(notas.engine.things) == 2
    a.permitir(id_, False, 4)
    notas.sincronizar()
    assert notas.engine.things == [outro] and not notas.faladas


def test_carinho_ensina_o_assunto_e_dispensa_rapida_tambem(tmp_path, monkeypatch):
    a, _ctl, notas = ligar_notas(tmp_path, monkeypatch)
    id_ = a.adicionar("estou aprendendo violão", 2).id
    a.permitir(id_, True, 3)
    notas.guardar(id_, ["e o violão?", "toca para mim?"])
    notas.falar("feliz")
    notas.carinho(notas._ultima[1] + 1)
    notas.carinho(notas._ultima[1] + 1)                                    # o mesmo carinho não conta duas vezes
    assert a.achar(id_).gosto == pytest.approx(0.3)
    notas.dispensou(SimpleNamespace(text=notas.falar("feliz")), rapido=True)
    notas.dispensou(SimpleNamespace(text="outro"), rapido=True)
    assert a.achar(id_).gosto == pytest.approx(0.0)


def test_pedido_da_nota_leva_so_o_personagem_e_a_nota():
    texto = json.dumps(montar_pedido_nota("Kraken", "polvo simpático", "ler Saramago"), ensure_ascii=False)
    assert "Kraken" in texto and "ler Saramago" in texto and ".exe" not in texto


# ---------------- cobrança, no app ----------------

def cobrancas(m):
    return [t for t in test_lembretes.avisos(m) if t.aviso.startswith(notas_ctl.PREFIXO)]


def insistir(b):
    """O motor COBRAR firme: aqui se testa o que vem depois dele (a rede inteira está em test_pendencia)."""
    b.notas.vontade = 30.0


def test_cobra_volta_mais_bravo_e_para_no_feito(mundo):
    m, b = mundo, mundo.b
    a = b.anotacoes
    a.adicionar("terminar o segredo", m.agora())                            # não liberada: nunca aparece
    a.permitir(a.adicionar("estou aprendendo violão", m.agora()).id, True, m.agora())
    id_ = a.adicionar("terminar o relatório", m.agora()).id
    a.permitir(id_, True, m.agora())
    m.rodar(3)
    assert not cobrancas(m)                                                 # sem vontade, não cobra
    for vez in (1, 2, 3):
        m.pular(COBRANCA_MINIMA_S)
        insistir(b)
        m.rodar(3)
        (post,) = cobrancas(m)
        assert f"{vez}ª vez" in post.titulo and "terminar o relatório" in post.texto
        m.rodar(2)
        assert len(cobrancas(m)) == 1                                       # uma por vez
        b.mischief._on_click(post)
        insistir(b)                                                         # com vontade, mas cedo demais
        m.rodar(2)
        assert not cobrancas(m)
    m.pular(COBRANCA_MINIMA_S)
    m.rodar(3)
    a.marcar_feita(id_, True, m.agora())
    b.notas.sincronizar()
    assert not cobrancas(m)
    m.pular(COBRANCA_MINIMA_S * 3)
    insistir(b)
    m.rodar(3)
    assert not cobrancas(m)


@pytest.mark.parametrize("motivo", ["foco", "tela_cheia", "longe", "sono", "pausa"])
def test_nao_cobra_quando_atrapalha(mundo, motivo):
    m, b = mundo, mundo.b
    b.anotacoes.permitir(b.anotacoes.adicionar("terminar o relatório", m.agora()).id, True, m.agora())
    m.pular(COBRANCA_MINIMA_S)
    insistir(b)
    if motivo == "foco":
        b.lembretes.iniciar_foco(25, m.agora())
    elif motivo == "tela_cheia":
        b.fullscreen = True
    elif motivo == "longe":
        b.idle_seconds = 9999
    elif motivo == "sono":
        b.sleep.asleep = True
    else:
        b.paused = True
    m.rodar(3)
    assert not cobrancas(m) and not b.lembretes.extras and not m.notas


def test_as_broncas_nunca_ofendem():
    from pestinha.core.falas import _GROSSEIRO
    for nivel in notas_ctl.COBRANCAS:
        assert not any(_GROSSEIRO.search(frase) for frase in nivel)
    assert len(notas_ctl.NotasController._bronca("x " * 400, 9)) < 120


# ---------------- janela ----------------

def achar_botao(j, texto):
    j.area.widget()
    return next(b for b in j.findChildren(QPushButton) if b.text() == texto)


def test_janela_oferece_o_lembrete_e_so_cria_com_o_clique(mundo):
    m, b = mundo, mundo.b
    b.open_anotacoes()
    j = b.janela_anotacoes
    j.texto.setText("estou aprendendo violão")
    j.adicionar()
    assert j.faixa.isHidden()
    j.texto.setText("dentista amanhã às 15h")
    j.adicionar()
    assert not j.faixa.isHidden() and "dentista, amanhã às 15:00" in j.pergunta.text()
    achar_botao(j, "Agora não").click()
    assert j.faixa.isHidden() and b.lembretes.agenda.lembretes == []
    j.texto.setText("dentista amanhã às 15h")
    j.adicionar()
    achar_botao(j, "Criar lembrete").click()
    assert [i.texto for i in b.lembretes.agenda.lembretes] == ["dentista"] and "criado" in j.aviso.text()
    m.pular(86400 + 3700)
    m.rodar(3)
    assert [t.texto for t in test_lembretes.avisos(m)] == ["dentista"]      # chega num post-it
    j.close()


def test_janela_libera_explica_e_marca_feito(tmp_path):
    qt = QApplication.instance() or QApplication([])
    mudou = []
    a = Anotacoes(tmp_path / "a.json")
    a.adicionar("terminar o relatório", 1)
    j = JanelaAnotacoes(a, lambda: mudou.append(1))
    assert "só lê as que você marcar" in j.aviso.text()
    j.findChild(QCheckBox).setChecked(True)
    qt.processEvents()
    assert a.legiveis() and mudou and "cobra" in j.aviso.text() and "Falas com IA local" in j.aviso.text()
    achar_botao(j, "Feito").click()
    qt.processEvents()
    assert a.notas[0].feita and not a.legiveis()
    a.permitir(a.notas[0].id, False, 1)
    j._montar()
    assert "só lê as que você marcar" in j.aviso.text()
