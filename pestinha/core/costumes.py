"""
COSTUMES - em que situações vale a pena chamar você, aprontar ou sentar para trabalhar.

Para cada hábito e situação (o tipo de programa que você está usando) guarda um valor de -1 a 1, que anda
um pouco na direção de cada resultado (Rescorla-Wagner, como em conditioning.py):

    V += TAXA_COSTUME * (resultado - V)

O valor vira um ganho sobre o que a rede decidiu: a vontade continua vindo dela, o costume diz se é boa hora.
Com menos de EVIDENCIA_COSTUME resultados o ganho é 1, e o mínimo nunca é zero: ele sempre tenta de novo
de vez em quando, e por isso consegue mudar de ideia. (episodic.py é outra coisa: escolhe QUAL travessura fazer.)
"""

from ..ajustes import EVIDENCIA_COSTUME, TAXA_COSTUME
from ..mathutil import clamp, valor_real
from ..store import read_json, write_json

# ganho (mínimo, máximo) de cada hábito. O do notebook é estreito: SENTAR fica perto do limiar, e com menos
# de 0,6 ele deixaria de sentar até com você trabalhando sem distração nenhuma.
HABITOS = {"convite": (0.35, 1.8), "travessura": (0.35, 1.8), "notebook": (0.6, 1.3)}
SITUACOES = ("PROGRAMMING", "DESIGNING", "GAMING", "BROWSING", "SOCIAL", "MUSIC", "IDLE")   # sem você (AWAY) não conta
MARCANTE = 0.15                 # |V| a partir do qual o costume aparece no monitor
CONTAGEM_MAXIMA = 999


class Costumes:
    """O que costuma dar certo em cada situação, por hábito."""

    def __init__(self, arquivo):
        """Lê o que foi aprendido; o que estiver estragado é ignorado, item por item."""
        self.arquivo = arquivo
        self.valores = {}               # (hábito, situação) -> (V, quantos resultados)
        dados = read_json(arquivo, default=None)
        for habito in HABITOS:
            por_situacao = dados.get(habito) if isinstance(dados, dict) else None
            for situacao in SITUACOES if isinstance(por_situacao, dict) else ():
                try:
                    v, n = por_situacao[situacao]
                    self.valores[habito, situacao] = (valor_real(v, -1.0, 1.0),
                                                      int(valor_real(n, 1, CONTAGEM_MAXIMA)))
                except (KeyError, TypeError, ValueError):
                    continue

    def aprender(self, habito, situacao, resultado):
        """Um resultado de -1 (não queria) a 1 (gostou). Situação desconhecida, como você ausente, não ensina nada."""
        if situacao not in SITUACOES:
            return
        v, n = self.valores.get((habito, situacao), (0.0, 0))
        self.valores[habito, situacao] = (v + TAXA_COSTUME * (clamp(resultado, -1.0, 1.0) - v),
                                          min(CONTAGEM_MAXIMA, n + 1))

    def ganho(self, habito, situacao):
        """Quanto multiplicar a vontade agora: 1 = ainda não sabe, ou tanto faz."""
        v, n = self.valores.get((habito, situacao), (0.0, 0))
        if n < EVIDENCIA_COSTUME:
            return 1.0
        minimo, maximo = HABITOS[habito]
        return 1.0 + v * (maximo - 1.0 if v > 0 else 1.0 - minimo)

    def marcantes(self, quantos):
        """Os costumes mais fortes: [(hábito, situação, V)]."""
        fortes = [(h, s, v) for (h, s), (v, n) in self.valores.items() if n >= EVIDENCIA_COSTUME and abs(v) >= MARCANTE]
        return sorted(fortes, key=lambda item: -abs(item[2]))[:quantos]

    def salvar(self):
        """Grava {hábito: {situação: [V, quantos]}}."""
        dados = {}
        for (habito, situacao), (v, n) in self.valores.items():
            dados.setdefault(habito, {})[situacao] = [round(v, 4), n]
        write_json(self.arquivo, dados, indent=1)
