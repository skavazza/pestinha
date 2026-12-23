"""
MÚSICA - de que artistas, músicas e estilos a pessoa gosta, e de quais o pet aprende a gostar.

Da pessoa: ouvir uma música por um tempo conta a favor dela e do artista; pular logo no começo, contra.
    V += TAXA_MUSICA * (resultado - V)          (como em brincadeiras.py: quem volta sempre chega perto de 1)
O estilo vem do artista: do que você disser, do que o sistema informa ou da lista em assets/comum/estilos.json.
Do pet: cada um nasce com um gosto (pets/*.json) e passa a gostar do que ouve com você, mais ainda do que você ama e do
que tocava quando ganhou carinho. Ele nunca reclama de uma música.
"""

import re
import unicodedata
from dataclasses import dataclass

from ..ajustes import (CONVIVIO_MUSICA, DANCA_S, DESCANSO_DANCA_S, MUSICA_OUVIDA_S, MUSICA_PULADA_S,
                       TAXA_MUSICA)
from ..mathutil import clamp, valor_real
from ..store import apagar_arquivo, read_json, write_json

ESTILOS = {"rock": "rock", "metal": "metal", "pop": "pop", "sertanejo": "sertanejo", "samba": "samba e pagode",
           "mpb": "MPB", "funk": "funk", "rap": "rap e trap", "eletronica": "eletrônica", "forro": "forró e piseiro",
           "gospel": "gospel", "reggae": "reggae", "jazz": "jazz e blues", "classica": "clássica",
           "instrumental": "instrumental e trilhas", "outro": "outros estilos"}
# como ele ouve cada estilo (o movimento está em body/danca.py); os que faltam, só curte
JEITOS = {"dancar": ("eletronica", "funk", "pop"), "gingar": ("samba", "forro", "sertanejo", "reggae"),
          "agitar": ("rock", "metal", "rap"), "relaxar": ("classica", "instrumental", "jazz", "mpb", "gospel")}
CANSADO = 0.35                  # energia abaixo da qual ele só relaxa
NAO_E_MUSICA = "nao_e_musica"
OUVIU, PULOU = 1.0, -0.5
GUARDADOS = 200                 # artistas e músicas lembrados; além disso, saem os que menos pesam
TEXTO_MAXIMO = 120
CONTAGEM_MAXIMA = 9999
EVIDENCIA, CLARAMENTE = 3, 0.3  # vezes ouvidas e valor a partir dos quais ele diz que você gosta
SALTO_MAXIMO_S = 10.0           # leitura atrasada ou computador suspenso: o buraco não conta como tempo ouvido
CARINHO_COM_MUSICA = 0.12

# pedaço do gênero informado pelo programa -> estilo; a ordem importa ("pop rock" é rock, "funk carioca" é funk)
GENEROS = (("sertanej", "sertanejo"), ("pagode", "samba"), ("samba", "samba"), ("mpb", "mpb"), ("bossa", "mpb"),
           ("forro", "forro"), ("piseiro", "forro"), ("arrocha", "forro"), ("gospel", "gospel"), ("worship", "gospel"),
           ("funk", "funk"), ("trap", "rap"), ("hip hop", "rap"), ("hip-hop", "rap"), ("rap", "rap"), ("metal", "metal"),
           ("rock", "rock"), ("punk", "rock"), ("indie", "rock"), ("reggae", "reggae"), ("jazz", "jazz"),
           ("blues", "jazz"), ("classic", "classica"), ("orques", "classica"), ("soundtrack", "instrumental"),
           ("trilha", "instrumental"), ("lofi", "instrumental"), ("lo-fi", "instrumental"), ("ambient", "instrumental"),
           ("house", "eletronica"), ("techno", "eletronica"), ("electro", "eletronica"), ("eletron", "eletronica"),
           ("edm", "eletronica"), ("dance", "eletronica"), ("pop", "pop"))
ENFEITES = re.compile(r"\s*[(\[][^)\]]*(?:official|oficial|clipe|lyric|letra|video|vídeo|audio|áudio)[^)\]]*[)\]]", re.I)
CANAL = re.compile(r"\s*(?:- topic|vevo)$", re.I)


def chave(texto):
    """O texto para comparar: minúsculo, sem acento e sem espaço sobrando."""
    limpo = unicodedata.normalize("NFD", " ".join(str(texto).lower().split()))
    return "".join(c for c in limpo if unicodedata.category(c) != "Mn")


@dataclass(frozen=True)
class Faixa:
    """O que está tocando. `certa` diz se veio de um programa de música; num navegador pode ser qualquer vídeo."""
    artista: str
    titulo: str
    certa: bool = True
    generos: tuple = ()


