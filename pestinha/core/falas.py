"""
FALAS - as frases escritas pela IA local: que situação é esta, o que se pede, o que se aceita e onde ficam.

Só regras e arquivo: quem conversa com a IA é mind/ia_local.py, e quando, mind/falas_ctl.py. Um modelo
pequeno erra bastante, então nada vai para um post-it sem passar por `filtrar`.
"""

import json
import random
import re
import unicodedata
from difflib import SequenceMatcher

from ..store import read_lines, write_lines

# situação -> como ela é contada para a IA (é tudo o que ela fica sabendo sobre você)
SITUACOES = {
    "geral": "um momento qualquer do dia",
    "programando": "a pessoa está programando",
    "jogando": "a pessoa está jogando",
    "madrugada": "é de madrugada e a pessoa ainda está no computador",
    "volta": "a pessoa acabou de voltar depois de um tempo longe",
    "triste": "você está triste e com saudade de companhia",
}
POR_LOTE = 6
FORMATO_NOTA = {"type": "object", "required": ["frases"], "properties": {
    "frases": {"type": "array", "items": {"type": "string"}, "minItems": 3, "maxItems": 3}}}
MAX_POR_SITUACAO = 18
MAX_USADAS = 60                 # as últimas que já apareceram, para não repetir
MIN_LETRAS, MAX_LETRAS = 12, 70
PARECIDA = 0.8                  # acima disso, é a mesma frase com outra roupa
USADAS = "ja_usadas"

EXEMPLOS_NOTA = (
    ("estou aprendendo violão", ["e o violão, já tem música nova?", "qual foi o último acorde que você aprendeu?",
                                 "toca um violão para mim depois?"]),
    ("minha avó está no hospital", ["como está a sua avó hoje?", "torcendo pela sua avó daqui da tela.",
                                    "já deu um abraço na sua avó? leva o meu junto."]),
    ("montar a estante da sala", ["a estante da sala já saiu da caixa?", "sobrou parafuso na estante? sempre sobra.",
                                  "o que vai primeiro na estante nova?"]),
)

_MARCADOR = re.compile(r"^\s*(?:\d+\s*[.)]|[-*•])\s+")
_PROIBIDO = re.compile(r"https?:|www\.|\.com\b|@|r\$|\bpix\b|[\[\]{}<>#\\]", re.I)
# palavras comuns do inglês que não são jargão de TI: o modelo pequeno troca de língua no meio da frase
_INGLES = set("the and you your are is was have has with this that what they back party keep going good "
              "great let's lets of for my me we our be it's don't can will time welcome hello friend".split())
# nada de ofender, ameaçar ou pressionar quem lê (regra do projeto)
_GROSSEIRO = re.compile(r"\b(idiota|burr[oa]|est[uú]pid|in[uú]til|preguiços|fracass|incompetent|vergonha|demitid|"
                        r"morr|morte|matar|suic|merda|porra|caralh|put[ao]\b)", re.I)


def situacao(atividade, emocao, hora, voltou=False):
    """Em qual das SITUACOES o momento se encaixa; a mais marcante vence."""
    if emocao == "triste":
        return "triste"
    if voltou:
        return "volta"
    if 0 <= hora < 5:
        return "madrugada"
    return {"PROGRAMMING": "programando", "GAMING": "jogando"}.get(atividade, "geral")


def montar_pedido(nome, jeito, situacao_, exemplos):
    """As mensagens para a IA. Só leva o personagem, a situação genérica e frases dele como exemplo."""
    regras = (f"Você é {nome}, um bichinho que mora na tela do computador de alguém. {jeito} "
              f"Você cola post-its na tela. Cada post-it é uma frase completa, natural, em português do Brasil, "
              f"com no máximo {MAX_LETRAS - 10} caracteres, engraçada ou carinhosa, e nunca ofende quem lê. "
              "Não use inglês (só termos de informática), emoji nem hashtag. Não copie os exemplos.")
    pedido = ("Exemplos do seu jeito de escrever:\n" + "\n".join(f"- {e}" for e in exemplos) +
              f"\n\nSituação: {SITUACOES[situacao_]}. "
              f"Escreva {POR_LOTE} post-its novos para esta situação, cada um com uma ideia diferente.")
    return [{"role": "system", "content": regras}, {"role": "user", "content": pedido}]


def montar_pedido_nota(nome, jeito, nota):
    """As mensagens para comentar uma anotação que a pessoa liberou. Leva o personagem e a nota, mais nada."""
    regras = (f"Você é {nome}, um bichinho que mora na tela do computador de alguém. {jeito} "
              "A pessoa liberou uma anotação dela para você ler. Escreva post-its curtos para ela sobre o assunto: uma "
              f"pergunta curiosa, um incentivo ou uma brincadeira leve. Cada um é uma frase completa, em português do "
              f"Brasil, com no máximo {MAX_LETRAS - 15} caracteres, falando com a pessoa como \"você\". Cite o assunto da "
              "nota. Prefira perguntas simples. Se o assunto for triste ou de saúde, só carinho, sem piada. "
              "Não invente fatos, não copie a nota inteira, não ofenda, sem inglês, emoji nem hashtag.")
    mensagens = [{"role": "system", "content": regras}]
    for exemplo, frases in EXEMPLOS_NOTA:
        mensagens += [{"role": "user", "content": f"Anotação: {exemplo}"},
                      {"role": "assistant", "content": json.dumps({"frases": frases}, ensure_ascii=False)}]
    return [*mensagens, {"role": "user", "content": f"Anotação: {nota}"}]


