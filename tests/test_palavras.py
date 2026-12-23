"""Palavras: a rede associa o que ouviu ao que aconteceu, sem guardar frases nem números."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from PySide6.QtWidgets import QPushButton  # noqa: E402

from pestinha.core.nervous_system import LIFBrain  # noqa: E402
from pestinha.core.palavras import (ALVOS, ATIVOS, CONHECE, ESCUTA_S, OUVE_S, PALAVRAS_MAXIMO, SENTIDO,  # noqa: E402
                                    Palavras, neuronios_de, separar)
from pestinha.mind.motivos import LEMBRA, ouviu  # noqa: E402
from pestinha.ui.conversa import ENSINAR, JanelaConversa  # noqa: E402
import test_convite  # noqa: E402

mundo = test_convite.mundo              # fixture de outro arquivo


@pytest.fixture
def p(tmp_path):
    brain = LIFBrain(seed=1)
    brain.recording = False
    return Palavras(brain, tmp_path / "palavras.json")


def ensinar(p, texto, tipo, vezes=4):
    for _ in range(vezes):
        p.ouvir(texto)
        p.aconteceu(tipo)


def pico(p, texto, motor):
    """O maior disparo do motor enquanto a rede ouve `texto`."""
    p.ouvir(texto)
    maior = 0.0
    for _ in range(int(OUVE_S * 10)):
        p.brain.stimulate({})
        p.brain.step(100)
        p.tick(0.1)
        maior = max(maior, p.brain.motor_activity()[motor])
    return maior


def test_separar_ignora_vazias_acentos_e_tudo_com_numero():
    assert separar("Vamos PASSEAR, não é? Passear!") == ["passear"]
    assert separar("senha abc123 tel 99999 João às 15h") == ["senha", "tel", "joao"]
    assert separar("de 123 ?!") == [] and separar("") == []


def test_mesma_palavra_mesmos_neuronios_e_parecidas_dividem_metade():
    assert neuronios_de("brincar") == neuronios_de("brincar") and len(set(neuronios_de("sol"))) == ATIVOS
    assert len(set(neuronios_de("brincar")) & set(neuronios_de("brincadeira"))) >= ATIVOS // 2
    assert len(set(neuronios_de("brincar")) & set(neuronios_de("chuva"))) <= 1


@pytest.mark.parametrize("tipo,motor", [("brincadeira", "CHEER"), ("carinho", "SETTLE"), ("dispensa", "ANGRY"),
                                        ("tristeza", "SAD")])
def test_a_rede_reage_a_palavra_ensinada_e_nao_a_desconhecida(p, tipo, motor):
    antes = pico(p, "passear", motor)
    p.esquecer()
    ensinar(p, "passear", tipo, vezes=6)
    assert pico(p, "passear", motor) > antes + 4
    p.brain.pool_rate[:] = 0
    assert pico(p, "zebra", motor) < 3


def test_repetir_fixa_e_uma_vez_por_fala(p):
    p.ouvir("bola")
    assert p.aconteceu("brincadeira") and not p.aconteceu("brincadeira")
    uma = p.sente("bola")[0]
    ensinar(p, "bola", "brincadeira", 5)
    assert CONHECE < uma < p.sente("bola")[0] <= 1.0
    ensinar(p, "bola", "dispensa", 8)                       # muda de ideia
    assert p.conhecidas()[0][:2] == ("bola", "FRUSTRATION")


def test_so_aprende_logo_depois_da_fala_e_sem_nada_acontecer_enfraquece(p):
    assert not p.aconteceu("carinho")
    ensinar(p, "bola", "carinho")
    sabia = p.sente("bola")[1]
    p.ouvir("bola")
    p.tick(OUVE_S)
    assert p.brain.ouvido is None and p.fala
    p.tick(ESCUTA_S)
    assert not p.aconteceu("carinho") and 0.8 * sabia < p.sente("bola")[1] < sabia


def test_cabem_muitas_palavras_sem_confundir(p):
    rng = np.random.default_rng(3)
    letras = list("abcdefghijlmnoprstuv")
    palavras = ["".join(rng.choice(letras, 7)) for _ in range(140)]
    tipos = ["brincadeira", "carinho", "dispensa", "tristeza"]
    for _ in range(4):
        for i, palavra in enumerate(palavras[:100]):
            p.ouvir(palavra)
            p.aconteceu(tipos[i % 4])
    certas = sum(int(p.sente(w).argmax()) == i % 4 for i, w in enumerate(palavras[:100]))
    enganos = sum(p.sente(w).max() >= CONHECE for w in palavras[100:])
    assert certas >= 97 and enganos <= 8


def test_limite_e_esquecer(p):
    for i in range(PALAVRAS_MAXIMO + 5):
        p.ouvir("x" + "".join("abcdefghij"[int(d)] for d in str(i + 1000)))
    assert len(p.vistas) == PALAVRAS_MAXIMO
    ensinar(p, "bola", "carinho")
    p.esquecer("bola")
    assert "bola" not in p.vistas and not p.sente("bola").any()
    p.esquecer()
    assert not p.vistas and not p.pesos.any() and p.brain.ouvido is None


def test_grava_palavras_e_nunca_a_frase(p):
    ensinar(p, "vamos passear amanhã, senha 4321", "brincadeira")
    p.salvar()
    texto = p.arquivo.read_text(encoding="utf-8")
    assert "4321" not in json.loads(texto)["vistas"] and "passear amanha" not in texto
    outro = Palavras(LIFBrain(seed=1), p.arquivo)
    assert outro.vistas == p.vistas and np.allclose(outro.pesos, p.pesos, atol=1e-3)


@pytest.mark.parametrize("estrago", ["lixo", "[]", {"pesos": 3}, {"pesos": {"99999999": [0, 0, 0, 0]}},
                                     {"pesos": {"1": [9, 0, 0, 0]}}, {"pesos": {"1": [0]* 3}}, {"vistas": {"bola": "x"}}])
def test_arquivo_estragado_comeca_sem_saber_nada(p, estrago):
    ensinar(p, "bola", "carinho")
    p.salvar()
    if isinstance(estrago, dict):
        estrago = json.dumps({**json.loads(p.arquivo.read_text(encoding="utf-8")), **estrago})
    p.arquivo.write_text(estrago, encoding="utf-8")
    novo = Palavras(LIFBrain(seed=1), p.arquivo)
    assert not novo.vistas and not novo.pesos.any()


def test_sem_fala_a_rede_e_a_de_sempre(p):
    outra = LIFBrain(seed=1)
    assert np.array_equal(outra.W, p.brain.W) and p.brain.N == outra.N and p.brain.ouvido is None


def test_frases():
    assert set(LEMBRA) == set(ALVOS) and {t for _r, t in ENSINAR} <= set(SENTIDO)


# ---------------- no app e na janela ----------------

def test_no_app_carinho_depois_da_fala_ensina_e_dormindo_nao_ouve(mundo, monkeypatch):
    b = mundo.b
    assert "ainda não lembra nada" in b.dizer("passear")
    monkeypatch.setattr(b.pet_state, "caressing", lambda now: True)
    monkeypatch.setattr(b.pet, "isVisible", lambda: True)
    mundo.rodar(0.1)
    b.think()
    assert b.palavras.sente("passear")[1] > CONHECE
    assert "lembra carinho" in b.dizer("vamos passear")
    b.save()
    assert b.pet_paths.palavras.exists()
    b.palavras.esquecer()
    b.sleep.asleep = True
    assert "dormindo" in b.dizer("passear") and not b.palavras.vistas
    b.sleep.asleep = False
    b.toggle_pause()
    assert "pausa" in b.dizer("passear") and not b.palavras.vistas


def test_janela_fala_ensina_e_esquece(mundo):
    b = mundo.b
    j = JanelaConversa(b)
    assert not any(x.isEnabled() for x in j.botoes) and j.tudo.isHidden()
    j.texto.setText("1234")
    j.falar()
    assert j.texto.text() == "1234" and not j.botoes[0].isEnabled()
    for _ in range(3):
        j.texto.setText("vamos passear")
        j.falar()
        j.botoes[0].click()
    assert "Aprendeu" in j.resposta.text() and ouviu(b.palavras).endswith("passear lembra diversão.")
    j.falar()                                               # campo vazio: nada
    j.texto.setText("banho")
    j.falar()
    b.palavras.tick(ESCUTA_S)
    j.botoes[2].click()
    assert "Fale de novo" in j.resposta.text()
    next(x for x in j.findChildren(QPushButton) if x.accessibleName() == "Esquecer a palavra passear").click()
    assert "passear" not in b.palavras.vistas
    j.tudo.click()
    assert not b.palavras.vistas and j.tudo.isHidden()
    j.close()
