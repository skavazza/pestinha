"""
CONFIG - caminhos, permissões da sessão, perfis de tempo e pets.

Tudo o que o usuário escolhe na tela inicial mora em memory/permissions.json (ver paths.py)
e é gravado a CADA mudança (se o programa cair, a escolha não se perde).
"""

import random

from .ajustes import BATERIA_FRACA
from .core.desejos import NOMES as DESEJOS
from .core.habilidades import validas
from .core.musica import ESTILOS
from .mathutil import clamp
from .paths import pet_id_valido
from .store import read_json, read_lines, write_json

EMOTIONS = ["feliz", "contente", "observando", "curioso", "bravo", "triste", "assustado", "dramatico"]

EMOTION_NAMES = {
    "feliz": "FELIZ",
    "contente": "CONTENTE",
    "observando": "OBSERVANDO",
    "curioso": "CURIOSO",
    "bravo": "BRAVO",
    "triste": "TRISTE",
    "assustado": "ASSUSTADO",
    "dramatico": "DRAMÁTICO",
    "dormindo": "DORMINDO",
}

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}

PANIC_HOTKEY_TEXT = "Ctrl + Alt + Shift + B"

# ============================================================
# PERMISSÕES
# ============================================================

DEFAULT_PERMISSIONS = {
    "ativo": True,             # False depois do pânico, até religar na tela inicial
    "configurado": False,      # True depois de clicar em Começar: as próximas aberturas pulam a tela
    "pet": "bryan",
    "personalidade": {},       # {pet: {traço: -2..2}}: ajuste seu sobre o temperamento de cada pet (ver TRACOS)
    "travessuras": False,      # interruptor mestre de memes/fotos/bilhetes
    "memes": True,
    "fotos": False,
    "bilhetes": True,
    "falas_ia": False,         # parte dos bilhetes escrita por uma IA neste computador (Ollama)
    "entender_frases": False,  # a IA local lê o que você diz em "Falar com ele..."
    "cutucar": True,
    "carinho": True,           # esfregar o mouse nele = carinho, e ele aprende com isso
    "arrastar": True,
    "pousar_janelas": True,
    "tela_cheia": False,       # experimental: aparecer em jogo/vídeo/apresentação
    "aviso_bateria": False,    # post-it quando a bateria do notebook fica fraca
    "rotina": False,           # grava a timeline por minuto (só categorias); nada usa esses dados ainda
    "horarios": False,         # ele aprende em que horas você costuma estar por perto (core/rotina.py)
    "modo_teste": False,       # desligado por padrão: o modo teste é só para desenvolvimento
    "mostrar_emocao": False,   # só vale com modo_teste ligado
    "bolinha": True,           # a bolinha para ele brincar
    "convite": True,           # entediado, traz a bolinha e chama você para brincar
    "brincadeiras": True,      # bolhas, novelo, caixa, esconde-esconde e pega-pega
    "desejos": True,           # quer coisas: poltrona, cafezinho, biscoito, observar, refletir... (core/desejos.py)
    "habilidades": True,       # as do personagem: o Kraken nada, solta tinta, se camufla e sobe pela borda
    "segurar_cursor": False,   # no pega-pega, ele pode puxar e segurar o cursor por um instante
    "fone": False,             # põe um fone de ouvido quando toca música: lê quais programas estão com som
    "fone_navegador": False,   # o som do navegador também conta como música
    "gosto_musical": False,    # lê o nome da música e aprende o seu gosto (core/musica.py)
    "fogos": True,             # fogo de artifício quando ele fica feliz de verdade (rede)
}

