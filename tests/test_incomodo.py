"""Incômodo: insistir (cutucar, segurar, arremessar, acordar) frustra; brincar não, e carinho acalma."""
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pytest  # noqa: E402

from pestinha import config  # noqa: E402
from pestinha.ajustes import INSISTENCIA_MAXIMA  # noqa: E402
from pestinha.core.nervous_system import MOTORES_NOVOS, SENSORY_SPEC, SENTIDOS_NOVOS, LIFBrain  # noqa: E402
from pestinha.paths import Paths  # noqa: E402
from pestinha.sense import senses  # noqa: E402

PETS = ("bryan", "jorge", "kraken")
# Quais conexões cada pet tinha antes deste sentido existir. Se mudar, ele virou outro "indivíduo".
CONEXOES = {"bryan": "f6e5bbd7f67fa5fa", "jorge": "2e8b6dcb1c2e46e0", "kraken": "2680e18a05d27106"}


def cerebro(pet):
    d = config.load_pet(Paths(root=ROOT), pet)
    return LIFBrain(seed=d["seed"], temperament=d["temperamento"])


@pytest.fixture
def relogio(monkeypatch):
    agora = [0.0]
    monkeypatch.setattr(senses, "time", SimpleNamespace(monotonic=lambda: agora[0]))
    return agora


def viver(relogio, s, segundos, cada_segundo=lambda: None, carinho=False, cerebro=None):
    """Passa o tempo; devolve o último INCOMODO e quantas vezes a frustração disparou."""
    disparos = 0
    for k in range(int(segundos * 10)):
        if k % 10 == 0:
            cada_segundo()
        relogio[0] += 0.1
        sentidos = s.update("PROGRAMMING", 0.0, {}, caressing=carinho)
        if cerebro is not None:
            cerebro.stimulate(sentidos)
            cerebro.step(100)
            p = cerebro.pool("FRUSTRATION")
            disparos += int(np.stack(list(cerebro.raster)[-10:])[:, p["start"]:p["start"] + p["n"]].sum())
    return sentidos["INCOMODO"], disparos


@pytest.mark.parametrize("pet", PETS)
def test_o_sentido_novo_nao_muda_quem_ele_e(pet):
    b = cerebro(pet)
    antigos = np.concatenate([np.arange(p["start"], p["start"] + p["n"])
                              for p in b.pools if p["name"] not in SENTIDOS_NOVOS | MOTORES_NOVOS])
    conexoes = np.packbits(b.W_base[np.ix_(antigos, antigos)] != 0).tobytes()
    assert hashlib.sha256(conexoes).hexdigest()[:16] == CONEXOES[pet]


def test_sentidos_novos_ficam_no_fim():
    assert set(list(SENSORY_SPEC)[-len(SENTIDOS_NOVOS):]) == SENTIDOS_NOVOS


@pytest.mark.parametrize("pet", PETS)
def test_brincar_nao_frustra_e_insistir_frustra(relogio, pet):
    for cutucadas, frustra in ((3, False), (15, True)):
        s, b = senses.ComputerSenses(), cerebro(pet)
        b.recording = True
        restam = iter(range(cutucadas))
        _nivel, disparos = viver(relogio, s, 15, lambda: next(restam, None) is not None and s.poke(), cerebro=b)
        assert (disparos > 50) if frustra else (disparos < 20), (cutucadas, disparos)     # ruído da rede: 0 a 5


def test_segurar_arremessar_e_acordar_incomodam(relogio):
    s = senses.ComputerSenses()
    s.set_dragging(True)
    assert viver(relogio, s, 5)[0] == 0.0                       # segurar um pouco, tudo bem
    assert viver(relogio, s, 15)[0] > 0.2
    s = senses.ComputerSenses()
    s.thrown(1.0)
    s.thrown(1.0)
    assert viver(relogio, s, 0.1)[0] == 0.0
    s.thrown(1.0)
    assert viver(relogio, s, 0.1)[0] > 0.0
    s = senses.ComputerSenses()
    s.poke()
    s.acordado()
    assert viver(relogio, s, 0.1)[0] > 0.0                      # acordar incomoda já na primeira


def test_passa_sozinho_e_mais_rapido_com_carinho(relogio):
    for carinho, segundos in ((False, 25), (True, 5)):
        s = senses.ComputerSenses()
        for _ in range(100):
            s.poke()
        assert s.insistencia == INSISTENCIA_MAXIMA              # tem teto: não acumula sem fim
        assert viver(relogio, s, 2)[0] > 0.0
        assert viver(relogio, s, segundos, carinho=carinho)[0] == 0.0


def test_memoria_salva_antes_do_sentido_novo_continua_valendo(tmp_path):
    b, arquivo = cerebro("kraken"), tmp_path / "nervous.json"
    b.learned[0, 0] = 0.05
    b.save(str(arquivo))
    dados = json.loads(arquivo.read_text(encoding="utf-8"))
    for parte in ("efficacy", "learned"):
        del dados[parte]["INCOMODO"]
    arquivo.write_text(json.dumps(dados), encoding="utf-8")
    novo = cerebro("kraken")
    assert novo.load(str(arquivo)) and novo.learned[0, 0] == pytest.approx(0.05)
