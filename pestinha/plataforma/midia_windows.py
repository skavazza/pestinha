"""
Windows: o que está tocando (programa, artista, título e gêneros), o mesmo que aparece no painel de volume do sistema.

Só com "Aprender meu gosto musical" ligado. Não abre o áudio nem o microfone. Leva uns 40 ms: chame em outra thread.
"""

import ctypes
import time
from ctypes import byref, c_int, c_uint32, c_void_p

from .som_windows import _guid, _Objeto

ESPERA_S = 2.0
TOCANDO, PRONTO = 4, 1
_classe = "Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager"
I_FABRICA = _guid("2050c4ee-11a0-57de-aed7-c97c70338245")
I_ANDAMENTO = _guid("00000036-0000-0000-c000-000000000046")
_sistema = ctypes.OleDLL("combase")                 # erro vira OSError
_textos = ctypes.WinDLL("combase")
_sistema.WindowsCreateString.argtypes = [ctypes.c_wchar_p, c_uint32, c_void_p]
_textos.WindowsGetStringRawBuffer.argtypes = [c_void_p, c_void_p]
_textos.WindowsGetStringRawBuffer.restype = c_void_p
_textos.WindowsDeleteString.argtypes = [c_void_p]


def _ler_texto(chave):
    """O texto de uma HSTRING, que é solta em seguida."""
    if not chave:
        return ""
    tamanho = c_uint32()
    texto = ctypes.wstring_at(_textos.WindowsGetStringRawBuffer(chave, byref(tamanho)), tamanho.value)
    _textos.WindowsDeleteString(chave)
    return texto


def _texto(objeto, posicao):
    """Uma propriedade de texto do objeto."""
    chave = c_void_p()
    objeto.chamar(posicao, (c_void_p,), byref(chave))
    return _ler_texto(chave)


def _inteiro(objeto, posicao):
    """Uma propriedade de número do objeto."""
    valor = c_int()
    objeto.chamar(posicao, (c_void_p,), byref(valor))
    return valor.value


def _objeto(origem, posicao, destino):
    """Uma propriedade que é outro objeto."""
    origem.chamar(posicao, (c_void_p,), byref(destino.ponteiro))


def _esperar(pedido, destino):
    """Espera um pedido do sistema terminar e guarda a resposta; demorou demais, OSError."""
    fim = time.perf_counter() + ESPERA_S
    with _Objeto() as andamento:
        pedido.como(I_ANDAMENTO, andamento)
        while _inteiro(andamento, 7) == 0:
            if time.perf_counter() > fim:
                raise OSError("o sistema não respondeu")
            time.sleep(0.005)
        if _inteiro(andamento, 7) != PRONTO:
            raise OSError("o sistema recusou o pedido")
    _objeto(pedido, 8, destino)


def _sessao(lista, i):
    """{programa, artista, titulo, generos} de uma sessão, ou None se está parada."""
    with _Objeto() as sessao, _Objeto() as estado, _Objeto() as pedido, _Objeto() as dados, _Objeto() as generos:
        lista.chamar(6, (c_uint32, c_void_p), i, byref(sessao.ponteiro))
        _objeto(sessao, 9, estado)
        if _inteiro(estado, 7) != TOCANDO:
            return None
        _objeto(sessao, 7, pedido)
        _esperar(pedido, dados)
        _objeto(dados, 12, generos)
        nomes = []
        for g in range(min(5, _inteiro(generos, 7))):
            chave = c_void_p()
            generos.chamar(6, (c_uint32, c_void_p), g, byref(chave))
            nomes.append(_ler_texto(chave))
        return {"programa": _texto(sessao, 6), "artista": _texto(dados, 9), "titulo": _texto(dados, 6), "generos": nomes}


def midia_tocando():
    """O que toca agora em cada programa que informa isso ao sistema. OSError se o sistema não responder."""
    _sistema.RoInitialize(1)
    chave = c_void_p()
    try:
        _sistema.WindowsCreateString(_classe, len(_classe), byref(chave))
        with _Objeto() as fabrica, _Objeto() as pedido, _Objeto() as gerente, _Objeto() as lista:
            _sistema.RoGetActivationFactory(chave, byref(I_FABRICA), byref(fabrica.ponteiro))
            _objeto(fabrica, 6, pedido)
            _esperar(pedido, gerente)
            _objeto(gerente, 7, lista)
            achadas = []
            for i in range(_inteiro(lista, 7)):
                try:
                    achadas.append(_sessao(lista, i))
                except OSError:
                    continue                            # o programa fechou no meio
            return [s for s in achadas if s]
    finally:
        _textos.WindowsDeleteString(chave)
        _textos.RoUninitialize()
