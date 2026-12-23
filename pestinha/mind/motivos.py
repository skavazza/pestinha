"""
MOTIVOS - a última coisa que o pet fez e por quê, em uma frase para o monitor neural.

O motivo sai da rede (core/porque.py) quando foi ela que decidiu, ou é um fato (acabou a energia, você pediu).
Se nada na rede explica a ação, a frase diz isso. Fica só na memória do programa: não é gravado.
"""

from ..core.desejos import NOMES as DESEJOS
from ..core.porque import caminho
from ..core.sonhos import situacao_de

SENTIMENTOS = {
    "ALERT": "ficou alerta",
    "FOCUS": "queria trabalhar",
    "CURIOUS": "estava curioso",
    "PLAYFUL": "queria brincar",
    "CALM": "estava calmo",
    "TIRED": "estava cansado",
    "QUIET": "estava quieto",
    "INHIB": "se segurou",
    "FRUSTRATION": "estava frustrado",
    "GLOOM": "estava triste",
}

CAUSAS = {
    "MOTION": "algo se mexeu",
    "TYPING": "você estava digitando",
    "NOVELTY": "apareceu uma novidade",
    "SILENCE": "você estava sem mexer no computador",
    "WORK": "você estava trabalhando",
    "PLAY": "você estava jogando",
    "SOUND": "tocava música",
    "SOCIAL": "você estava conversando",
    "WEB": "você estava navegando",
    "FATIGUE": "a energia dele estava baixa",
    "POKE": "você cutucou",
    "DRAG": "você pegou ele",
    "DISMISS": "você dispensou algo dele",
    "LONELY": "ele sentia a sua falta",
    "CARESS": "você fez carinho",
    "THROW": "você arremessou ele",
    "IMPACT": "ele bateu com força",
    "ANTICIPATE": "ele esperava algo que costuma acontecer",
    "TOY_NEAR": "havia um brinquedo por perto",
    "TOY_TAKEN": "a bolinha foi levada",
    "BOREDOM": "não tinha nada para fazer",
    "PEDIDO": "você quis trabalhar junto",
    "PRESO": "ele estava preso no canto",
    "LEMBRA_FUGA": "ele lembrava de fugas que deram certo",
    "RECUSA": "ele recusou um pedido",
    "PLACA": "a placa do castigo estava por perto",
    "ANTECIPA_PLACA": "ele achava que ia para o canto",
    "VISITA": "você foi visitar ele no canto",
    "RECEIO": "ele tinha receio de fugir",
    "RANCOR": "ele ainda guardava rancor do castigo",
    "INCOMODO": "você insistiu demais",
    "PENDENCIA": "há tarefa sua em aberto",
    "ALIVIO": "você terminou uma tarefa",
}

TRAVESSURAS = {
    "meme": "Trouxe um meme",
    "meme_trabalho": "Trouxe um meme de trabalho",
    "meme_canto": "Deixou um meme num canto",
    "foto": "Trouxe uma foto",
    "bilhete": "Trouxe um bilhete",
    "bilhete_canto": "Deixou um bilhete num canto",
    "bilhete_triste": "Trouxe um bilhete triste",
    "atravessar": "Atravessou a tela",
}
ESTAGIOS = {1: "Começou a reclamar", 2: "Saiu em manifestação", 3: "Entrou em greve", 4: "Começou uma revolução"}


HABITOS = {"convite": "chama você", "travessura": "apronta", "notebook": "senta para trabalhar"}
SITUACOES = {
    "PROGRAMMING": "quando você programa",
    "DESIGNING": "quando você desenha",
    "GAMING": "quando você joga",
    "BROWSING": "quando você navega",
    "SOCIAL": "quando você conversa",
    "MUSIC": "quando você está no programa de música",
    "IDLE": "quando você usa outros programas",
}

BRINCADEIRAS = {"bolhas": "Soprou bolhas de sabão", "novelo": "Foi atrás do novelo de lã",
                "caixa": "Foi entrar na caixa de papelão", "esconde": "Chamou você para o esconde-esconde",
                "pega": "Chamou você para o pega-pega"}
HABILIDADES = {"nadar": "Foi nadar pela tela", "tinta": "Soltou tinta e fugiu", "camuflar": "Ficou camuflado",
               "grudar": "Subiu pela borda da tela"}
SOSSEGO = {"poltrona": "Foi descansar na poltrona", "cafe": "Foi tomar um cafezinho", "biscoito": "Foi comer um biscoito",
           "observar": "Sentou para ver o que você faz", "refletir": "Sentou para refletir"}
