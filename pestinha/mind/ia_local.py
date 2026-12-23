"""
IA LOCAL - conversa com o Ollama deste computador para escrever falas e entender frases, e com mais ninguém.

O endereço é fixo (127.0.0.1), sem passar por proxy, e modelos que o Ollama roda na nuvem são recusados:
nada sai da máquina. O pet não abre o Ollama nem baixa modelos; sem ele, `SemIA` e a vida segue.
"""

import http.client
import json
import select
import socket
import time

import psutil

from ..ajustes import MEMORIA_SOBRA_GB
from ..core.falas import POR_LOTE

PORTA = 11434
PREFERIDO = "qwen2.5:3b"        # o testado: leve e razoável em português
TAMANHO_MAXIMO = 5 * 2 ** 30    # maior que isso é lento demais sem placa de vídeo
ESPERA = 120.0                  # s sem nenhuma resposta
PRAZO = 240.0                   # s para o lote inteiro
RESPOSTA_MAXIMA = 8000          # caracteres
NAO_CONVERSAM = ("embed", "bge", "minilm", "coder", "code", "math", "vision", "guard")

FORMATO = {"type": "object", "required": ["frases"],
           "properties": {"frases": {"type": "array", "items": {"type": "string"},
                                     "minItems": POR_LOTE, "maxItems": POR_LOTE}}}


class SemIA(Exception):
    """Não deu para usar a IA agora: Ollama fechado, sem modelo que sirva ou resposta inválida."""


class Cancelado(Exception):
    """O pedido foi interrompido de propósito."""


def _serve(m):
    """Diz se é um modelo de conversa instalado aqui, e não um atalho para a nuvem."""
    if not isinstance(m, dict) or not isinstance(m.get("name"), str) or not isinstance(m.get("size"), int):
        return False
    nome = m["name"].lower()
    detalhes = m["details"] if isinstance(m.get("details"), dict) else {}
    return (0 < m["size"] <= TAMANHO_MAXIMO and not m.get("remote_host") and not m.get("remote_model")
            and "cloud" not in nome and "bert" not in str(detalhes.get("family"))
            and not any(p in nome for p in NAO_CONVERSAM))


def escolher_modelo(modelos, memoria_livre):
    """O preferido, se couber na memória; senão, o maior que couber deixando uma sobra."""
    cabem = [m for m in (modelos if isinstance(modelos, list) else [])
             if _serve(m) and m["size"] * 1.1 + MEMORIA_SOBRA_GB * 2 ** 30 <= memoria_livre]
    if not cabem:
        raise SemIA("nenhum modelo de conversa instalado que caiba na memória livre")
    return max(cabem, key=lambda m: (m["name"] == PREFERIDO, m["size"]))["name"]


class _Conexao(socket.socket):
    """Soquete cuja espera pode ser interrompida: no Windows, fechá-lo de outra thread não acorda a leitura."""
    cancelado = staticmethod(lambda: False)

    def recv_into(self, *args):
        fim = time.monotonic() + ESPERA
        while not select.select([self], [], [], 0.2)[0]:
            if self.cancelado():
                raise Cancelado()
            if time.monotonic() > fim:
                raise TimeoutError("o Ollama não respondeu a tempo")
        return super().recv_into(*args)


class OllamaLocal:
    """Um pedido ao Ollama. `gerar` roda fora da thread do Qt; `cancelar` pode vir de qualquer uma."""

    def __init__(self, porta=PORTA):
        self.porta = porta
        self._cancelado = False
        self._socket = None

    def cancelar(self):
        """Interrompe em instantes, mesmo esperando resposta: ao perder a conexão, o Ollama para de gerar."""
        self._cancelado = True

    def gerar(self, pedido, formato=FORMATO):
        """Devolve as frases (ainda sem filtro). Levanta SemIA ou Cancelado."""
        dados = self.conversar(pedido, formato, {"num_ctx": 1536, "num_predict": 260, "temperature": 0.8})
        frases = dados.get("frases") if isinstance(dados, dict) else None
        if not isinstance(frases, list):
            raise SemIA("a resposta não é uma lista de frases")
        return frases

    def conversar(self, mensagens, formato, opcoes, manter=0):
        """Uma pergunta com resposta em JSON. `manter`: s que o modelo fica na memória depois (0 = sai na hora)."""
        try:
            modelo = self._modelo_carregado() or self._modelo_que_cabe()
            return json.loads(self._ler(self._pedir("POST", "/api/chat", {
                "model": modelo, "messages": mensagens, "format": formato, "stream": True,
                "keep_alive": manter, "options": opcoes,
            })))
        except (OSError, http.client.HTTPException, ValueError, AttributeError, TypeError, KeyError) as erro:
            raise SemIA(f"{type(erro).__name__}: {erro}") from None
        finally:
            self._desligar()

    def _modelo_carregado(self):
        """O modelo que já está na memória, se servir: a conta de quanto sobra não vale para ele."""
        rodando = json.loads(self._pedir("GET", "/api/ps").read(1_000_000)).get("models") or []
        return next((m["name"] for m in rodando if _serve(m)), None)

    def _modelo_que_cabe(self):
        modelos = json.loads(self._pedir("GET", "/api/tags").read(1_000_000)).get("models")
        return escolher_modelo(modelos, psutil.virtual_memory().available)

    def _desligar(self):
        """Encerra a conexão atual, para o Ollama saber que ninguém mais espera a resposta."""
        if self._socket is not None:
            try:
                self._socket.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass                                   # o outro lado já encerrou
            self._socket.close()
            self._socket = None

    def _pedir(self, metodo, rota, corpo=None):
        self._desligar()
        self._socket = _Conexao()
        self._socket.cancelado = lambda: self._cancelado
        self._socket.settimeout(5)                     # para conectar e enviar; a leitura tem a própria espera
        self._socket.connect(("127.0.0.1", self.porta))
        conexao = http.client.HTTPConnection("127.0.0.1", self.porta)
        conexao.sock = self._socket
        dados = None if corpo is None else json.dumps(corpo).encode()
        conexao.request(metodo, rota, dados, {"Content-Type": "application/json", "Connection": "close"})
        resposta = conexao.getresponse()
        if resposta.status != 200:
            raise SemIA(f"o Ollama respondeu {resposta.status}")
        return resposta

    def _ler(self, resposta):
        """Junta os pedaços da resposta (uma linha JSON cada) até o fim."""
        texto, fim = "", time.monotonic() + PRAZO
        while True:
            linha = resposta.readline(100_000)
            if self._cancelado:
                raise Cancelado()
            if not linha or len(texto) > RESPOSTA_MAXIMA or time.monotonic() > fim:
                raise SemIA("a resposta veio incompleta ou longa demais")
            pedaco = json.loads(linha)
            if pedaco.get("error"):
                raise SemIA(str(pedaco["error"])[:200])
            texto += pedaco.get("message", {}).get("content", "")
            if pedaco.get("done"):
                break
        return texto