# (chave, rótulo, descrição) na ordem da tela inicial
PERMISSION_GROUPS = [
    ("Travessuras", [
        ("travessuras", "Travessuras", "Interruptor geral: sem ele, nada de memes, fotos ou bilhetes."),
        ("memes", "Trazer memes", "Imagens de pets/<pet>/memes/<emoção>/ e as da internet que você guardar."),
        ("fotos", "Trazer fotos", "Imagens de assets/comum/fotos/."),
        ("bilhetes", "Deixar bilhetes", "Post-its com frases de pets/<pet>/recadinhos.txt."),
        ("falas_ia", "Falas com IA local",
         "Parte dos post-its é escrita por uma IA que roda neste computador, também enquanto você programa. "
         "Precisa do Ollama aberto, com um modelo de conversa instalado (testado com qwen2.5:3b). Gera só com "
         "você longe do teclado, usa cerca de 2 GB de memória por alguns segundos, e nada vai para a internet."),
    ]),
    ("Interação", [
        ("entender_frases", "Entender frases com IA local",
         "Em \"Falar com ele...\", uma IA neste computador lê a frase e diz ao pet só o sentimento dela. Precisa do "
         "Ollama aberto, com um modelo de conversa (testado com qwen2.5:3b), e usa cerca de 2 GB de memória por um "
         "minuto. A frase não é gravada nem vai para a internet. Sem isso, ele usa as palavras que aprendeu."),
        ("cutucar", "Cutucar", "Clicar nele é uma cutucada, e ele reage."),
        ("carinho", "Carinho e aprendizado",
         "Passar o mouse para lá e para cá em cima dele é carinho. Ele aprende a gostar "
         "do que estava acontecendo quando ganhou carinho (e a desgostar de ser dispensado)."),
        ("arrastar", "Arrastar e arremessar", "Segurar, girar com a rodinha e jogar longe."),
        ("pousar_janelas", "Pousar em janelas", "Solto no ar, ele pode cair em cima da barra de título."),
    ]),
    ("Contexto", [
        ("tela_cheia", "Aparecer em tela cheia (experimental)",
         "Por padrão ele some em jogos, vídeos e apresentações."),
        ("aviso_bateria", "Avisar de bateria fraca",
         f"Traz um post-it quando a bateria chega a {BATERIA_FRACA}% fora da tomada. Só em notebooks."),
        ("fone", "Fone de ouvido com música",
         "Quando toca música, mesmo atrás de outras janelas, ele põe um fone e balança. Lê só quais programas estão com "
         "som e o volume: nunca o áudio, o microfone nem o nome da música. Nada é gravado. Por enquanto, só no Windows."),
        ("fone_navegador", "Contar o som do navegador",
         "Para quem ouve música pelo navegador. O Windows não diz o que está tocando: vídeo e reunião também contam."),
        ("gosto_musical", "Aprender meu gosto musical",
         "Ele lê o artista e o título do que está tocando, aprende do que você gosta e passa a gostar também. Guarda só "
         "neste computador, sem datas. No menu dele, em \"Gosto musical...\", você vê tudo e diz o estilo de quem ele não "
         "conhece. Do navegador, só guarda o que a lista de artistas ou a IA local (Ollama) reconhecer como música. "
         "Desligar apaga tudo."),
    ]),
    ("Rotina", [
        ("horarios", "Conhecer meus horários",
         "Ele aprende em que horas você costuma estar no computador: cochila enquanto você está longe, sente menos "
         "falta e festeja a sua chegada. Guarda só uma média por hora do dia, separada em dias úteis e fins de "
         "semana, sem datas nem programas. Desligar apaga o que ele aprendeu."),
        ("rotina", "Registrar minha rotina",
         "Grava 1 linha por minuto em timeline.csv, na pasta de dados: hora, categoria de atividade, "
         "trocas de programa, ocioso. Nunca títulos, sites ou conteúdo. O pet ainda não usa esse histórico."),
    ]),
    ("Brincadeira", [
        ("fogos", "Fogos de artifício", "Quando ele fica muito feliz, a alegria da rede pode soltar um fogo."),
        ("bolinha", "Bolinha", "Uma bolinha para ele brincar. Se você levar para longe, ele reage (pode ficar triste, bravo ou ir atrás)."),
        ("convite", "Convidar para brincar",
         "Entediado, ele traz a bolinha até perto do cursor e espera um pouco. Se você não quiser, ele desiste sem "
         "se frustrar. Não chama durante o foco, enquanto você digita ou trabalha, nem em tela cheia."),
        ("brincadeiras", "Outras brincadeiras",
         "Bolhas de sabão, novelo de lã, caixa de papelão, esconde-esconde e pega-pega. Estão no menu do botão direito, "
         "em Brincar. Com \"Convidar para brincar\" ligado, entediado, ele também começa sozinho, e aprende de quais você "
         "gosta mais."),
        ("desejos", "Desejos",
         "De vez em quando ele quer uma coisa: descansar na poltrona, um cafezinho, um biscoito, ver o que você faz, "
         "refletir, brincar ou carinho. Mostra numa nuvem de pensamento e, na boa hora, realiza sozinho; você também pode "
         "oferecer, em Sossego, no menu do botão direito. Se não der, ele esquece, sem se frustrar. Para ver o que você "
         "faz, ele só acompanha o cursor."),
        ("segurar_cursor", "Segurar o cursor no pega-pega",
         "Quando ele alcança o cursor, pode puxá-lo e segurá-lo por até um segundo e meio, no máximo três vezes por "
         "partida. Nunca clica. Puxar o mouse ou apertar um botão solta na hora. Por enquanto, só no Windows."),
    ]),
    ("Habilidades", [
        ("habilidades", "Habilidades do personagem",
         "Só alguns personagens têm. O Kraken nada pela tela, solta tinta quando se assusta, fica camuflado e sobe pela "
         "borda. Ele não começa enquanto você digita ou trabalha, no foco nem em tela cheia, e desvia do cursor. Também "
         "estão no menu do botão direito."),
    ]),
    ("Teste", [
        ("modo_teste", "Modo teste", "Tempos curtos: travessuras e emoções acontecem em segundos."),
        ("mostrar_emocao", "Mostrar nome da emoção", "Texto pequeno embaixo dele (só no modo teste)."),
    ]),
]


