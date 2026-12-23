"""Frases: regras de negação, intensidade e pedidos, e a IA local que só devolve o sentimento."""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pytest  # noqa: E402

from pestinha import config  # noqa: E402
from pestinha.core.frases import FORMATO, PEDIDOS, SENTIMENTOS, analisar, ler_resposta, montar_pedido  # noqa: E402
from pestinha.core.palavras import ALVOS, OUVE_S  # noqa: E402
from pestinha.mind.ia_local import Cancelado, OllamaLocal, SemIA  # noqa: E402
from pestinha.mind.motivos import SENTIU, entendeu, ouviu  # noqa: E402
from pestinha.mind.ouvido import Ouvido  # noqa: E402
from pestinha.ui.conversa import JanelaConversa  # noqa: E402
import test_convite  # noqa: E402
import test_falas_ia  # noqa: E402
import test_palavras  # noqa: E402

mundo = test_convite.mundo              # fixtures de outros arquivos
servidor = test_falas_ia.servidor
p = test_palavras.p


class IAFalsa:
    """Responde na hora o que o teste mandar, e guarda o que ouviu."""

    def __init__(self, resposta):
        self.resposta, self.ouviu, self.cancelada = resposta, [], False

    def conversar(self, mensagens, *_a):
        self.ouviu.append(mensagens[-1]["content"])
        if isinstance(self.resposta, Exception):
            raise self.resposta
        return self.resposta

    def cancelar(self):
        self.cancelada = True


def esperar(ouvido):
    fim = time.monotonic() + 5
    while ouvido._resultado is None and time.monotonic() < fim:
        time.sleep(0.005)


# ---------------- regras ----------------

@pytest.mark.parametrize("texto,negadas,pedido", [
    ("não vamos mais passear", {"passear"}, None),
    ("não, vamos passear", set(), None),                     # a vírgula encerra a negação
    ("vai dormir", set(), "dormir"), ("não vai dormir ainda", {"dormir"}, None),
    ("vem brincar comigo", set(), "brincar"), ("bora trabalhar", set(), "trabalhar"),
    ("ontem fui trabalhar", set(), None), ("vou dormir", set(), None), ("", set(), None),
])
def test_negacao_e_pedidos(texto, negadas, pedido):
    achadas, _forca, pediu = analisar(texto)
    assert negadas <= achadas and (negadas or "passear" not in achadas) and pediu == pedido


def test_intensidade():
    assert analisar("muito legal")[1] > analisar("legal")[1] == 1.0 > analisar("um pouco legal")[1]


def test_palavra_negada_desperta_o_avesso_e_nao_aprende(p):
    test_palavras.ensinar(p, "passear", "brincadeira", 6)
    sabia = p.sente("passear").copy()
    assert test_palavras.pico(p, "não vamos passear", "SAD") > 5
    assert test_palavras.pico(p, "não vamos passear", "CHEER") < 5
    assert 'sem "passear"' in ouviu(p)
    assert not p.aconteceu("tristeza") and np.array_equal(p.sente("passear"), sabia)


# ---------------- o que a IA pode dizer ----------------

def test_so_valem_as_opcoes():
    assert ler_resposta({"sentimento": "carinho", "outro": 1}) == "carinho"
    for lixo in (None, [], {}, {"sentimento": "abrir o navegador"}, {"sentimento": ["nada"]}, "nada"):
        with pytest.raises(ValueError):
            ler_resposta(lixo)
    assert set(SENTIU) | {"nada"} == set(SENTIMENTOS) and all(len(v) == len(ALVOS) for v in SENTIMENTOS.values())
    assert montar_pedido("oi")[-1] == {"role": "user", "content": "oi"} and set(PEDIDOS) == {"dormir", "brincar", "trabalhar"}


@pytest.mark.parametrize("sentimento,motor", [("diversao", "CHEER"), ("carinho", "SETTLE"), ("irritacao", "ANGRY"),
                                              ("tristeza", "SAD")])
def test_a_rede_sente_a_frase_e_ela_se_apaga(p, sentimento, motor):
    p.entender([], sentimento)
    maior = 0.0
    for _ in range(int(OUVE_S * 10) + 1):
        p.brain.stimulate({})
        p.brain.step(100)
        p.tick(0.1)
        maior = max(maior, p.brain.motor_activity()[motor])
    assert maior > 5 and p.brain.ouvido is None


def test_a_frase_ensina_menos_que_um_acontecimento(p):
    p.ouvir("dia difícil")
    p.entender(["dia", "dificil"], "tristeza")
    pela_frase = p.sente("dificil")[3]
    p.esquecer()
    p.ouvir("dia difícil")
    p.aconteceu("tristeza")
    assert 0 < pela_frase < p.sente("dificil")[3]
    p.esquecer()
    p.entender(["dia"], "nada")
    assert not p.pesos.any() and p.brain.ouvido is None


