"""O porquê de cada ação: o motivo vem das ligações da rede, e o monitor mostra a última ação com ele."""
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pytest  # noqa: E402

from pestinha.core.nervous_system import INTER_SPEC, MOTOR_SPEC, SENSORY_SPEC, LIFBrain  # noqa: E402
from pestinha.core.porque import caminho  # noqa: E402
from pestinha.mind.motivos import CAUSAS, SENTIMENTOS, frase  # noqa: E402
from pestinha.ui.monitor import ha_quanto_tempo  # noqa: E402
from test_monitor import monitor  # noqa: E402,F401  (o app inteiro com o monitor aberto)


def sentindo(segundos=4, **sentidos):
    brain = LIFBrain(seed=1)
    for _ in range(int(segundos * 10)):
        brain.stimulate(sentidos)
        brain.step(100)
    return brain


@pytest.mark.parametrize("alvo, sentidos, esperado", [
    ("WANDER", {"WEB": 1.0}, ["WANDER", "CURIOUS", "WEB"]),
    ("SENTAR", {"WORK": 1.0}, ["SENTAR", "FOCUS", "WORK"]),
    ("CHEER", {"CARESS": 1.0, "TOY_NEAR": 0.2}, ["CHEER", "PLAYFUL", "CARESS"]),
    ("ANGRY", {"INCOMODO": 1.0}, ["ANGRY", "FRUSTRATION", "INCOMODO"]),
    ("TRAVESSURA", {"BOREDOM": 1.0}, ["TRAVESSURA", "BOREDOM"]),
    ("CANTO", {"LONELY": 1.0}, ["CANTO", "GLOOM", "LONELY"]),
])
def test_o_caminho_chega_ao_sentido_que_causou(alvo, sentidos, esperado):
    assert caminho(sentindo(**sentidos), alvo) == esperado


def test_contra_mostra_o_que_freou():
    trilha = caminho(sentindo(TOY_NEAR=1.0, BOREDOM=1.0), "SENTAR", contra=True)
    assert trilha[1] in ("PLAYFUL", "CURIOUS") and trilha[-1] in ("TOY_NEAR", "BOREDOM")


def test_rede_quieta_nao_inventa_motivo():
    trilha = caminho(sentindo(), "WANDER")
    assert trilha == ["WANDER"]
    assert frase("Foi passear", trilha) == "Foi passear, sem um motivo forte na rede."


def test_frases():
    assert frase("Foi passear", ["WANDER", "CURIOUS", "WEB"]) == \
        "Foi passear: estava curioso, porque você estava navegando."
    assert frase("Aprontou", ["TRAVESSURA", "BOREDOM"]) == "Aprontou: não tinha nada para fazer."
    assert frase("Chutou", ["PLAYFUL"]) == "Chutou: queria brincar."


def test_toda_populacao_tem_palavras():
    assert set(CAUSAS) == set(SENSORY_SPEC)
    assert set(SENTIMENTOS) == {spec[0] for spec in INTER_SPEC}


def test_toda_acao_aponta_para_uma_populacao_que_existe():
    nomes = {spec[0] for spec in (*INTER_SPEC, *MOTOR_SPEC)}
    achados = 0
    for arquivo in ("app.py", "body/behavior.py", "controle/interacao.py"):
        for no in ast.walk(ast.parse((ROOT / "pestinha" / arquivo).read_text(encoding="utf-8"))):
            if isinstance(no, ast.Call) and getattr(no.func, "attr", "") in ("agiu", "ao_agir"):
                for texto in (n.value for a in no.args for n in ast.walk(a) if isinstance(n, ast.Constant)):
                    if isinstance(texto, str) and texto.isupper():
                        achados += 1
                        assert texto in nomes, texto
    assert achados > 10


@pytest.mark.parametrize("segundos, texto", [
    (0, "agora"), (12.4, "há 12 s"), (190, "há 3 min"), (7300, "há 2 h")])
def test_ha_quanto_tempo(segundos, texto):
    assert ha_quanto_tempo(segundos) == texto


def test_monitor_mostra_a_ultima_acao(monitor):  # noqa: F811
    app = monitor.app
    antes = monitor.grab().toImage()
    app.agiu("Dormiu", causa="a energia caiu para 17%")
    assert app.motivos.texto == "Dormiu: a energia caiu para 17%."
    assert monitor.grab().toImage() != antes


def test_cutucada_e_passeio_chegam_ao_monitor(monitor):  # noqa: F811
    app = monitor.app
    app.pet.body.grounded = True
    app.poke_reflex(50.0)
    assert app.motivos.texto == "Deu um pulo: você cutucou."
    app.behavior.emotion = "curioso"
    app.behavior.toy = None
    app.behavior._pick_target((300, 300), 0, 800)
    assert app.motivos.texto.startswith("Chegou perto do cursor")