# (chave, nome, descrição, interneurônio, sentido): paciência é o contrário da frustração
TRACOS = [
    ("curiosidade", "Curiosidade", "Passeia mais, chega perto do cursor e se interessa pelo que você faz.", "CURIOUS", 1),
    ("brincadeira", "Vontade de brincar", "Brinca mais com a bolinha, dá mais pulinhos e chama mais você.", "PLAYFUL", 1),
    ("paciencia", "Paciência", "Demora mais para se irritar quando você insiste ou dispensa o que ele traz.", "FRUSTRATION", -1),
]
NIVEL_MAXIMO = 2
# Ganho de cada nível. Faixa medida: mais que isso e ele quase não senta para trabalhar, ou some um dos humores.
GANHO_DO_NIVEL = {-2: 0.55, -1: 0.75, 0: 1.0, 1: 1.3, 2: 1.6}


def personalidade(perms, pet):
    """Os níveis que a pessoa escolheu para este pet, {traço: -2..2}. O que estiver ausente ou inválido vale 0."""
    salvos = perms["personalidade"].get(pet)
    salvos = salvos if isinstance(salvos, dict) else {}
    niveis = {}
    for chave, *_resto in TRACOS:
        nivel = salvos.get(chave, 0)
        niveis[chave] = nivel if type(nivel) is int and nivel in GANHO_DO_NIVEL else 0
    return niveis


def ganhos_da_personalidade(niveis):
    """{interneurônio: ganho} para a rede (ver LIFBrain.ajustar)."""
    return {alvo: GANHO_DO_NIVEL[sentido * niveis[chave]] for chave, _nome, _texto, alvo, sentido in TRACOS}


def ganhos_da_rede(niveis, humor):
    """Personalidade vezes humor, sem sair da faixa medida de GANHO_DO_NIVEL. `humor`: {interneurônio: ganho}."""
    minimo, maximo = GANHO_DO_NIVEL[-NIVEL_MAXIMO], GANHO_DO_NIVEL[NIVEL_MAXIMO]
    ganhos = ganhos_da_personalidade(niveis)
    return {alvo: min(maximo, max(minimo, ganhos.get(alvo, 1.0) * humor.get(alvo, 1.0))) for alvo in {**ganhos, **humor}}


def permissoes_validas(novo):
    """Mantém só as chaves conhecidas e com o mesmo tipo do padrão."""
    return {k: v for k, v in novo.items()
            if k in DEFAULT_PERMISSIONS and type(v) is type(DEFAULT_PERMISSIONS[k])}


