"""
FRASES - do texto que você diz ao pet para um sentido que a rede dele consegue sentir.

Há dois jeitos, e os dois terminam na rede (core/palavras.py):
    regras     negação ("não vamos passear"), intensidade ("muito legal") e pedidos simples. Sempre valem.
    IA local   lê a frase inteira e escolhe UM sentimento de uma lista fixa. Só com a permissão.
Pedido é só das regras: medida, a IA mandou dormir quem disse "estou muito cansado".
A frase é dado, nunca comando: a resposta da IA só vale se for uma das opções daqui.
"""

import re
import unicodedata

NEGACOES = {"nao", "nunca", "jamais", "nem", "sem", "nada"}
FORTES = {"muito", "muita", "super", "demais", "bastante", "tao"}
FRACAS = {"pouco", "pouquinho", "meio"}
ALCANCE_NEGACAO = 3             # palavras depois do "não" que ele inverte
PEDIDOS = {"dormir": ("dormir", "nanar", "descansar", "cochilar"),
           "brincar": ("brincar", "jogar", "bolinha"),
           "trabalhar": ("trabalhar", "estudar", "notebook")}
CHAMADOS = {"vai", "vem", "vamos", "bora", "pode", "hora", "quer", "senta", "va", "venha"}

# sentimento da IA -> quanto acende de cada alvo de palavras.ALVOS (PLAYFUL, CALM, FRUSTRATION, GLOOM)
SENTIMENTOS = {"diversao": (1.0, 0.0, 0.0, 0.0), "carinho": (0.0, 1.0, 0.0, 0.0),
               "irritacao": (0.0, 0.0, 1.0, 0.0), "tristeza": (0.0, 0.0, 0.0, 1.0), "nada": (0.0, 0.0, 0.0, 0.0)}

FORMATO = {"type": "object", "required": ["sentimento"],
           "properties": {"sentimento": {"type": "string", "enum": list(SENTIMENTOS)}}}

INSTRUCAO = """Você lê o que uma pessoa disse ao bichinho de estimação dela e diz o que ele sente ao ouvir.
sentimento:
- diversao: convite para brincar ou passear, festa, notícia boa, piada, animação
- carinho: elogio, amor, agradecimento, desculpa, saudade, consolo, calma
- irritacao: bronca, xingamento, ameaça, proibição, ordem para parar ou sair
- tristeza: a pessoa está triste, cansada ou doente, perda, despedida, solidão
- nada: informação comum, pergunta neutra, sem emoção
Cuidado com a negação: "não vou te deixar" é carinho; "não vamos passear" é tristeza."""

EXEMPLOS = [("vamos pular na piscina", "diversao"), ("você é o melhor amigo do mundo", "carinho"),
            ("larga isso já", "irritacao"), ("perdi meu emprego", "tristeza"), ("comprei pão na padaria", "nada"),
            ("deita e fecha os olhinhos", "carinho"), ("pega a bolinha", "diversao"),
            ("me ajuda com essa planilha", "nada"), ("hoje não tem festa", "tristeza"),
            ("não precisa ter medo", "carinho")]


def montar_pedido(texto):
    """As mensagens para a IA: a instrução, exemplos e a frase."""
    mensagens = [{"role": "system", "content": INSTRUCAO}]
    for frase, sentimento in EXEMPLOS:
        mensagens += [{"role": "user", "content": frase},
                      {"role": "assistant", "content": f'{{"sentimento": "{sentimento}"}}'}]
    return [*mensagens, {"role": "user", "content": texto}]


def ler_resposta(dados):
    """O sentimento de uma resposta da IA; ValueError se fugir das opções."""
    sentimento = dados.get("sentimento") if isinstance(dados, dict) else None
    if not isinstance(sentimento, str) or sentimento not in SENTIMENTOS:
        raise ValueError("a resposta fugiu das opções")
    return sentimento


def termos(texto):
    """O texto em palavras minúsculas e sem acento, com a pontuação que separa ideias."""
    limpo = unicodedata.normalize("NFD", texto.lower())
    limpo = "".join(c for c in limpo if unicodedata.category(c) != "Mn")
    return re.findall(r"\w+|[,.;!?]", limpo)


def analisar(texto):
    """Pelas regras: (palavras negadas, intensidade, pedido ou None)."""
    negadas, falta, intensidade = set(), 0, 1.0
    lista = termos(texto)
    for t in lista:
        if t in ",.;!?":
            falta = 0                       # "não, vamos passear": a vírgula encerra a negação
        elif t in NEGACOES:
            falta = ALCANCE_NEGACAO
        else:
            if falta:
                negadas.add(t)
                falta -= 1
            intensidade = max(intensidade, 1.4) if t in FORTES else 0.6 if t in FRACAS else intensidade
    pedido = None
    if CHAMADOS & set(lista):
        pedido = next((nome for nome, formas in PEDIDOS.items()
                       if any(f in lista and f not in negadas for f in formas)), None)
    return negadas, intensidade, pedido
