"""
MEMES DA INTERNET - busca memes públicos do Reddit, só quando você clica em Buscar.

É a única parte do programa que sai para a internet. O que garante que ela continue pequena:
    - nada automático: só a janela de busca (ui/busca_memes.py) chama isto
    - o pedido não leva nada sobre você: só o nome do assunto, de uma lista fixa
    - só HTTPS e só dois endereços fixos: a lista (meme-api.com) e as imagens (i.redd.it); sem redirecionar
    - tamanho e tempo limitados; adulto e spoiler (segundo a marcação do Reddit) ficam de fora
    - as imagens ficam só na RAM; quem grava é a janela, uma a uma, com a sua aprovação
"""

import json
import queue
import threading
import urllib.request
from dataclasses import dataclass
from http.client import HTTPException
from urllib.parse import urlsplit

LISTA = "https://meme-api.com/gimme/{assunto}/{quantos}"
HOST_LISTA, HOST_IMAGEM = "meme-api.com", "i.redd.it"
EXTENSOES = (".png", ".jpg", ".jpeg", ".webp")          # sem gif: aqui a imagem fica parada
QUANTOS = 10
ESPERA_S = 12.0
LISTA_MAXIMA = 500_000                                  # bytes
IMAGEM_MAXIMA = 8_000_000

# (subreddit, nome na tela, pasta sugerida para guardar)
ASSUNTOS = (
    ("MemesBR", "Memes em português", "feliz"),
    ("ProgrammerHumor", "Programação (em inglês)", "trabalhando"),
)


@dataclass(frozen=True)
class Meme:
    """Um meme encontrado, ainda não aprovado."""
    nome: str           # do endereço da imagem; vira nome de arquivo
    titulo: str
    imagem: bytes


class _SemRedirecionar(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_a, **_k):
        """Um redirecionamento poderia levar a outro site: vira erro."""
        return None


def baixar(url, host, limite):
    """Os bytes de `url`, só se for HTTPS, do `host` esperado e até `limite` bytes. OSError ou ValueError se não der."""
    partes = urlsplit(url)
    if partes.scheme != "https" or partes.netloc != host:
        raise ValueError("endereço fora da lista permitida")
    pedido = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})     # não diz qual é o programa
    try:
        with urllib.request.build_opener(_SemRedirecionar).open(pedido, timeout=ESPERA_S) as resposta:
            dados = resposta.read(limite + 1)
    except HTTPException as erro:                       # resposta cortada ou malfeita
        raise ValueError(f"resposta inválida: {erro!r}") from erro
    if len(dados) > limite:
        raise ValueError("arquivo grande demais")
    return dados


def escolher(dados, vistos=()):
    """Da resposta do site, os (nome, título, endereço) que servem: sem adulto, spoiler, gif, outro host ou repetidos."""
    lista = dados.get("memes") if isinstance(dados, dict) else None
    bons = []
    for item in lista if isinstance(lista, list) else []:
        if not isinstance(item, dict) or not isinstance(item.get("url"), str):
            continue
        if item.get("nsfw") is not False or item.get("spoiler") is not False:       # sem a marcação, não confia
            continue
        try:
            partes = urlsplit(item["url"])
        except ValueError:
            continue
        nome, ponto, extensao = partes.path.lstrip("/").rpartition(".")
        if partes.scheme != "https" or partes.netloc != HOST_IMAGEM or (ponto + extensao).lower() not in EXTENSOES:
            continue
        if not (nome.isascii() and nome.isalnum()) or len(nome) > 40 or nome in vistos or nome in (b[0] for b in bons):
            continue
        titulo = " ".join(str(item.get("title", "")).split())[:120]
        bons.append((nome, titulo, item["url"]))
    return bons


class Busca:
    """Uma busca em segundo plano. A janela esvazia `fila`: ('meme', Meme)..., e no fim ('fim', None) ou ('erro', texto)."""
    def __init__(self, assunto, vistos=(), baixar=baixar):
        """Começa a buscar já; `baixar` é trocado nos testes."""
        if assunto not in [a[0] for a in ASSUNTOS]:
            raise ValueError(f"assunto desconhecido: {assunto!r}")
        self.fila = queue.Queue()
        self._parar = threading.Event()
        self._baixar = baixar
        self._thread = threading.Thread(target=self._rodar, args=(assunto, frozenset(vistos)), daemon=True)
        self._thread.start()

    def cancelar(self):
        """Não começa mais nenhum download; o que estiver em andamento é descartado."""
        self._parar.set()

    def _rodar(self, assunto, vistos):
        """Pede a lista e baixa as imagens uma a uma; uma imagem com problema não impede as outras."""
        try:
            url = LISTA.format(assunto=assunto, quantos=QUANTOS)
            itens = escolher(json.loads(self._baixar(url, HOST_LISTA, LISTA_MAXIMA)), vistos)
        except (OSError, ValueError, RecursionError):
            self.fila.put(("erro", "Não consegui buscar agora. Confira a internet ou tente mais tarde."))
            return
        falhas = 0
        for nome, titulo, endereco in itens:
            if self._parar.is_set():
                return
            try:
                imagem = self._baixar(endereco, HOST_IMAGEM, IMAGEM_MAXIMA)
            except (OSError, ValueError):
                falhas += 1
                continue
            if not self._parar.is_set():
                self.fila.put(("meme", Meme(nome, titulo, imagem)))
        if itens and falhas == len(itens):
            self.fila.put(("erro", "O site respondeu, mas não entregou as imagens. Tente mais tarde."))
        else:
            self.fila.put(("fim", None))