def load_permissions(paths):
    """Lê as permissões salvas e completa as que faltam com o padrão (um arquivo antigo continua valendo)."""
    perms = dict(DEFAULT_PERMISSIONS)
    saved = read_json(paths.permissions, default=None)
    if isinstance(saved, dict):
        perms.update(permissoes_validas(saved))
    return perms


def save_permissions(paths, perms):
    """Grava as permissões em memory/permissions.json."""
    write_json(paths.permissions, perms, indent=1)


# ============================================================
# PERFIS DE TEMPO (segundos)
# ============================================================

PROFILES = {
    "teste": {
        "mischief_interval": (20.0, 45.0),
        "max_objects": 3,
        "emotion_tau": 1.5,          # quão rápido a emoção segue o cérebro
        "emotion_dwell": 0.6,        # tempo mínimo numa emoção
        "roam_interval": (2.0, 5.0),
        "drama_window": 15.0,
        "drama_count": 3,
        "away_after": 10.0,
        "righting_after": 3.0,       # tempo tombado antes de tentar levantar
        "learn_rate": 0.004,         # ~5 s de carinho já mudam uma associação
        "cond_rate": 0.12,           # condicionamento: ~10 repetições já criam a antecipação
        # homeostase (s): quanto dura cada reserva
        "energy_span": 300.0,        # acordado e parado, de cheio a vazio
        "humor_dura": 600.0,         # humor: tempo para cair a um terço
        "sonho_espera": 4.0,         # dormindo há este tempo, começa a sonhar
        "sonho_cena": 3.0,           # quanto dura cada lembrança no sonho
        "sleep_recover": 60.0,       # dormindo, de vazio a cheio
        "stim_decay": 40.0,          # estimulação some sem nada acontecer
        "contact_span": 120.0,       # de satisfeito a carente sem interação
        # memória episódica
        "episode_ok": 45.0,          # objeto que fica isso na tela = aceito
        "episode_window": 15.0,      # janela para ver se a ação teve efeito
        "dismiss_patience": 30.0,    # fechar depois disso já não é tão ruim
        "explore": 0.25,             # chance de testar uma ação qualquer
        # protesto: raiva sustentada vira insatisfação
        "grievance_up": 45.0,        # raiva média de 0,4 chega à revolução em ~3,5 min
        "grievance_down": 420.0,     # ignorado, a insatisfação some em ~7 min
        "stage_up": [0.12, 0.4, 0.68, 1.0],  # reclamação, manifestação, greve, revolução
        "stage_dwell": 20.0,         # s mínimos em cada estágio antes de subir (teste)
        "sad_up": 30.0,              # tristeza: ~30 s de tristeza leva ao abandono (sozinho: ~5 min)
        "sad_down": 300.0,
        "sad_stage_up": [0.2, 0.5, 0.8, 1.0],
        "falas_ocioso": 10.0,        # falas com IA: só gera com você parado há este tempo
        "falas_intervalo": 60.0,     # e no máximo um lote a cada tanto
        "stage_hyst": 0.06,          # cartaz só some quando cai este tanto abaixo do limiar
    },
    "normal": {
        "mischief_interval": (300.0, 900.0),
        "max_objects": 3,
        "emotion_tau": 5.0,
        "emotion_dwell": 1.5,
        "roam_interval": (6.0, 15.0),
        "drama_window": 15.0,
        "drama_count": 3,
        "away_after": 60.0,
        "righting_after": 8.0,
        "learn_rate": 0.001,
        "cond_rate": 0.03,
        "energy_span": 3 * 3600.0,
        "humor_dura": 4 * 3600.0,
        "sonho_espera": 60.0,
        "sonho_cena": 12.0,
        "sleep_recover": 20 * 60.0,
        "stim_decay": 240.0,
        "contact_span": 40 * 60.0,
        "episode_ok": 300.0,
        "episode_window": 30.0,
        "dismiss_patience": 60.0,
        "explore": 0.1,
        "grievance_up": 1800.0,      # ~1 h de provocação até a revolução
        "grievance_down": 3600.0,
        "stage_up": [0.25, 0.5, 0.75, 1.0],
        "stage_dwell": 120.0,        # s mínimos em cada estágio antes de subir (normal)
        "sad_up": 2400.0,            # tristeza: ~40 min sozinho ou triste leva ao abandono
        "sad_down": 5400.0,
        "sad_stage_up": [0.25, 0.5, 0.75, 1.0],
        "falas_ocioso": 90.0,
        "falas_intervalo": 1800.0,
        "stage_hyst": 0.12,
    },
}