def faixa_de(artista, titulo, certa, generos, conhecidos):
    """Monta a Faixa com os textos limpos, ou None sem artista ou título. `conhecidos`: {chave do artista: estilo}."""
    artista = CANAL.sub("", str(artista).strip())[:TEXTO_MAXIMO]
    titulo = ENFEITES.sub("", str(titulo).strip())[:TEXTO_MAXIMO]
    antes, tem, depois = titulo.partition(" - ")
    if not certa and tem and depois and chave(antes) in conhecidos and chave(artista) not in conhecidos:
        artista, titulo = antes, depois                 # canal da gravadora: "Fulano - Música" diz quem canta
    return Faixa(artista, titulo, certa, tuple(generos)) if artista and titulo else None


def estilo_por_regras(faixa, conhecidos):
    """O estilo pelos gêneros informados ou pela lista de artistas; None se nenhum dos dois souber."""
    for genero in faixa.generos:
        achado = next((estilo for pedaco, estilo in GENEROS if pedaco in chave(genero)), None)
        if achado:
            return achado
    nome = chave(faixa.artista)
    partes = [nome, *re.split(r"\s*(?:,|;|&| feat\.? | ft\.? | part\.? | e | x )\s*", nome)]
    return next((conhecidos[p] for p in partes if p in conhecidos), None)


def carregar_conhecidos(caminho):
    """Lê a lista {estilo: [artistas]}; o que estiver errado é ignorado. Devolve {chave do artista: estilo}."""
    dados = read_json(caminho, default=None)
    return {chave(nome): estilo for estilo in ESTILOS for nome in (dados.get(estilo) if isinstance(dados, dict)
            and isinstance(dados.get(estilo), list) else ()) if isinstance(nome, str) and nome.strip()}


def jeito_de_ouvir(estilo, animo, energia, now):
    """
    "dancar", "gingar", "agitar", "relaxar" ou "curtir" (só balança). Cansado, relaxa; do que não gosta, só curte; e
    dança por um tempo, descansa por outro.
    """
    if energia < CANSADO:
        return "relaxar"
    jeito = next((j for j, estilos in JEITOS.items() if estilo in estilos), "curtir")
    if jeito != "relaxar" and (animo < 0 or now % (DANCA_S + DESCANSO_DANCA_S) >= DANCA_S):
        return "curtir"
    return jeito


class Escuta:
    """Acompanha a faixa de agora e diz quando ela foi ouvida de verdade ou pulada."""

    def __init__(self):
        """Nada tocando."""
        self.faixa = None
        self.segundos = 0.0
        self._tocava = self._contou = False

    def tick(self, faixa, dt):
        """Uma leitura (None = nada tocando). Devolve [(faixa, resultado)] do que se decidiu agora."""
        decidido = []
        if faixa is not None and faixa != self.faixa:
            if self._tocava and not self._contou and 0 < self.segundos < MUSICA_PULADA_S:
                decidido.append((self.faixa, PULOU))
            self.faixa, self.segundos, self._contou = faixa, 0.0, False
        elif faixa is not None and self._tocava:
            self.segundos += min(dt, SALTO_MAXIMO_S)
            if self.segundos >= MUSICA_OUVIDA_S and not self._contou:
                self._contou = True
                decidido.append((faixa, OUVIU))
        self._tocava = faixa is not None
        return decidido