def test_ouvido_so_entrega_a_ultima_frase():
    ias = [IAFalsa({"sentimento": "tristeza"}), IAFalsa({"sentimento": "diversao"})]
    fila = iter(ias)
    o = Ouvido(lambda: next(fila))
    o.ouvir("primeira")
    o.ouvir("segunda")
    esperar(o)
    assert ias[0].cancelada and o.tick() == "diversao" and o.tick() is None and not o.pensando


@pytest.mark.parametrize("resposta", [SemIA("fechado"), Cancelado(), {"sentimento": "x"}, {}, 3])
def test_ouvido_sem_resposta_boa_devolve_vazio(resposta):
    o = Ouvido(lambda: IAFalsa(resposta))
    o.ouvir("oi")
    esperar(o)
    assert o.tick() == "" and not o.pensando


def test_o_log_nunca_leva_a_frase(monkeypatch):
    linhas = []
    monkeypatch.setattr("pestinha.mind.ouvido.log", linhas.append)
    o = Ouvido(lambda: IAFalsa(ValueError("meu segredo")))
    o.ouvir("meu segredo")
    esperar(o)
    o.tick()
    assert linhas and "segredo" not in "".join(linhas)


def test_cliente_usa_o_modelo_ja_carregado_mesmo_sem_sobra(servidor, monkeypatch):
    test_falas_ia.memoria_livre(monkeypatch, 0.3)
    servidor.partes = ['{"sentimento": ', '"nada"}']
    servidor.rodando = servidor.tags
    assert OllamaLocal(servidor.porta).conversar(montar_pedido("oi"), FORMATO, {}, 60) == {"sentimento": "nada"}
    assert servidor.pedidos[0]["keep_alive"] == 60


# ---------------- no app ----------------

def test_vem_desligado():
    assert config.DEFAULT_PERMISSIONS["entender_frases"] is False


def test_sem_a_permissao_a_ia_nao_e_chamada(mundo):
    b = mundo.b
    b.perms["entender_frases"] = False
    b.ouvido.nova_ia = lambda: pytest.fail("não podia chamar a IA")
    b.dizer("hoje foi um dia difícil")
    assert not b.ouvido.pensando


def test_no_app_a_frase_vira_sentimento_e_nao_e_gravada(mundo):
    b = mundo.b
    b.perms["entender_frases"] = True
    ia = IAFalsa({"sentimento": "tristeza"})
    b.ouvido.nova_ia = lambda: ia
    b.janela_conversa = j = JanelaConversa(b)
    j.show()
    j.texto.setText("hoje foi um dia difícil")
    j.falar()
    assert "pensando" in j.resposta.text() and not j.texto.text() and ia.ouviu == ["hoje foi um dia difícil"]
    esperar(b.ouvido)
    b.think()
    assert j.resposta.text() == entendeu("tristeza", b.palavras) and b.palavras.sente("dificil")[3] > 0
    b.save()
    assert "hoje" not in json.loads(b.pet_paths.palavras.read_text(encoding="utf-8"))["vistas"]
    ia.resposta = SemIA("fechado")
    b.dizer("dia difícil")
    esperar(b.ouvido)
    b.think()
    assert "Ollama" in j.resposta.text() and "difi" in j.resposta.text()
    b.dizer("oi amigo")
    b.toggle_pause()
    assert not b.ouvido.pensando                             # pausado, a IA para
    j.close()


def test_pedidos_no_app(mundo, monkeypatch):
    b = mundo.b
    b.perms["entender_frases"] = False
    assert "cochilo" in b.dizer("vai dormir") and b.drives.energy <= 0.1
    assert "trabalhar" in b.dizer("vamos trabalhar") and b.mesa.em_pedido
    monkeypatch.setattr(b, "_pode_convidar", lambda *a: False)
    assert "Agora não dá" in b.dizer("vem brincar") and not b.convite.ativo
    monkeypatch.setattr(b, "_pode_convidar", lambda *a: True)
    assert "Foi buscar" in b.dizer("vem brincar") and b.convite.ativo


def test_pedir_para_brincar_vale_mesmo_digitando(mundo):
    b = mundo.b
    b.perms["entender_frases"] = False
    mundo.rodar(1.0)
    b.behavior.mission = None
    b.keyboard_active = True
    agora, cursor = time.monotonic(), (b.pet.body.x + 200, b.bounds()[3] - 50)
    assert not b._pode_convidar(agora, b.bounds(), cursor)
    b.brincar_ate = agora + 60
    assert b._pode_convidar(agora, b.bounds(), cursor)
    b.fullscreen = True
    assert not b._pode_convidar(agora, b.bounds(), cursor)