def load_programas(paths):
    """Lê assets/comum/programas.json: {categoria: [nomes de programa]}. Categoria ou nome inválido é ignorado."""
    salvo = read_json(paths.programas, default=None)
    if not isinstance(salvo, dict):
        return {}
    return {categoria: [nome for nome in nomes if isinstance(nome, str)]
            for categoria, nomes in salvo.items() if isinstance(nomes, list)}


def check_assets(conteudo):
    """Lista o que falta no conteúdo do pet (pets/<pet>/ ou assets/comum/), para avisar em vez de quebrar."""
    warnings = []
    pasta = _relativo(conteudo.proprio)
    if not any(list_memes(conteudo, e) for e in EMOTIONS):
        warnings.append(f"a pasta {_relativo(conteudo.memes)} está vazia: sem memes" if conteudo.memes.exists()
                        else f"sem pasta memes/ em {pasta} nem em assets/comum/: sem memes")
    if not conteudo.notes.exists():
        warnings.append(f"sem recadinhos.txt em {pasta}: sem post-its")
    if not conteudo.signs.exists():
        warnings.append(f"sem cartazes.txt em {pasta}: usando frases neutras")
    return warnings


def _relativo(caminho):
    """Caminho curto para mensagens: só as duas últimas partes da pasta, com a barra no fim."""
    return "/".join(caminho.parts[-2:]) + "/"


def profile(perms):
    """Tempos do pet para o modo escolhido: 'teste' é acelerado, 'normal' é o real."""
    return PROFILES["teste" if perms.get("modo_teste") else "normal"]


# ============================================================
# PETS
# ============================================================

APP_NOME = "Pestinha"             # o programa; cada personagem tem o próprio nome (pets/<pet>.json)
PET_PADRAO = "bryan"
FALA_MAXIMA = 500                 # letras do campo "fala": mais que isso não cabe no pedido à IA local

DEFAULT_PET = {
    "nome": None,                       # sem nome no .json: o id com inicial maiúscula
    "seed": 7,
    "brincadeira": {"bola": 1.0, "arremesso": 0.6, "postit": 0.5},   # pesos: 0 desliga; as outras (core/brincadeiras.py) valem 1
    "temperamento": {},
    "musica": {},                       # {estilo de core/musica.py: gosto de -1 a 1}: com o que ele já nasce
    "desejos": {},                      # pesos dos desejos (core/desejos.py): os que faltam valem 1, e 0 desliga
    "habilidades": (),                  # ver core/habilidades.py
    "fala": "É brincalhão e gentil, com humor leve.",      # o jeito de escrever, contado para a IA local
    "reacao_notebook": "bravo",         # o que sente se arrancarem o notebook: "bravo" ou "triste"
}


def list_pets(paths):
    """Os personagens são os pets/<id>.json com id válido. Pasta de memória não cria personagem."""
    if not paths.pets.exists():
        return [PET_PADRAO]
    names = sorted(p.stem for p in paths.pets.glob("*.json") if pet_id_valido(p.stem))
    return names or [PET_PADRAO]


def escolher_pet(paths, pedido):
    """O pet salvo, se ainda existir; senão o padrão (ou o primeiro que houver)."""
    pets = list_pets(paths)
    if pedido in pets:
        return pedido
    return PET_PADRAO if PET_PADRAO in pets else pets[0]


def _numero_ok(valor, minimo=0.0):
    """Diz se o valor é um número finito e não negativo (ou maior que `minimo`)."""
    return (type(valor) in (int, float) and valor == valor and valor not in (float("inf"),)
            and valor >= minimo)


