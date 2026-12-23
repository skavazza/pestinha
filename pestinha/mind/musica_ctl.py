"""
MÚSICA CONTROLLER - acompanha o que toca, aprende o seu gosto e forma o do pet.

A leitura do sistema e a IA rodam em outras threads, que só devolvem a resposta; aprender é sempre aqui, na thread do Qt.
Num programa de música, vale tudo. Num navegador pode ser aula, reunião ou vídeo: só entra na memória o que a lista ou a IA
disser que é música, e o resto é esquecido sem ser gravado. O nome da música nunca vai para o log.
Da IA só se usa "é música ou não": medida, ela erra o estilo de metade dos artistas que não estão na lista.
"""

import threading

from .. import plataforma
from ..ajustes import LER_MUSICA_S
from ..core.musica import ESTILOS, NAO_E_MUSICA, OUVIU, Escuta, chave, estilo_por_regras, faixa_de
from ..log import log
from ..mathutil import clamp
from ..sense.senses import atividade_da_midia
from .ia_local import Cancelado, OllamaLocal

MANTER_S = 60
OPCOES = {"num_ctx": 1536, "num_predict": 30, "temperature": 0}
ESPERANDO_MAXIMO = 30           # canais do navegador à espera da IA (só na memória)
CONHECE_S = 15.0                # s tocando antes de ele "reconhecer" a música
FORMATO = {"type": "object", "required": ["estilo"],
           "properties": {"estilo": {"type": "string", "enum": [*ESTILOS, NAO_E_MUSICA]}}}
INSTRUCAO = """Você recebe o nome de um artista (ou canal) e o título do que está tocando. Diga o estilo musical do artista.
- samba inclui pagode; rap inclui trap e hip hop; funk é o funk brasileiro (nomes com MC costumam ser funk)
- forro inclui piseiro e arrocha; jazz inclui blues; gospel é música cristã
- instrumental: lo-fi, trilha sonora de filme ou jogo, música para estudar ou dormir
- nao_e_musica: aula, notícia, podcast, vídeo de jogo, tutorial, vlog, reunião, filme
- outro: é música, mas não cabe em nenhum, ou você não conhece o artista"""
EXEMPLOS = [("Nirvana", "Come As You Are", "rock"), ("Zeca Pagodinho", "Verdade", "samba"),
            ("Canal do Código", "Aula 3: listas em Python", NAO_E_MUSICA), ("Jorge & Mateus", "Propaganda", "sertanejo"),
            ("Lofi Girl", "beats to relax/study to", "instrumental"), ("Gabriela Rocha", "Lugar Secreto", "gospel"),
            ("Flow", "Entrevista com um cientista", NAO_E_MUSICA), ("KondZilla", "MC Fioti - Bum Bum Tam Tam", "funk")]


def montar_pedido(artista, titulo):
    """As mensagens para a IA: a instrução, exemplos e o que está tocando."""
    mensagens = [{"role": "system", "content": INSTRUCAO}]
    for a, t, estilo in EXEMPLOS:
        mensagens += [{"role": "user", "content": f"artista: {a}\ntítulo: {t}"},
                      {"role": "assistant", "content": f'{{"estilo": "{estilo}"}}'}]
    return [*mensagens, {"role": "user", "content": f"artista: {artista}\ntítulo: {titulo}"}]


class _Tarefa:
    """Uma chamada em outra thread; `pronta` entrega a resposta (ou o erro) uma vez só."""

    def __init__(self, funcao):
        self.resposta = None
        self._thread = threading.Thread(target=self._rodar, args=(funcao,), daemon=True, name="musica")
        self._thread.start()

    def _rodar(self, funcao):
        try:
            self.resposta = funcao()
        except Exception as erro:                       # nem o sistema nem a IA podem derrubar o pet
            self.resposta = erro

    def pronta(self):
        """Diz se já terminou."""
        return not self._thread.is_alive()


