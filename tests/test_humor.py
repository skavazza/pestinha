"""Humor: dura horas, tem limite, muda de leve a rede e não apaga a personalidade nem o que ele aprendeu."""
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pytest  # noqa: E402

from pestinha import config  # noqa: E402
from pestinha.ajustes import FORCA_HUMOR, SONO_CURA_HUMOR  # noqa: E402
from pestinha.core.humor import ACONTECIMENTOS, EFEITO, NOMES, Humor, faixa_de  # noqa: E402
from pestinha.core.nervous_system import LIFBrain  # noqa: E402
import test_convite  # noqa: E402
import test_monitor  # noqa: E402

mundo = test_convite.mundo
monitor = test_monitor.monitor          # fixtures de outros arquivos
DURA = 4 * 3600.0


@pytest.fixture
def h(tmp_path):
    return Humor(tmp_path / "humor.json", DURA)


def test_dura_horas_e_volta_ao_normal(h):
    for _ in range(4):
        h.aconteceu("brincadeira")
    inicio = h.valor
    h.tick(3600, DURA)
    assert h.valor > 0.7 * inicio
    h.tick(14 * 3600, DURA)
    assert abs(h.valor) < 0.05


@pytest.mark.parametrize("nome", ACONTECIMENTOS)
def test_nenhum_acontecimento_passa_do_limite(h, nome):
    antes = 0.0
    for _ in range(3000):
        h.aconteceu(nome)
    assert abs(h.valor) <= 1.0 and (h.valor - antes) * ACONTECIMENTOS[nome][0] > 0
    h.aconteceu(nome, 1e6)
    assert abs(h.valor) <= 1.0


def test_dormir_desfaz_parte_do_dia_ruim(h):
    h.valor = -0.5
    h.aconteceu("sono")
    assert -0.5 * (1 - SONO_CURA_HUMOR) <= h.valor < 0


def test_mudar_de_faixa_so_e_noticia_quando_algo_aconteceu(h):
    h.aconteceu("brincadeira")
    assert not h.tick(0.1, DURA) and h.faixa == 0           # uma vez só não muda o dia
    h.aconteceu("brincadeira")
    assert h.tick(0.1, DURA) and h.faixa == 1 and h.causa == "você brincou com ele"
    assert not h.tick(0.1, DURA)
    assert not h.tick(10 * 3600, DURA) and h.faixa == 0     # passou com o tempo


def test_nao_pisca_no_limite(h):
    h.valor = 0.21
    assert not h.tick(0.1, DURA) and h.faixa == 0
    h.valor = 0.3
    assert h.tick(0.1, DURA)
    h.valor = 0.19
    assert not h.tick(0.1, DURA) and h.faixa == 1


def test_toda_faixa_tem_nome():
    assert {faixa_de(v / 100) for v in range(-100, 101)} == set(NOMES)


def test_tempo_fechado_conta(h):
    h.valor = 0.6
    h.salvar()
    dados = json.loads(h.arquivo.read_text(encoding="utf-8"))
    assert Humor(h.arquivo, DURA).valor == pytest.approx(0.6, abs=0.01)
    h.arquivo.write_text(json.dumps({**dados, "salvo_em": time.time() - DURA}), encoding="utf-8")
    assert Humor(h.arquivo, DURA).valor == pytest.approx(0.6 / 2.718, abs=0.01)


@pytest.mark.parametrize("conteudo", ["lixo", "[]", "{}", '{"valor": 9, "salvo_em": 1}', '{"valor": "x", "salvo_em": 1}',
                                      '{"valor": 0.5}', '{"valor": 0.5, "salvo_em": NaN}'])
def test_arquivo_estragado_e_humor_normal(tmp_path, conteudo):
    (tmp_path / "h.json").write_text(conteudo, encoding="utf-8")
    assert Humor(tmp_path / "h.json", DURA).valor == 0.0


