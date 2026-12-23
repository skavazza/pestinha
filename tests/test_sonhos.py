"""Sonhos: dormindo, ele revive o dia, fixa o que se repetiu e não mexe o corpo nem estraga o que já sabia."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pytest  # noqa: E402

from pestinha.ajustes import CENAS_SONHO, ESQUECE_SONHO, FORCA_SONHO, REFORCO_SONHO  # noqa: E402
from pestinha.core.nervous_system import LEARN_MAX, LIFBrain  # noqa: E402
from pestinha.core.sonhos import LEMBRANCAS_MAXIMO, SITUACOES, TIPOS, Sonhos  # noqa: E402
from pestinha.mind.motivos import ENQUANTO, SONHOS, sonhando, sonhou  # noqa: E402
import test_convite  # noqa: E402
import test_monitor  # noqa: E402

mundo = test_convite.mundo
monitor = test_monitor.monitor          # fixtures de outros arquivos


@pytest.fixture
def s(tmp_path):
    return Sonhos(LIFBrain(seed=1), tmp_path / "sonhos.json", False)


def dormir(s, passos=400):
    """Dorme até o sonho acabar. Devolve o que ele mudou e as cenas que passaram."""
    cenas = []
    for _ in range(passos):
        fim = s.tick(0.1, True, 1.0, 1.0)
        if s.cena is not None and (not cenas or cenas[-1] is not s.cena):
            cenas.append(s.cena)
        if fim:
            return fim, cenas
    return None, cenas


def ensinar(s, canal, valor):
    novo = s.brain.learned.copy()
    novo[s.brain.sensory_names.index(canal), 0] += valor
    s.brain.reescrever(novo)


def sabe(s, canal):
    return s.brain.learned[s.brain.sensory_names.index(canal), 0]


def test_repetido_fica_mais_forte_e_o_que_houve_uma_vez_afrouxa(s):
    s.lembrar("carinho", {"CARESS": 1, "WEB": 1}, 0)
    s.lembrar("carinho", {"CARESS": 1, "PLAY": 1}, 100)
    for canal in ("CARESS", "WEB"):
        ensinar(s, canal, 0.01)
    assert dormir(s)[0] == (1, 1)
    assert sabe(s, "CARESS") == pytest.approx(0.01 * REFORCO_SONHO)
    assert sabe(s, "WEB") == pytest.approx(0.01 * ESQUECE_SONHO)


def test_o_que_ja_sabia_nao_muda_e_sonhar_de_novo_nao_repete(s):
    ensinar(s, "SOUND", 0.03)
    s.base = s.brain.learned.copy()
    s.lembrar("dispensa", {"SOUND": 1}, 0)
    assert dormir(s)[0] == (0, 0) and sabe(s, "SOUND") == pytest.approx(0.03)
    ensinar(s, "SOUND", 0.01)                       # uma vez só, mas combina com o que ele já sabia
    s.lembrar("carinho", {"SOUND": 1}, 100)
    s.tick(0.1, False, 1, 1)
    dormir(s)
    assert sabe(s, "SOUND") == pytest.approx(0.03 + 0.01 * REFORCO_SONHO)
    antes = s.brain.learned.copy()
    s.tick(0.1, False, 1, 1)
    assert dormir(s) == (None, []) and np.array_equal(antes, s.brain.learned)      # sem lembranças, sem sonho


def test_aprendizado_nunca_passa_do_limite(s):
    for i in range(20):
        ensinar(s, "CARESS", 0.02)
        for k in range(2):
            s.lembrar("carinho", {"CARESS": 1}, i * 1000 + k * 100)
        dormir(s)
        s.tick(0.1, False, 1, 1)
    assert sabe(s, "CARESS") == pytest.approx(LEARN_MAX)


def test_acordar_no_meio_nao_muda_nada_e_guarda_o_dia(s):
    s.lembrar("carinho", {"CARESS": 1}, 0)
    ensinar(s, "CARESS", 0.01)
    for _ in range(15):
        s.tick(0.1, True, 1.0, 1.0)
    assert s.cena is not None
    s.tick(0.1, False, 1.0, 1.0)
    assert s.cena is None and s.sentidos() is None and len(s.dia) == 1
    assert sabe(s, "CARESS") == pytest.approx(0.01)
    assert dormir(s)[0] is not None


def test_sonhar_nao_gasta_os_sentidos(s):
    s.lembrar("castigo", {"PRESO": 1}, 0)
    s.brain.p[:] = 0.9
    for _ in range(12):
        s.tick(0.1, True, 1.0, 5.0)
    s.brain.p[:] = 0.2
    s.tick(0.1, False, 1.0, 5.0)
    assert (s.brain.p >= 0.9).all()


def test_mesmo_acontecimento_e_uma_lembranca_e_ha_limites(s):
    for i in range(50):
        s.lembrar("carinho", {"CARESS": i / 50, "WEB": 0.1, "NAO_EXISTE": 1}, i * 0.1)
    assert s.dia == [{"tipo": "carinho", "sentidos": {"CARESS": 0.98}}]
    for i in range(LEMBRANCAS_MAXIMO * 2):
        s.lembrar(TIPOS[i % 4], {SITUACOES[i % 5]: 1}, 1000 + i * 100)
    assert len(s.dia) == LEMBRANCAS_MAXIMO
    _, cenas = dormir(s)
    assert len(cenas) == CENAS_SONHO


def test_volta_ao_reabrir(s):
    ensinar(s, "CARESS", 0.02)
    s.lembrar("brincadeira", {"TOY_NEAR": 1}, 0)
    s.base = s.brain.learned.copy()
    s.salvar()
    outro = Sonhos(LIFBrain(seed=1), s.arquivo, True)
    assert outro.dia == s.dia and np.allclose(outro.base, s.base)
    novo = Sonhos(LIFBrain(seed=1), s.arquivo, False)        # rede nova: lembranças velhas não servem
    assert novo.dia == [] and not novo.base.any()


@pytest.mark.parametrize("estrago", [
    "lixo", "[]", "{}", {"base": 3}, {"base": {"CARESS": [9, 0, 0, 0]}}, {"base": {"CARESS": [0]}},
    {"dia": [{"tipo": "carinho"}]}, {"dia": [{"tipo": [], "sentidos": 3}]}, {"dia": 5},
    {"dia": [{"tipo": "carinho", "sentidos": {"CARESS": "x"}}]}])
def test_arquivo_estragado_nao_derruba_nem_mexe_na_rede(s, estrago):
    s.salvar()
    if isinstance(estrago, dict):
        estrago = json.dumps({**json.loads(s.arquivo.read_text(encoding="utf-8")), **estrago})
    s.arquivo.write_text(estrago, encoding="utf-8")
    novo = Sonhos(LIFBrain(seed=1), s.arquivo, True)
    assert novo.dia == [] and not novo.base.any()


def test_frases_cobrem_tudo():
    assert set(SONHOS) == set(TIPOS) and set(ENQUANTO) == set(SITUACOES)
    assert sonhando({"tipo": "carinho", "sentidos": {"WEB": 0.9, "WORK": 0.4}}) == \
        "Sonhando com o seu carinho, enquanto você navegava."
    assert sonhando({"tipo": "castigo", "sentidos": {}}) == "Sonhando com o cantinho do castigo."
    assert sonhou(1, 3) == "reviu o dia e reforçou 1 ligação e enfraqueceu 3 ligações"
    assert "nada mudou" in sonhou(0, 0)


# ---------------- no app ----------------

def pensar(mundo, segundos, ate=lambda: False):
    """Corpo e rede juntos: a fixture sozinha só avança o corpo."""
    for _ in range(int(segundos * 10)):
        mundo.rodar(0.1)
        mundo.b.think()
        if ate():
            return True
    return False


def adormecer(b, monkeypatch):
    b.drives.energy = 0.05
    b.sleep.asleep = True
    monkeypatch.setitem(b.prof, "sonho_espera", 1.0)
    monkeypatch.setitem(b.prof, "sonho_cena", 3.0)


def test_no_app_a_rede_sente_a_cena_e_o_corpo_nao(mundo, monkeypatch):
    b = mundo.b
    for i in range(2):
        b.sonhos.lembrar("dispensa", {"DISMISS": 1.0, "WEB": 1.0}, i * 100)
    adormecer(b, monkeypatch)
    insatisfacao = b.protest.grievance
    aprendido = b.brain.learned.copy()
    assert pensar(mundo, 3, lambda: b.sonhos.cena is not None)
    raiva = 0.0
    for _ in range(20):
        pensar(mundo, 0.1)
        if b.sonhos.cena is None:
            break
        assert b.intensities["DISMISS"] == pytest.approx(FORCA_SONHO)
        raiva = max(raiva, b.brain.pool_rates()["FRUSTRATION"])
        assert not any(b._motores().values()) and b.pet_state.sonho == "dispensa"
    assert raiva > 1.0                                      # os neurônios revivem a cena
    assert b.protest.grievance <= insatisfacao and np.array_equal(aprendido, b.brain.learned)


def test_no_app_o_sonho_termina_e_e_contado(mundo, monkeypatch):
    b = mundo.b
    b.sonhos.lembrar("carinho", {"CARESS": 1.0}, 0)
    adormecer(b, monkeypatch)
    assert pensar(mundo, 8, lambda: b.sonhos.sonhou)
    assert b.sonhos.dia == [] and b.pet_state.sonho is None


def test_carinho_acordado_vira_lembranca_mas_dormindo_nao(mundo, monkeypatch):
    b = mundo.b
    monkeypatch.setattr(b.castigo, "punicao", lambda now: 1.0)
    adormecer(b, monkeypatch)
    pensar(mundo, 0.3)
    assert b.sonhos.dia == []
    b.sleep.asleep, b.drives.energy = False, 1.0
    pensar(mundo, 0.3)
    assert [x["tipo"] for x in b.sonhos.dia] == ["carinho"]


def test_monitor_e_pet_mostram_o_sonho_e_o_app_grava(monitor):
    app = monitor.app
    app.sonhos.lembrar("carinho", {"CARESS": 1.0, "WEB": 1.0}, 0)
    app.pet_state.emotion = "dormindo"
    antes = monitor.grab().toImage()
    app.sleep.asleep = True
    app.sonhos.tick(1.0, True, 0.0, 9.0)
    assert app.sonhos.cena is not None and monitor.grab().toImage() != antes
    for tipo in TIPOS:
        app.pet_state.sonho = tipo
        assert not app.pet.grab().isNull()
    app.save()
    assert app.pet_paths.sonhos.exists()
