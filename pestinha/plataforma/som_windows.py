"""
Windows: quais programas estão com som agora, e o volume de cada um, pela API de sessões de áudio (Core Audio).

Lê o mesmo medidor que aparece no misturador de volume. Não abre o áudio, não ouve o microfone e não sabe o nome da
música. Vale para a saída de som padrão.
"""

import ctypes
import uuid
from ctypes import HRESULT, POINTER, WINFUNCTYPE, byref, c_float, c_int, c_uint32, c_void_p

import psutil

CLSCTX_ALL = 23
_ole = ctypes.OleDLL("ole32")               # erro do sistema vira OSError
_pronto = False


def _guid(texto):
    """O identificador no formato binário que o Windows espera."""
    return (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID(texto).bytes_le)


ENUMERADOR = _guid("BCDE0395-E52F-467C-8E3D-C4579291692E")
I_ENUMERADOR = _guid("A95664D2-9614-4F35-A746-DE8DB63617E6")
I_SESSOES = _guid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F")
I_CONTROLE = _guid("BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D")
I_MEDIDOR = _guid("C02216F6-8C67-4B5B-9D00-D008E73E0064")


class _Objeto:
    """Um objeto do sistema: chama os métodos pela posição na tabela e se solta no fim do `with`."""

    def __init__(self):
        """Vazio até alguém preencher `ponteiro`."""
        self.ponteiro = c_void_p()

    def __enter__(self):
        """O próprio objeto."""
        return self

    def __exit__(self, *_erro):
        """Devolve o objeto ao sistema, também quando algo falhou no meio."""
        if self.ponteiro:
            self._metodo(2, c_uint32)(self.ponteiro)

    def _metodo(self, posicao, retorno, *tipos):
        """A função que está naquela posição da tabela do objeto."""
        tabela = ctypes.cast(self.ponteiro, POINTER(c_void_p))[0]
        return WINFUNCTYPE(retorno, c_void_p, *tipos)(ctypes.cast(tabela, POINTER(c_void_p))[posicao])

    def chamar(self, posicao, tipos, *valores):
        """Chama um método; erro do sistema vira OSError."""
        self._metodo(posicao, HRESULT, *tipos)(self.ponteiro, *valores)

    def como(self, interface, destino):
        """Pede ao mesmo objeto outra de suas interfaces."""
        self.chamar(0, (c_void_p, c_void_p), byref(interface), byref(destino.ponteiro))


def _sessao(lista, i):
    """(pid, volume de 0 a 1) de uma sessão de áudio."""
    with _Objeto() as sessao, _Objeto() as controle, _Objeto() as medidor:
        lista.chamar(4, (c_int, c_void_p), i, byref(sessao.ponteiro))
        sessao.como(I_CONTROLE, controle)
        sessao.como(I_MEDIDOR, medidor)
        pid, pico = c_uint32(), c_float()
        controle.chamar(14, (c_void_p,), byref(pid))
        medidor.chamar(3, (c_void_p,), byref(pico))
        return pid.value, pico.value


def programas_com_som(minimo=0.0):
    """[(programa em minúsculo, volume de 0 a 1)] do que soa acima de `minimo`. Sem saída de som, lista vazia."""
    global _pronto
    if not _pronto:
        _pronto = True
        try:
            _ole.CoInitialize(None)
        except OSError:
            pass                            # o Qt já preparou esta thread de outro jeito: serve também
    achados = []
    try:
        with _Objeto() as enumerador, _Objeto() as saida, _Objeto() as gerente, _Objeto() as lista:
            _ole.CoCreateInstance(byref(ENUMERADOR), None, CLSCTX_ALL, byref(I_ENUMERADOR), byref(enumerador.ponteiro))
            enumerador.chamar(4, (c_int, c_int, c_void_p), 0, 1, byref(saida.ponteiro))
            saida.chamar(3, (c_void_p, c_uint32, c_void_p, c_void_p),
                         byref(I_SESSOES), CLSCTX_ALL, None, byref(gerente.ponteiro))
            gerente.chamar(5, (c_void_p,), byref(lista.ponteiro))
            quantas = c_int()
            lista.chamar(3, (c_void_p,), byref(quantas))
            for i in range(quantas.value):
                try:
                    pid, volume = _sessao(lista, i)
                    if pid and volume > minimo:
                        achados.append((psutil.Process(pid).name().lower(), volume))
                except (OSError, psutil.Error):
                    continue                # a sessão ou o programa acabou de fechar
    except OSError:
        return []                           # computador sem saída de som, ou o serviço de áudio parado
    return achados