def _pet_valido(saved):
    """Só os campos do tipo certo entram; o resto fica com o padrão."""
    out = {}
    if isinstance(saved.get("nome"), str) and saved["nome"].strip():
        out["nome"] = saved["nome"]
    if isinstance(saved.get("fala"), str) and saved["fala"].strip():
        out["fala"] = saved["fala"].strip()[:FALA_MAXIMA]
    if type(saved.get("seed")) is int and saved["seed"] >= 0:
        out["seed"] = saved["seed"]
    brinc = saved.get("brincadeira")
    if isinstance(brinc, dict) and all(isinstance(k, str) and _numero_ok(v) for k, v in brinc.items()):
        out["brincadeira"] = dict(brinc)
    temp = saved.get("temperamento")
    if isinstance(temp, dict) and all(isinstance(k, str) and _numero_ok(v) for k, v in temp.items()):
        out["temperamento"] = dict(temp)
    if isinstance(saved.get("habilidades"), list):
        out["habilidades"] = validas(saved["habilidades"])
    desejos = saved.get("desejos")
    if isinstance(desejos, dict):
        out["desejos"] = {k: float(v) for k, v in desejos.items() if k in DESEJOS and _numero_ok(v)}
    gosto = saved.get("musica")
    if isinstance(gosto, dict):
        out["musica"] = {k: clamp(float(v), -1.0, 1.0) for k, v in gosto.items() if k in ESTILOS and _numero_ok(v)}
    if saved.get("reacao_notebook") in ("bravo", "triste"):
        out["reacao_notebook"] = saved["reacao_notebook"]
    if isinstance(saved.get("aparencia"), dict):
        out["aparencia"] = dict(saved["aparencia"])    # cores e acessórios: validados em body/desenho_rosto.py
    return out


def load_pet(paths, name):
    """Carrega o personagem: pets/<pet>.json sobre o padrão, com o nome e o id."""
    pet = dict(DEFAULT_PET)
    saved = read_json(paths.definicao(name), default=None)
    if isinstance(saved, dict):
        pet.update(_pet_valido(saved))
    pet["id"] = name
    if not pet["nome"]:
        pet["nome"] = name.capitalize()
    return pet


# ============================================================
# ASSETS
# ============================================================


def list_images(folder):
    """Imagens (png, jpg, gif, webp, bmp) de uma pasta; pasta inexistente vira lista vazia."""
    if not folder.exists():
        return []
    return [p for p in folder.iterdir() if p.suffix.lower() in IMAGE_EXT]


def list_memes(conteudo, pasta):
    """Memes de uma pasta (uma emoção ou 'trabalhando'): os do pet e os da internet que você guardou para ele."""
    baixados = list_images(conteudo.baixados / pasta) if conteudo.baixados else []
    return list_images(conteudo.memes / pasta) + baixados


def meme_for(conteudo, emotion):
    """Meme da pasta da emoção; se vazia, de qualquer emoção do mesmo pet; se nada, None."""
    own = list_memes(conteudo, emotion)
    if own:
        return random.choice(own)
    every = [img for e in EMOTIONS for img in list_memes(conteudo, e)]
    return random.choice(every) if every else None


def random_photo(fotos_dir):
    """Uma foto ao acaso da pasta de fotos, ou None se não houver."""
    photos = list_images(fotos_dir)
    return random.choice(photos) if photos else None


class Notes:
    """Frases de recadinhos.txt (uma por linha, # é comentário). Relê se o arquivo mudar."""

    def __init__(self, path):
        """Post-its de um arquivo de texto (uma frase por linha), relidos quando o arquivo muda."""
        self.path = path
        self.mtime = None
        self.lines = []
        self.last = None

    def _reload(self):
        """Relê o arquivo só se a data de modificação mudou (assim dá para editar com o pet aberto)."""
        try:
            mtime = self.path.stat().st_mtime
        except OSError:
            self.lines = []
            return
        if mtime == self.mtime:
            return
        self.mtime = mtime
        self.lines = [
            line.strip() for line in read_lines(self.path)
            if line.strip() and not line.lstrip().startswith("#")
        ]

    def has_lines(self):
        """Diz se há algum post-it disponível."""
        self._reload()
        return bool(self.lines)

    def pick(self):
        """Um post-it ao acaso, sem repetir o último quando há outros."""
        self._reload()
        if not self.lines:
            return None
        options = [l for l in self.lines if l != self.last] or self.lines
        self.last = random.choice(options)
        return self.last
