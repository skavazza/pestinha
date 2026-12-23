"""
DATAS - acha dia e hora num texto em português: "dentista amanhã às 15h" vira ("dentista", quando).

Só regras, sem IA. Serve para oferecer um lembrete, nunca para criar um sozinho: a pessoa confere antes.
"""

import datetime
import re
import unicodedata

HORA_PADRAO = 9                 # dia sem hora
PERIODOS = {"manha": 9, "tarde": 14, "noite": 19, "madrugada": 3}
MESES = ("janeiro", "fevereiro", "marco", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
         "novembro", "dezembro")
SEMANA = ("segunda", "terca", "quarta", "quinta", "sexta", "sabado", "domingo")
FRACOES = {"1/2", "1/3", "2/3", "1/4", "3/4"}     # "1/2 xícara" não é 1º de fevereiro; "dia 1/2" é
NUMEROS = {"um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "meia": 0.5}

_ANTES = r"(?:\b(?:na|no|em|ate|para|pra|nesta|neste|proxima|proximo)\s+)*"
_UTEIS = "segunda|terca|quarta|quinta|sexta"
_RELATIVO = re.compile(r"\b(?:em|daqui a)\s+(\d{1,3}|um|uma|dois|duas|tres|meia)\s*"
                       r"(minutos?|min|horas?|h|dias?|semanas?)\b")
# (regra, o que ela é). "segunda" sozinha pode ser "segunda via": só vale com "feira", "na" ou no fim da ideia
_DIAS = (
    (re.compile(_ANTES + r"\bdepois de amanha\b"), "depois"), (re.compile(_ANTES + r"\bamanha\b"), "amanha"),
    (re.compile(_ANTES + r"\bhoje\b"), "hoje"),
    (re.compile(_ANTES + r"(?:\bdia\s+)?\b(\d{1,2})/(\d{1,2})(?:/(\d{4}|\d{2}))?\b(?!/)"), "data"),
    (re.compile(_ANTES + r"(?:\bdia\s+)?\b(\d{1,2})\s+de\s+(" + "|".join(MESES) + r")\b"), "mes"),
    (re.compile(_ANTES + r"\bdia\s+(\d{1,2})\b"), "dia"),
    (re.compile(_ANTES + rf"\b({_UTEIS})[\s-]feira\b"), "semana"),
    (re.compile(_ANTES + r"\b(sabado|domingo)\b"), "semana"),
    (re.compile(rf"\b(?:na|nesta|proxima|ate)\s+({_UTEIS})\b"), "semana"),
    (re.compile(rf"\b({_UTEIS})(?=\s*$|\s*[,.;]|\s+as\s|\s+\d{{1,2}}\s*[h:])"), "semana"),
)
_HORA = re.compile(r"(\b(?:as|pelas|ate as)\s+)?\b(\d{1,2})(?:\s*h(?:oras?|(\d{2}))?|:(\d{2}))?(\s+e\s+meia)?\b"
                   r"(?:\s+da\s+(manha|tarde|noite|madrugada))?")
_MEIO_DIA = re.compile(r"\b(?:ao\s+)?meio[\s-]dia\b")
_PERIODO = re.compile(r"\b(?:de|a|da)\s+(manha|tarde|noite|madrugada)\b")


def _simples(texto):
    """Minúsculas e sem acento, com o mesmo tamanho: as posições valem para o texto original."""
    return "".join((unicodedata.normalize("NFD", c)[0].lower() or c)[:1] for c in texto)


def _dia(tipo, achado, hoje):
    """A data de uma das regras de _DIAS; ValueError se não existe (31/02)."""
    if tipo in ("hoje", "amanha", "depois"):
        return hoje + datetime.timedelta(days={"hoje": 0, "amanha": 1, "depois": 2}[tipo])
    if tipo == "semana":
        return hoje + datetime.timedelta(days=(SEMANA.index(achado[1]) - hoje.weekday() - 1) % 7 + 1)
    if tipo == "dia":
        data = hoje.replace(day=int(achado[1]))
        if data < hoje:
            data = (hoje.replace(day=1) + datetime.timedelta(days=32)).replace(day=int(achado[1]))
        return data
    mes = int(achado[2]) if tipo == "data" else MESES.index(achado[2]) + 1
    ano = achado[3] if tipo == "data" else None
    if ano:
        return datetime.date(int(ano) + (2000 if len(ano) == 2 else 0), mes, int(achado[1]))
    data = datetime.date(hoje.year, mes, int(achado[1]))
    return data if data >= hoje else data.replace(year=hoje.year + 1)


def _hora(simples, original):
    """(hora, minuto, trecho) da primeira hora escrita, ou None. "estudar 2h" é duração, não hora."""
    achado = _MEIO_DIA.search(simples)
    if achado:
        return 12, 0, achado.span()
    for a in _HORA.finditer(simples):
        prefixo, hora, meia, periodo = a[1], int(a[2]), a[5], a[6]
        minuto = int(a[3] or a[4] or (30 if meia else 0))
        marcada = "h" in a[0][len(prefixo or ""):].split(" da ")[0] or a[4]
        com_as = prefixo and (marcada or "à" in original[a.start():a.start(2)].lower())      # "as 3 provas" não é hora
        if hora > 23 or minuto > 59 or not (com_as or (marcada and (hora >= 7 or a[3] or a[4] or periodo))):
            continue
        if hora < 12 and (periodo in ("tarde", "noite") or (not periodo and 1 <= hora <= 6)):
            hora += 12                              # "às 3" costuma ser da tarde
        return hora, minuto, a.span()
    return None


def achar(texto, agora):
    """(o texto sem a data, quando) se houver um momento futuro; senão, None."""
    texto = unicodedata.normalize("NFC", " ".join(texto.split()))
    simples, base = _simples(texto), datetime.datetime.fromtimestamp(agora)
    if len(simples) != len(texto):
        return None
    trechos, data, alvo = [], None, None
    relativo = _RELATIVO.search(simples)
    if relativo:
        quanto = NUMEROS.get(relativo[1]) or float(relativo[1])
        trechos.append(relativo.span())
        if relativo[2][0] in "mh":
            alvo = base + datetime.timedelta(**{"minutes" if relativo[2][0] == "m" else "hours": quanto})
        else:
            data = base.date() + datetime.timedelta(days=quanto * (7 if relativo[2][0] == "s" else 1))
    else:
        for regra, tipo in _DIAS:
            achado = regra.search(simples)
            if achado and achado[0] not in FRACOES:
                try:
                    data = _dia(tipo, achado, base.date())
                except ValueError:
                    return None
                trechos.append(achado.span())
                break
    if alvo is None:
        coberto = "".join(" " if any(i <= k < f for i, f in trechos) else c for k, c in enumerate(simples))
        hora = _hora(coberto, texto)
        periodo = None if hora or data is None else _PERIODO.search(coberto)
        if data is None and hora is None:
            return None
        if hora:
            trechos.append(hora[2])
        elif periodo:
            trechos.append(periodo.span())
        h, m = hora[:2] if hora else (PERIODOS[periodo[1]] if periodo else HORA_PADRAO, 0)
        alvo = datetime.datetime.combine(data or base.date(), datetime.time(h, m))
        if data is None and alvo <= base:
            alvo += datetime.timedelta(days=1)
    if alvo <= base:
        return None
    resto = "".join(" " if any(i <= k < f for i, f in trechos) else c for k, c in enumerate(texto))
    resto = re.sub(r"\s+([,.;])", r"\1", " ".join(resto.split())).strip(" ,.;:-")
    return (resto if len(resto) > 1 else texto), alvo.timestamp()