OUVINDO = {"dancar": "Começou a dançar", "gingar": "Entrou no gingado", "agitar": "Começou a bater cabeça",
           "relaxar": "Relaxou ouvindo música"}
SONHOS = {"carinho": "o seu carinho", "brincadeira": "a brincadeira com você", "dispensa": "algo que você dispensou",
          "castigo": "o cantinho do castigo"}
ENQUANTO = {"WORK": "enquanto você trabalhava", "PLAY": "enquanto você jogava", "SOUND": "enquanto tocava música",
            "SOCIAL": "enquanto você conversava", "WEB": "enquanto você navegava"}


def sonhando(lembranca):
    """'Sonhando com o seu carinho, enquanto você navegava.'"""
    situacao = ENQUANTO.get(situacao_de(lembranca))
    return f"Sonhando com {SONHOS[lembranca['tipo']]}" + (f", {situacao}." if situacao else ".")


def sonhou(fixou, afrouxou):
    """O que o sonho mudou na memória, em uma frase."""
    if not fixou and not afrouxou:
        return "reviu o dia, e nada mudou na memória"
    partes = [f"{verbo} {n} {'ligação' if n == 1 else 'ligações'}"
              for verbo, n in (("reforçou", fixou), ("enfraqueceu", afrouxou)) if n]
    return "reviu o dia e " + " e ".join(partes)

SENTIU = {"diversao": "diversão", "carinho": "carinho", "irritacao": "irritação", "tristeza": "tristeza"}
LEMBRA = {"PLAYFUL": "diversão", "CALM": "carinho", "FRUSTRATION": "irritação", "GLOOM": "tristeza"}


def ouviu(palavras):
    """O que ele ouviu agora e o que isso desperta: 'Ouviu "passear": lembra diversão.'"""
    ditas = " ".join(palavras.fala)
    conhecidas = [(p, s) for p, s, _f in palavras.conhecidas() if p in palavras.fala]
    if not conhecidas:
        return f'Ouviu "{ditas}": ainda não lembra nada.'
    return f'Ouviu "{ditas}": ' + ", ".join(
        (f'ficou sem "{p}"' if p in palavras.negadas else f"{p} lembra {LEMBRA[s]}") for p, s in conhecidas[:3]) + "."



def entendeu(sentimento, palavras):
    """O que a IA local leu na frase; "" = ela não respondeu, e valem as palavras."""
    if not sentimento:
        return "A IA local não respondeu (o Ollama está aberto?). " + (ouviu(palavras) if palavras.fala else "")
    if sentimento == "nada":
        return "Entendeu a frase, mas ela não mexe com ele."
    return f"Entendeu a frase: sentiu {SENTIU[sentimento]}."


def aprendido(costumes, quantos=3, preferida=None):
    """'Aprendeu com você: chama você mais quando você navega · apronta menos quando você joga', ou None."""
    partes = [f"{HABITOS[h]} {'mais' if v > 0 else 'menos'} {SITUACOES[s]}" for h, s, v in costumes.marcantes(quantos)]
    if preferida:
        partes.insert(0, f"a sua brincadeira preferida é {preferida}")
    return "Aprendeu com você: " + " · ".join(partes) if partes else None


def querendo(desejos):
    """'Quer um cafezinho: você está trabalhando.', ou None."""
    if desejos.nome is None:
        return None
    return f"Quer {'muito ' if desejos.forca >= 0.9 else ''}{DESEJOS[desejos.nome]}: {desejos.porque}."


def frase(acao, trilha):
    """'Foi passear: estava curioso, porque você estava navegando.'"""
    sentimento = next((SENTIMENTOS[p] for p in trilha if p in SENTIMENTOS), None)
    causa = CAUSAS.get(trilha[-1])
    if sentimento and causa:
        return f"{acao}: {sentimento}, porque {causa}."
    if sentimento or causa:
        return f"{acao}: {sentimento or causa}."
    return f"{acao}, sem um motivo forte na rede."


class Motivos:
    """Guarda a última ação, a frase que a explica e quando foi."""

    def __init__(self, brain):
        """Começa sem nada para contar."""
        self.brain = brain
        self.texto = None
        self.quando = 0.0

    def agiu(self, now, acao, alvo=None, causa=None, contra=False):
        """Anota uma ação. `alvo`: a população que a decidiu; `causa`: um fato, quando não foi a rede."""
        self.texto = f"{acao}: {causa}." if causa else frase(acao, caminho(self.brain, alvo, contra))
        self.quando = now