def test_com_a_personalidade_nunca_sai_da_faixa_medida(h):
    menor, maior = min(config.GANHO_DO_NIVEL.values()), max(config.GANHO_DO_NIVEL.values())
    for h.valor in (-1.0, 0.0, 1.0):
        for nivel in config.GANHO_DO_NIVEL:
            ganhos = config.ganhos_da_rede({t[0]: nivel for t in config.TRACOS}, h.ganhos())
            assert set(ganhos) == set(EFEITO) and all(menor <= g <= maior for g in ganhos.values())
    h.valor = 1.0
    neutro = config.ganhos_da_rede({t[0]: 0 for t in config.TRACOS}, h.ganhos())
    assert neutro["PLAYFUL"] == pytest.approx(1 + FORCA_HUMOR) and neutro["GLOOM"] == pytest.approx(1 - FORCA_HUMOR)


def test_humor_muda_a_brincadeira_e_a_irritacao(h):
    def alegria_e_raiva(valor):
        h.valor, saida = valor, []
        for sentidos, motor in (({"BOREDOM": 0.6, "TOY_NEAR": 1}, "CHEER"), ({"INCOMODO": 0.6, "POKE": 0.3}, "ANGRY")):
            b = LIFBrain(seed=7)
            b.recording = False
            b.ajustar(h.ganhos())
            soma = 0.0
            for i in range(80):
                b.stimulate(sentidos)
                b.step(100)
                soma += b.motor_activity()[motor] * (i >= 30)
            saida.append(soma)
        return saida
    (alegre, bravo), (alegre_ruim, bravo_ruim) = alegria_e_raiva(1.0), alegria_e_raiva(-1.0)
    assert alegre > alegre_ruim * 1.15 and bravo_ruim > bravo * 1.15


# ---------------- no app ----------------

def pensar(mundo, segundos):
    for _ in range(int(segundos * 10)):
        mundo.rodar(0.1)
        mundo.b.think()


def test_no_app_a_rede_acompanha_e_guarda_o_aprendido(mundo):
    b = mundo.b
    pesos, aprendido = b.brain.W.copy(), b.brain.learned.copy()
    for _ in range(5):
        b.humor.aconteceu("brincadeira")
    pensar(mundo, 0.2)
    assert not np.array_equal(pesos, b.brain.W) and np.array_equal(aprendido, b.brain.learned)
    assert b.pet_state.affect[0] > b.emotion.valence        # aparece de leve no rosto
    b.humor.valor = 0.0
    pensar(mundo, 0.2)
    assert np.allclose(pesos, b.brain.W)                    # voltou exatamente a quem era


def test_no_app_acontecimentos_chegam_ao_humor(mundo, monkeypatch):
    b, vistos = mundo.b, []
    monkeypatch.setattr(b.humor, "aconteceu", lambda nome, vezes=1.0: vistos.append(nome))
    b.convite.comecar(mundo.agora(), "MUSIC")
    assert mundo.esperar()
    b.ball.dragging = True
    mundo.rodar(0.1)
    b.ball.dragging = False
    b._atualizar_humor(0.1, True)
    b.intensities = {"INCOMODO": 1.0}
    b._atualizar_humor(0.1, False)
    b.castigo.dentro = True
    b._contar_castigo(False, {})
    b.castigo.dentro = False
    b.sleep.asleep, b.drives.energy = True, 1.0
    b.think()
    assert not b.asleep
    monkeypatch.setattr(b.lembretes, "visto", lambda coisa: None)
    monkeypatch.setattr(b.mischief_ctl, "on_dismissed", lambda *a: None)
    b.on_dismissed(SimpleNamespace(aviso=object()), 1.0)    # aviso que você pediu: não conta
    b.on_dismissed(SimpleNamespace(aviso=None), 1.0)
    assert vistos == ["brincadeira", "carinho", "incomodo", "castigo", "sono", "dispensa"]


def test_monitor_mostra_o_humor_e_o_app_grava(monitor, monkeypatch):
    textos, escrever = [], monitor._texto               # sem fontes no teste, comparar pixels não vê o texto
    monkeypatch.setattr(monitor, "_texto", lambda p, area, texto, *a, **k: (textos.append(texto),
                                                                            escrever(p, area, texto, *a, **k)))
    monitor.app.humor.valor, monitor.app.humor.faixa = 0.7, 2
    monitor.grab()
    assert "humor muito bom (+0.70)" in textos
    monitor.app.save()
    assert Humor(monitor.app.pet_paths.humor, DURA).valor == pytest.approx(0.7, abs=0.01)
