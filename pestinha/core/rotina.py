"""
ROTINA - em que horas a pessoa costuma estar por perto (só com "Conhecer meus horários" ligado).

Guarda o mínimo: para dias úteis e fins de semana, e para cada hora do dia, a fração do tempo em que houve
alguém no computador e em quantos dias isso foi visto. Sem datas, sem programas, sem histórico.

    V += taxa * (fração da hora - V)        (os primeiros dias pesam mais; depois, TAXA_ROTINA)

Hora em que o programa não estava aberto não ensina nada, e com menos de EVIDENCIA_ROTINA dias ele diz "não sei".
Serve só ao pet: cochilar quando a pessoa costuma estar longe, sentir menos falta e festejar a chegada.
"""

from ..ajustes import EVIDENCIA_ROTINA, TAXA_ROTINA
from ..mathutil import valor_real
from ..store import apagar_arquivo, read_json, write_json

TIPOS_DE_DIA = ("util", "fim")
HORA_MINIMA_S = 1800.0          # s observados para a hora valer
SALTO_MAXIMO_S = 5.0            # computador suspenso: o buraco não conta como tempo visto
PERTO, LONGE = 0.5, 0.2         # fração a partir da qual ele espera a pessoa, e abaixo da qual não espera
DIAS_MAXIMO = 999


class Rotina:
    """O que ele sabe dos horários da pessoa. Vale para todos os personagens."""

    def __init__(self, arquivo, ligada):
        """Lê o que foi aprendido se a opção está ligada; o que estiver estragado é ignorado, hora por hora."""
        self.arquivo = arquivo
        self.horas = {}                 # (tipo de dia, hora) -> (fração, dias vistos)
        self._hora = None               # (data, hora) em andamento, só na memória
        self._visto = self._perto = 0.0
        dados = read_json(arquivo, default=None) if ligada else None
        for tipo in TIPOS_DE_DIA:
            linhas = dados.get(tipo) if isinstance(dados, dict) else None
            for hora in range(24) if isinstance(linhas, dict) else ():
                try:
                    fracao, dias = linhas[str(hora)]
                    self.horas[tipo, hora] = (valor_real(fracao, 0.0, 1.0), int(valor_real(dias, 1, DIAS_MAXIMO)))
                except (KeyError, TypeError, ValueError):
                    continue

    # ---------------- aprender ----------------

    def observar(self, quando, dt, perto):
        """Um instante: `quando` é a data e hora local, `dt` os segundos desde o último, `perto` se há alguém."""
        hora = (quando.date(), quando.hour)
        if hora != self._hora:
            self._fechar_hora()
            self._hora = hora
        if 0 < dt <= SALTO_MAXIMO_S:
            self._visto += dt
            self._perto += dt * bool(perto)

    def _fechar_hora(self):
        """A hora acabou: se foi vista o bastante, vira aprendizado."""
        if self._hora is not None and self._visto >= HORA_MINIMA_S:
            chave = (tipo_do_dia(self._hora[0]), self._hora[1])
            fracao, dias = self.horas.get(chave, (0.0, 0))
            fracao += max(TAXA_ROTINA, 1.0 / (dias + 1)) * (self._perto / self._visto - fracao)
            self.horas[chave] = (min(1.0, max(0.0, fracao)), min(DIAS_MAXIMO, dias + 1))
        self._visto = self._perto = 0.0

    # ---------------- usar ----------------

    def _fracao(self, quando):
        """A fração daquela hora, ou None se ele ainda não sabe."""
        fracao, dias = self.horas.get((tipo_do_dia(quando.date()), quando.hour), (0.0, 0))
        return fracao if dias >= EVIDENCIA_ROTINA else None

    def espera_perto(self, quando):
        """Diz se a pessoa costuma estar no computador nesta hora."""
        fracao = self._fracao(quando)
        return fracao is not None and fracao >= PERTO

    def espera_longe(self, quando):
        """Diz se a pessoa costuma estar longe nesta hora."""
        fracao = self._fracao(quando)
        return fracao is not None and fracao <= LONGE

    def resumo(self):
        """O que ele sabe, em uma frase para a tela de configurações."""
        partes = []
        for tipo, nome in zip(TIPOS_DE_DIA, ("dias úteis", "fins de semana")):
            perto = [h for h in range(24) if self.horas.get((tipo, h), (0.0, 0))[1] >= EVIDENCIA_ROTINA
                     and self.horas[tipo, h][0] >= PERTO]
            if perto:
                partes.append(f"{nome}, {' e '.join(faixas(perto))}")
        if partes:
            return "Ele espera você por perto: " + "; ".join(partes) + "."
        if any(dias >= EVIDENCIA_ROTINA for _fracao, dias in self.horas.values()):
            return "Ele ainda não achou um horário certo em que você costuma estar por perto."
        return f"Ele ainda não conhece os seus horários: precisa ver cada hora em {EVIDENCIA_ROTINA} dias."

    # ---------------- persistência ----------------

    def salvar(self):
        """Grava {tipo de dia: {hora: [fração, dias]}}."""
        dados = {tipo: {} for tipo in TIPOS_DE_DIA}
        for (tipo, hora), (fracao, dias) in sorted(self.horas.items()):
            dados[tipo][str(hora)] = [round(fracao, 3), dias]
        write_json(self.arquivo, dados)

    def esquecer(self):
        """Apaga tudo, da memória e do disco."""
        self.horas, self._hora = {}, None
        self._visto = self._perto = 0.0
        apagar_arquivo(self.arquivo)


def tipo_do_dia(data):
    """'util' de segunda a sexta, 'fim' no sábado e no domingo."""
    return "fim" if data.weekday() >= 5 else "util"


def faixas(horas):
    """[9, 10, 11, 14] -> ['das 9h às 12h', 'das 14h às 15h']."""
    grupos = []
    for h in horas:
        if grupos and grupos[-1][1] == h:
            grupos[-1][1] = h + 1
        else:
            grupos.append([h, h + 1])
    return [f"das {a}h às {b}h" for a, b in grupos]