class GostoDaPessoa:
    """O que ele sabe do seu gosto. Vale para todos os personagens."""

    def __init__(self, arquivo, ligado):
        """Lê o que foi aprendido, se a opção está ligada; o que estiver estragado é ignorado, item por item."""
        self.arquivo = arquivo
        self.artistas, self.musicas = {}, {}        # chave -> [nome, V, quantas vezes, estilo ou None]
        dados = read_json(arquivo, default=None) if ligado else None
        for campo, destino in (("artistas", self.artistas), ("musicas", self.musicas)):
            itens = dados.get(campo) if isinstance(dados, dict) else None
            for item in itens[:GUARDADOS] if isinstance(itens, list) else ():
                try:
                    nome, v, n, estilo = item
                    if isinstance(nome, str) and nome.strip() and (estilo is None or estilo in ESTILOS):
                        destino[chave(nome)] = [nome[:2 * TEXTO_MAXIMO + 3], valor_real(v, -1.0, 1.0),
                                                int(valor_real(n, 1, CONTAGEM_MAXIMA)), estilo]
                except (TypeError, ValueError):
                    continue

    def aprender(self, faixa, resultado, estilo=None):
        """Um resultado de -1 a 1 para a música e o artista dela."""
        for destino, nome in ((self.artistas, faixa.artista), (self.musicas, f"{faixa.titulo} - {faixa.artista}")):
            item = destino.setdefault(chave(nome), [nome, 0.0, 0, None])
            item[1] += TAXA_MUSICA * (clamp(resultado, -1.0, 1.0) - item[1])
            item[2] = min(CONTAGEM_MAXIMA, item[2] + 1)
            item[3] = estilo or item[3]
            if len(destino) > GUARDADOS:
                atual = chave(nome)
                del destino[min((c for c in destino if c != atual), key=lambda c: (abs(destino[c][1]), destino[c][2]))]

    def estilo_de(self, artista):
        """O estilo já descoberto de um artista, ou None."""
        return self.artistas.get(chave(artista), (None,) * 4)[3]

    def classificar(self, artista, estilo):
        """Você disse o estilo de um artista."""
        if chave(artista) in self.artistas:
            self.artistas[chave(artista)][3] = estilo

    def esquecer_artista(self, artista):
        """Tira um artista e as músicas dele."""
        self.artistas.pop(chave(artista), None)
        for musica in [c for c in self.musicas if c.endswith(" - " + chave(artista))]:
            del self.musicas[musica]

    def gosto(self, artista):
        """O quanto você gosta de um artista, de -1 a 1."""
        return self.artistas.get(chave(artista), (None, 0.0))[1]

    def estilos(self):
        """{estilo: força de -1 a 1}, somando os artistas de cada um."""
        soma = {}
        for _nome, v, _n, estilo in self.artistas.values():
            if estilo:
                soma[estilo] = soma.get(estilo, 0.0) + v
        return {estilo: clamp(v, -1.0, 1.0) for estilo, v in soma.items()}

    def favoritos(self, de, quantos=3):
        """Os nomes de que você claramente gosta, em `de` (artistas ou musicas), do maior gosto ao menor."""
        bons = [i for i in de.values() if i[2] >= EVIDENCIA and i[1] >= CLARAMENTE]
        return [i[0] for i in sorted(bons, key=lambda i: (-i[1], -i[2]))[:quantos]]

    def resumo(self):
        """O que ele aprendeu de você, para você conferir na tela de configurações."""
        estilos = sorted(((v, e) for e, v in self.estilos().items() if v >= CLARAMENTE and e != "outro"), reverse=True)
        partes = [f"{titulo}: {', '.join(nomes)}" for titulo, nomes in (
            ("Estilos", [ESTILOS[e] for _v, e in estilos[:3]]), ("Artistas", self.favoritos(self.artistas)),
            ("Músicas", self.favoritos(self.musicas))) if nomes]
        if partes:
            return "Do que você gosta, pelo que ele ouviu. " + ". ".join(partes) + "."
        return f"Ainda não dá para dizer do que você gosta: {len(self.musicas)} músicas ouvidas até agora."

    def salvar(self):
        """Grava as listas. Sem datas nem horários."""
        write_json(self.arquivo, {campo: [[i[0], round(i[1], 3), i[2], i[3]] for i in itens.values()]
                                  for campo, itens in (("artistas", self.artistas), ("musicas", self.musicas))}, indent=1)

    def esquecer(self):
        """Apaga tudo, da memória e do disco."""
        self.artistas.clear()
        self.musicas.clear()
        apagar_arquivo(self.arquivo)


def resumo_musical(pessoa, pet, nome):
    """O seu gosto e o do personagem, em uma frase cada."""
    dele = pet.preferidos()
    return pessoa.resumo() + (f" {nome} está gostando de {' e '.join(dele)}." if dele else "")


class GostoDoPet:
    """De que estilos este personagem gosta, de -1 a 1."""

    def __init__(self, arquivo, jeito, ligado):
        """Começa com o jeito dele (pets/<pet>.json) e soma o que já aprendeu ouvindo com você."""
        self.arquivo, self.jeito = arquivo, dict(jeito)
        self.valores = dict(jeito)
        dados = read_json(arquivo, default=None) if ligado else None
        for estilo in ESTILOS if isinstance(dados, dict) else ():
            try:
                self.valores[estilo] = valor_real(dados[estilo], -1.0, 1.0)
            except (KeyError, TypeError, ValueError):
                continue

    def gosto(self, estilo):
        """O quanto ele gosta de um estilo; o que não conhece vale 0."""
        return self.valores.get(estilo, 0.0)

    def _aproximar(self, estilo, quanto):
        v = self.gosto(estilo)
        self.valores[estilo] = v + quanto * (1.0 - v)

    def ouviu(self, estilo, seu_gosto):
        """Ouviu com você uma música deste estilo: gosta um pouco mais, e o dobro se for um estilo que você ama."""
        if estilo:
            self._aproximar(estilo, CONVIVIO_MUSICA * (1.0 + max(0.0, seu_gosto)))

    def carinho(self, estilo):
        """Ganhou carinho com esta música tocando."""
        if estilo:
            self._aproximar(estilo, CARINHO_COM_MUSICA)

    def preferidos(self, quantos=2):
        """Os estilos de que ele claramente gosta."""
        bons = sorted(((v, e) for e, v in self.valores.items() if v >= CLARAMENTE and e != "outro"), reverse=True)
        return [ESTILOS[e] for _v, e in bons[:quantos]]

    def salvar(self):
        """Grava {estilo: V}."""
        write_json(self.arquivo, {e: round(v, 4) for e, v in self.valores.items()}, indent=1)

    def esquecer(self):
        """Volta ao jeito com que nasceu e apaga o arquivo."""
        self.valores = dict(self.jeito)
        apagar_arquivo(self.arquivo)