class MusicaController:
    """O que toca agora, o que ele acha disso e o que aprendeu."""

    def __init__(self, pessoa, pet, conhecidos, nova_ia=OllamaLocal):
        self.pessoa, self.pet, self.conhecidos, self.nova_ia = pessoa, pet, conhecidos, nova_ia
        self._e_musica = {}             # chave do canal -> o que a IA disse nesta sessão (None = não conseguiu)
        self._parar_tudo()

    def _parar_tudo(self):
        self.escuta = Escuta()
        self.faixa = None               # a de agora, ou None
        self._leitura = self._tarefa_ia = self._ia = self._artista_ia = None
        self._leu_em = self._proxima = float("-inf")
        self._esperando = {}            # chave do artista -> [faixa, [resultados]], só do navegador
        self._reconheceu = self._acariciou = None

    # ---------------- o que ele acha ----------------

    def estilo(self, faixa):
        """O estilo de uma faixa: o que você disse, o que o programa informa ou o da lista. None se não se sabe."""
        return self.pessoa.estilo_de(faixa.artista) or estilo_por_regras(faixa, self.conhecidos)

    def e_musica(self, faixa):
        """True, False, ou None se ainda não se sabe."""
        if faixa.certa or self.estilo(faixa) or chave(faixa.artista) in self.pessoa.artistas:
            return True
        return self._e_musica.get(chave(faixa.artista))

    @property
    def animo(self):
        """O quanto ele gosta do que toca agora, de -1 a 1; o gosto pelo artista de que você gosta também puxa."""
        if self.faixa is None:
            return 0.0
        return clamp(self.pet.gosto(self.estilo(self.faixa)) + 0.5 * max(0.0, self.pessoa.gosto(self.faixa.artista)),
                     -1.0, 1.0)

    @property
    def estilo_agora(self):
        """O estilo do que toca agora, ou None."""
        return self.estilo(self.faixa) if self.faixa is not None else None

    def carinho(self):
        """Ganhou carinho: passa a gostar mais do que está tocando. Uma vez por música."""
        if self.faixa is not None and self._acariciou != self.faixa and self.estilo(self.faixa):
            self._acariciou = self.faixa
            self.pet.carinho(self.estilo(self.faixa))

    # ---------------- acompanhar ----------------

    def tick(self, now, navegador, pode_ia):
        """
        De 0,5 em 0,5 s. `navegador`: o som dele conta; `pode_ia`: é boa hora de pedir à IA. Devolve a faixa que ele
        acabou de reconhecer como querida, para o app festejar, ou None.
        """
        if self._leitura is not None and self._leitura.pronta():
            lido, self._leitura = self._leitura.resposta, None
            if not isinstance(lido, Exception):
                self._recebeu(self._escolher(lido, navegador), now)
        if self._leitura is None and now >= self._proxima:
            self._proxima = now + LER_MUSICA_S
            self._leitura = _Tarefa(plataforma.midia_tocando)
        self._cuidar_da_ia(pode_ia)
        if (self.faixa is not None and self._reconheceu != self.faixa and self.escuta.segundos >= CONHECE_S):
            self._reconheceu = self.faixa
            if self.pessoa.gosto(self.faixa.artista) >= 0.5 and self.animo >= 0.3:
                return self.faixa
        return None

    def _escolher(self, sessoes, navegador):
        """A faixa que vale: a do programa de música; na falta, a do navegador, se liberado."""
        melhor = None
        for s in sessoes:
            tipo = atividade_da_midia(s["programa"])
            certa = tipo == "MUSIC"
            if not certa and not (navegador and tipo == "BROWSING"):
                continue
            faixa = faixa_de(s["artista"], s["titulo"], certa, s["generos"], self.conhecidos)
            if faixa is not None and (melhor is None or certa):
                melhor = faixa
                if certa:
                    break
        return melhor

    def _recebeu(self, faixa, now):
        """Uma leitura chegou: conta o tempo e aprende com o que se decidiu."""
        dt = max(0.0, now - self._leu_em) if self._leu_em > float("-inf") else 0.0
        self._leu_em = now
        for qual, resultado in self.escuta.tick(faixa, dt):
            self._aprender(qual, resultado)
        self.faixa = faixa if faixa is not None and self.e_musica(faixa) else None

    def _aprender(self, faixa, resultado):
        """Guarda o resultado, ou deixa esperando se ainda não se sabe se aquilo é música."""
        if not self.e_musica(faixa):
            if chave(faixa.artista) in self._e_musica:
                return                                  # não é, ou a IA não soube dizer
            if len(self._esperando) < ESPERANDO_MAXIMO or chave(faixa.artista) in self._esperando:
                self._esperando.setdefault(chave(faixa.artista), []).append((faixa, resultado))
            return
        estilo = self.estilo(faixa)
        self.pessoa.aprender(faixa, resultado, estilo)
        if resultado == OUVIU:
            self.pet.ouviu(estilo, self.pessoa.estilos().get(estilo, 0.0))

    # ---------------- IA: só para saber se é música ----------------

    def _cuidar_da_ia(self, pode):
        """Recolhe a resposta, interrompe se você voltou, ou pergunta por mais um canal do navegador."""
        if self._tarefa_ia is not None:
            if self._tarefa_ia.pronta():
                resposta, self._tarefa_ia = self._tarefa_ia.resposta, None
                self._descobriu(resposta)
            elif not pode:
                self._ia.cancelar()
            return
        if not pode:
            return
        alvo = next(((c, itens[0][0].artista, itens[0][0].titulo) for c, itens in self._esperando.items()
                     if c not in self._e_musica), None)
        if alvo is None:
            return
        ia = self._ia = self.nova_ia()
        self._artista_ia, artista, titulo = alvo
        self._tarefa_ia = _Tarefa(lambda: ia.conversar(montar_pedido(artista, titulo), FORMATO, OPCOES, MANTER_S))

    def _descobriu(self, resposta):
        """Solta o que esperava pela resposta, se for música."""
        if isinstance(resposta, Cancelado):
            return                                      # pergunta de novo na próxima pausa sua
        artista = self._artista_ia
        estilo = resposta.get("estilo") if isinstance(resposta, dict) else None
        if not isinstance(estilo, str) or estilo not in ESTILOS and estilo != NAO_E_MUSICA:
            log(f"[musica] a IA não respondeu: {type(resposta).__name__}")         # nunca o nome no log
            estilo = None
        self._e_musica[artista] = None if estilo is None else estilo != NAO_E_MUSICA
        for faixa, resultado in self._esperando.pop(artista, ()):
            if self._e_musica[artista]:
                self._aprender(faixa, resultado)

    # ---------------- guardar e esquecer ----------------

    def salvar(self):
        """Grava o seu gosto e o dele."""
        self.pessoa.salvar()
        self.pet.salvar()

    def parar(self):
        """Sem permissão ou sem música: esquece o que tocava agora, mas não o que aprendeu."""
        if self._ia is not None:
            self._ia.cancelar()
        if self.faixa is not None or self._leitura is not None or self._esperando or self._leu_em > float("-inf"):
            self._parar_tudo()

    def esquecer(self):
        """A permissão foi desligada: apaga tudo."""
        self.parar()
        self._e_musica.clear()
        self.pessoa.esquecer()
        self.pet.esquecer()