def _chave(frase):
    """A frase sem acento, pontuação nem maiúscula, para comparar."""
    sem_acento = unicodedata.normalize("NFD", frase.lower())
    return " ".join(re.findall(r"[a-z0-9]+", sem_acento.encode("ascii", "ignore").decode()))


def _limpar(frase):
    """Tira numeração, aspas em volta, emoji e espaço sobrando."""
    frase = "".join(c for c in frase if unicodedata.category(c) not in ("So", "Sk", "Cs", "Co", "Cn", "Cf", "Mn"))
    return " ".join(_MARCADOR.sub("", frase).split()).strip("\"“”'‘’ ")


def _aceitavel(frase):
    """As regras que uma máquina consegue conferir; se a piada é boa, só você sabe."""
    if not MIN_LETRAS <= len(frase) <= MAX_LETRAS or _PROIBIDO.search(frase) or _GROSSEIRO.search(frase):
        return False
    if any(c.isalpha() and not unicodedata.name(c, "").startswith("LATIN") for c in frase):
        return False
    return not _INGLES & set(re.findall(r"[a-z']+", frase.lower()))


def filtrar(frases, existentes, maiusculas=False):
    """As frases aproveitáveis, limpas e sem repetir (nem quase) as `existentes`."""
    vistas = [_chave(e) for e in existentes]
    boas = []
    for frase in frases:
        if not isinstance(frase, str) or "\n" in frase.strip():
            continue
        frase = _limpar(unicodedata.normalize("NFC", frase))
        chave = _chave(frase)
        if not _aceitavel(frase) or any(SequenceMatcher(None, chave, v).ratio() > PARECIDA for v in vistas):
            continue
        vistas.append(chave)
        boas.append(frase.upper() if maiusculas else frase.lower())
    return boas


class Estoque:
    """
    As falas prontas, num texto com uma [seção] por situação, que você pode editar com o pet aberto.
    A fala usada sai da lista e vai para [ja_usadas], para não se repetir nem ser escrita de novo.
    """

    def __init__(self, path):
        self.path = path
        self._mtime = None
        self._falas = {s: [] for s in (*SITUACOES, USADAS)}

    def _reler(self):
        """Relê o arquivo se ele mudou. Seção desconhecida e linha fora do tamanho são ignoradas."""
        try:
            mtime = self.path.stat().st_mtime_ns
        except OSError:
            mtime = None
        if mtime == self._mtime and mtime is not None:
            return
        self._mtime = mtime
        self._falas = {s: [] for s in (*SITUACOES, USADAS)}
        secao = None
        for linha in read_lines(self.path):
            linha = linha.strip()
            if linha.startswith("[") and linha.endswith("]"):
                secao = linha[1:-1]
            elif linha and not linha.startswith("#") and secao in self._falas and len(linha) <= MAX_LETRAS:
                self._falas[secao].append(linha)

    def _gravar(self):
        linhas = ["# Falas escritas pela IA local, por situação. Pode editar e apagar à vontade.",
                  "# Gostou de uma? Copie para o recadinhos.txt do personagem: lá ela não some depois de usada."]
        for secao, falas in self._falas.items():
            linhas += ["", f"[{secao}]", *falas]
        write_lines(self.path, linhas)
        self._mtime = self.path.stat().st_mtime_ns

    def quantas(self, situacao_):
        """Quantas falas prontas há para a situação."""
        self._reler()
        return len(self._falas[situacao_])

    def mais_vazia(self):
        """A situação com menos falas prontas."""
        return min(SITUACOES, key=self.quantas)

    def juntar(self, situacao_, frases, escritas=(), maiusculas=False):
        """Filtra e guarda frases novas; devolve quantas entraram. `escritas`: as feitas à mão, para não copiar."""
        self._reler()
        existentes = [f for lista in self._falas.values() for f in lista] + list(escritas)
        vagas = MAX_POR_SITUACAO - len(self._falas[situacao_])
        novas = filtrar(frases, existentes, maiusculas)[:max(0, vagas)]
        if novas:
            self._falas[situacao_] += novas
            self._gravar()
        return len(novas)

    def pegar(self, situacao_):
        """Uma fala para agora, que sai da lista; None se não há."""
        self._reler()
        if not self._falas[situacao_]:
            return None
        fala = self._falas[situacao_].pop(random.randrange(len(self._falas[situacao_])))
        self._falas[USADAS] = (self._falas[USADAS] + [fala])[-MAX_USADAS:]
        self._gravar()
        return fala
