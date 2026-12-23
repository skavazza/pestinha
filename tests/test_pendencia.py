"""Pendência: o peso das tarefas em aberto, o que ele faz na rede de cada pet, a cobrança e o alívio."""
import datetime
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pytest  # noqa: E402
from PySide6.QtWidgets import QApplication, QCheckBox  # noqa: E402

from pestinha import config  # noqa: E402
from pestinha.ajustes import COBRANCA_RECUPERA_S, LIMIAR_COBRAR_HZ, LIMIAR_SENTAR_HZ  # noqa: E402
from pestinha.core import pendencia  # noqa: E402
from pestinha.core.anotacoes import Anotacoes, Nota  # noqa: E402
from pestinha.core.nervous_system import LIFBrain  # noqa: E402
from pestinha.mind import notas_ctl  # noqa: E402
from pestinha.paths import Paths  # noqa: E402
from pestinha.ui.anotacoes import JanelaAnotacoes  # noqa: E402
import test_lembretes  # noqa: E402
from test_sonhos import pensar  # noqa: E402

mundo = test_lembretes.mundo            # fixture de outro arquivo
AGORA = datetime.datetime(2026, 3, 10, 14, 0).timestamp()       # terça-feira
HORA = 3600.0


def nota(texto="terminar o relatório", quando=AGORA, **campos):
    return Nota(texto, texto, quando, pode_ler=True, **campos)


# ---------------- o peso ----------------

def test_peso_cresce_com_a_idade_o_prazo_e_a_importancia():
    assert pendencia.peso(nota(), AGORA) < pendencia.peso(nota(), AGORA + 24 * HORA) == pendencia.peso(nota(), AGORA + 999 * HORA)
    com_prazo = nota("terminar o relatório sexta às 18h")
    pesos = [pendencia.peso(com_prazo, AGORA + h * HORA) for h in (0, 24, 60, 74, 76, 200)]
    assert pesos == sorted(pesos) and pesos[0] < pesos[2] < pesos[-1] == 1.0
    assert pendencia.peso(nota(importante=True), AGORA) > pendencia.peso(nota(), AGORA)


def test_o_prazo_conta_do_dia_em_que_a_nota_foi_escrita():
    amanha = nota("pagar a luz amanhã às 15h")
    assert pendencia.prazo(amanha) == AGORA + 25 * HORA
    assert pendencia.peso(amanha, AGORA + 49 * HORA) == 1.0                 # já passou: não vira outro "amanhã"
    assert pendencia.prazo(nota()) is None


def test_so_tarefas_pesam_e_juntas_pesam_mais():
    assert pendencia.sentida([], AGORA) == pendencia.sentida([nota("estou aprendendo violão")], AGORA) == 0.0
    uma, duas = pendencia.sentida([nota()], AGORA), pendencia.sentida([nota(), nota("pagar a luz")], AGORA)
    assert 0 < uma < duas <= 1.0


def test_cobrar_alivia_e_volta_aos_poucos():
    logo = [nota(cobrancas=1, cobrada=AGORA), nota("pagar a luz")]
    assert pendencia.sentida(logo, AGORA) == 0.0
    meio, cheio = (pendencia.sentida(logo, AGORA + COBRANCA_RECUPERA_S * f) for f in (0.5, 1.0))
    assert 0 < meio < cheio
    assert pendencia.mais_urgente(logo, AGORA + 60).texto == "pagar a luz"  # a vez é da outra
    assert pendencia.sentida([nota(cobrancas=1, cobrada=AGORA + 9e6)], AGORA) > 0       # o relógio voltou


def test_recem_liberada_nao_e_cobrada_na_hora_e_a_urgente_vem_primeiro():
    assert pendencia.sentida([nota(cobrada=AGORA)], AGORA) == 0.0
    assert pendencia.mais_urgente([nota(), nota("pagar a luz", importante=True)], AGORA).texto == "pagar a luz"
    assert pendencia.mais_urgente([], AGORA) is None


# ---------------- importante ----------------

def test_importante_e_guardado_e_proibir_esquece(tmp_path):
    a = Anotacoes(tmp_path / "a.json")
    id_ = a.adicionar("terminar o relatório", 1).id
    assert not a.alterar(id_, importante=True)
    a.permitir(id_, True, 2)
    a.alterar(id_, importante=True)
    assert Anotacoes(a.arquivo).notas[0].importante
    a.permitir(id_, False, 3)
    assert "importante" not in a.arquivo.read_text(encoding="utf-8")


@pytest.mark.parametrize("extra", [{}, {"importante": "sim"}, {"importante": 1}, {"importante": None}])
def test_nota_de_antes_continua_liberada(tmp_path, extra):
    antiga = {"texto": "a", "quando": 1, "pode_ler": True, "feita": False, "falas": [], "cobrancas": 0, "cobrada": 1, "gosto": 0}
    (tmp_path / "a.json").write_text(json.dumps([{**antiga, **extra}]), encoding="utf-8")
    (n,) = Anotacoes(tmp_path / "a.json").notas
    assert n.pode_ler and not n.importante


def test_janela_marca_importante_e_mostra_o_prazo(tmp_path):
    qt = QApplication.instance() or QApplication([])
    a = Anotacoes(tmp_path / "a.json")
    a.permitir(a.adicionar("terminar o relatório amanhã às 15h", datetime.datetime.now().timestamp()).id, True, 1)
    j = JanelaAnotacoes(a, lambda: None)
    next(c for c in j.findChildren(QCheckBox) if c.text() == "Importante").setChecked(True)
    qt.processEvents()
    assert a.notas[0].importante
    assert any("prazo amanhã às 15:00" in r.text() for r in j.findChildren(type(j.aviso)))
    a.marcar_feita(a.notas[0].id, True, 2)
    j._montar()
    qt.sendPostedEvents(None, 52)                                           # apaga de vez a lista antiga
    assert not [c for c in j.findChildren(QCheckBox) if c.text() == "Importante"]


# ---------------- a rede ----------------

def media(pet, sentidos, segundos=5):
    dados = config.load_pet(Paths(root=ROOT), pet)
    b = LIFBrain(seed=dados["seed"], temperament=dados["temperamento"])
    soma = dict.fromkeys(b.motor_names, 0.0)
    for k in range(segundos * 10):
        b.stimulate(sentidos)
        b.step(100)
        if k >= 20:
            for m, hz in b.motor_activity().items():
                soma[m] += hz / (segundos * 10 - 20)
    return soma


@pytest.mark.parametrize("pet", ["bryan", "jorge", "kraken"])
def test_a_pendencia_faz_a_rede_querer_cobrar(pet):
    navegando = {"WEB": 0.8, "TYPING": 0.3}
    assert media(pet, navegando)["COBRAR"] < 2.0 < LIMIAR_COBRAR_HZ
    assert media(pet, {**navegando, "PENDENCIA": 1.0})["COBRAR"] > LIMIAR_COBRAR_HZ + 3
    trabalhando = media(pet, {"WORK": 1.0, "TYPING": 0.6, "PENDENCIA": 0.35})["COBRAR"]
    assert trabalhando < LIMIAR_COBRAR_HZ - 1                               # você já está trabalhando: ele espera mais
    assert media(pet, {"WEB": 0.5, "ALIVIO": 0.7})["CHEER"] > 5.0


def test_cada_um_reage_do_seu_jeito():
    pesada = {"WEB": 0.8, "TYPING": 0.3, "PENDENCIA": 1.0}
    kraken, jorge = media("kraken", pesada), media("jorge", pesada)
    assert kraken["SENTAR"] > LIMIAR_SENTAR_HZ > jorge["SENTAR"]            # um vai trabalhar...
    assert jorge["ANGRY"] > kraken["ANGRY"] + 1.0                           # ...o outro se irrita


# ---------------- no app ----------------

def liberar(m, texto="terminar o relatório", ha=48 * HORA):
    a = m.b.anotacoes
    id_ = a.adicionar(texto, m.agora() - ha).id
    a.permitir(id_, True, m.agora() - ha)
    m.b.notas.sincronizar()
    return id_


def test_a_cobranca_nasce_da_rede(mundo, monkeypatch):
    monkeypatch.setattr(notas_ctl, "COBRANCA_FIRME_S", 2.0)
    m, b = mundo, mundo.b
    liberar(m)
    assert pensar(m, 15, lambda: b.notas.anotacoes.legiveis()[0].cobrancas == 1)
    assert b.motivos.texto == "Cobrou uma tarefa: há tarefa sua em aberto."
    pensar(m, 0.2)
    assert b.intensities["PENDENCIA"] < 0.05                                # desabafou


def test_dormindo_ou_preso_a_pendencia_nao_pesa(mundo):
    m, b = mundo, mundo.b
    liberar(m)
    pensar(m, 0.1)
    assert b.intensities["PENDENCIA"] > 0.5
    b.sleep.asleep = True
    b.think()
    assert b.intensities["PENDENCIA"] == 0.0


def test_terminar_alivia_e_apagar_nao(mundo):
    m, b = mundo, mundo.b
    id_ = liberar(m)
    antes = b.humor.valor
    b.anotacoes.marcar_feita(id_, True, m.agora())
    b.notas.sincronizar()
    assert b.humor.valor > antes and b.senses.pulse["ALIVIO"] == 1.0 and b.notas.pendencia(m.agora()) == 0.0
    b.senses.pulse["ALIVIO"], antes = 0.0, b.humor.valor
    b.notas.sincronizar()                                                   # uma vez só
    outra = liberar(m, "pagar a luz")
    b.anotacoes.remover(outra)
    b.notas.sincronizar()
    assert b.senses.pulse["ALIVIO"] == 0.0 and b.humor.valor == antes
