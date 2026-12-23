"""
AJUSTES - todos os números que dão o jeito do pet, em um lugar só.

Mudar um valor aqui muda o comportamento. Ao importar, `validar()` confere os
tipos e os limites de cada valor e, se algo estiver fora, levanta ValueError
com a lista completa dos problemas (o programa não sobe com ajuste errado).

Os perfis de tempo (teste e normal) ficam em `pestinha/config.py`.
"""

# ---------------------------------------------------------------------------
# Interação com o mouse
# ---------------------------------------------------------------------------
COOLDOWN_CUTUCADA = 0.25        # s entre cutucadas que contam
# Insistência: soma a cada interação e passa sozinha. Acima do que é "livre", incomoda e frustra.
INSISTENCIA_CUTUCADA = 1.0      # por cutucada
INSISTENCIA_ARREMESSO = 1.5     # por arremesso
INSISTENCIA_SEGURAR = 0.5       # por segundo segurando ele
INSISTENCIA_ACORDAR = 4.0       # acordar ele
INSISTENCIA_LIVRE = 4.0         # até aqui é só brincadeira
INSISTENCIA_MAXIMA = 10.0       # incômodo máximo
INSISTENCIA_TAU = 25.0          # s para passar sozinha
INSISTENCIA_TAU_CARINHO = 4.0   # s para passar com carinho
TEMPO_MAX_CUTUCADA_MS = 350     # ms: clique mais longo que isso não é cutucada
DISTANCIA_INICIO_ARRASTE = 5    # px que o mouse precisa andar para virar arraste
VELOCIDADE_ARREMESSO = 700      # px/s: soltar mais rápido que isso é arremesso
JANELA_CARINHO = 1.2            # s analisados para reconhecer o carinho
TROCAS_CARINHO = 3              # trocas de direção em JANELA_CARINHO para ser carinho
DESLOCAMENTO_CARINHO = 60       # px percorridos em JANELA_CARINHO para ser carinho
DURACAO_CARINHO = 0.4           # s que o carinho dura depois do último esfregão

# ---------------------------------------------------------------------------
# Batidas e reflexos
# ---------------------------------------------------------------------------
BATIDA_FORTE = 1500             # px/s: batida que ele sente
BATIDA_TONTA = 2000             # px/s: batida que deixa ele tonto
DURACAO_TONTURA = 1.6           # s olhando em volta depois de uma batida tonta
INTERVALO_BATIDA = 0.6          # s: quiques da mesma batida não contam de novo
ATIVIDADE_MINIMA_VOO = 4.0      # Hz: abaixo disso o reflexo de voo é só alegria
SILENCIO_MOUSE = 0.4            # s sem o cursor andar para o teclado contar

# ---------------------------------------------------------------------------
# Cutucada e a resposta medida na rede
# ---------------------------------------------------------------------------
ESPERA_MEDIDA_CUTUCADA = 0.5    # s depois da cutucada em que se mede a resposta
HZ_RESPOSTA_CHEIA = 6.0         # aumento de CHEER que vale resposta 1,0
RESPOSTA_MINIMA = 0.12          # abaixo disso ele só pisca e olha
RECOMPENSA_CARINHO = 1.0        # recompensa por segundo de carinho (aprendizado)
PUNICAO_DISPENSA = -0.6         # recompensa negativa depois de dispensar
DISPENSA_RAPIDA = 3.0           # s: fechou tão rápido assim = dispensa "na cara"
PENALIDADE_DISPENSA = 1.0       # s em que a dispensa pesa no aprendizado

# ---------------------------------------------------------------------------
# Física do corpo (núcleo)
# ---------------------------------------------------------------------------
GRAVIDADE = 2200.0              # px/s² do pet e da bolinha
QUICA = 0.35                    # quanto da velocidade sobra depois de quicar
ATRITO_CHAO = 6.0               # 1/s
ARRASTO_AR = 0.15               # 1/s
ARRASTO_GIRO_AR = 0.8           # 1/s
MOLA_ENDIREITAR = 60.0          # força que ajeita o corpo tombado
AMORTECIMENTO_ENDIREITAR = 9.0
GIRO_MAXIMO = 1000.0            # graus/s
BOTOES_JANELA = 150             # px à direita da janela onde ele não pousa

# ---------------------------------------------------------------------------
# Bolinha
# ---------------------------------------------------------------------------
RAIO_BOLINHA = 18               # px
PERTO_BOLINHA = 170             # px: perto dele
LONGE_BOLINHA = 420             # px: longe o bastante para ter sido "levada"
MEMORIA_SOLTURA = 4.0           # s: depois de soltar, ainda conta como "você mexeu"
REPOUSO_BATIDA = 0.45           # quanto da velocidade sobra depois de bater
INTERVALO_CURSOR = 0.25         # s: o cursor não chuta a bolinha de novo logo depois

# ---------------------------------------------------------------------------
# Brincadeira
# ---------------------------------------------------------------------------
ALCANCE_BRINCADEIRA = 240       # px: a bolinha precisa estar perto dele
TEMPO_VOO_ARREMESSO = 0.7       # s de voo do arremesso até o cursor
INTERVALO_BRINCADEIRA = (2.5, 5.0)   # s entre tentativas de brincar
GANHO_CONVITE = 0.003           # convites por segundo, por Hz de vontade de brincar mais curiosidade, com tédio
ESPERA_CONVITE_S = 12.0         # s que ele espera ao lado da bolinha antes de desistir
RODADAS_CONVITE = 5             # quantas vezes seguidas ele busca a bolinha que você joga
INTERVALO_CONVITE_S = 900.0     # s entre convites; cada um ignorado aumenta mais um tanto destes
INTERVALO_CONVITE_TESTE_S = 30.0    # o mesmo, no modo teste
TAXA_PREFERENCIA = 0.2          # quanto cada resultado muda o gosto por uma brincadeira (core/brincadeiras.py)
FORCA_PREFERENCIA = 0.9         # gosto de -1 a 1 vira peso de 0,4 a 2,5 no sorteio da brincadeira
FORCA_ESTADO = 2.0              # sono, animação ou curiosidade no máximo: a brincadeira que combina pesa 1 + isto
DESEJO_PRIMEIRO_S = 120.0       # s depois de abrir o programa até o primeiro desejo (core/desejos.py)
DESEJO_INTERVALO_S = 900.0      # s sem querer nada, depois de realizar ou esquecer
DESEJO_INTERVALO_TESTE_S = 15.0     # o mesmo, no modo teste
DESEJO_CRESCE_S = 900.0         # s até o desejo ficar o mais forte possível
DESEJO_DURA_S = 7200.0          # s acordado até ele esquecer o que queria
DESEJO_MOSTRA_S = 240.0         # s entre uma nuvem de pensamento e outra
PENSAMENTO_DESEJO_S = 5.0       # e quanto cada uma fica
GANHO_DESEJO = 0.01             # por segundo: chance de resolver realizar, com o desejo no máximo
TAXA_DESEJO = 0.1               # quanto realizar um desejo o faz gostar mais daquilo
FORCA_DESEJO = 0.7              # gosto aprendido no máximo dobra o peso no sorteio
SACIEDADE_S = 5400.0            # s até poder querer a mesma coisa como antes
FOME_S = 10800.0                # s acordado de sem fome nenhuma a fome total
POLTRONA_S = 90.0               # s descansando na poltrona
CAFE_S = 60.0                   # s tomando café
BISCOITO_S = 12.0               # s comendo um biscoito
OBSERVAR_S = 120.0              # s vendo o que você faz
REFLETIR_S = 60.0               # s refletindo
DESCANSO_POLTRONA_S = 1200.0    # s de poltrona que encheriam a energia, acordado
ENERGIA_CAFE = 0.06             # energia que um cafezinho dá
GANHO_HABILIDADE = 0.002        # habilidades por segundo, por Hz de WANDER mais SETTLE (core/habilidades.py)
INTERVALO_HABILIDADE_S = 600.0  # s entre uma habilidade e outra, por vontade dele
INTERVALO_HABILIDADE_TESTE_S = 30.0     # o mesmo, no modo teste
MUSICA_VOLUME = 0.002           # de 0 a 1: abaixo disto, o programa está em silêncio (sense/som.py)
MUSICA_LIGA_S = 4.0             # s de som seguido até ele pôr o fone
MUSICA_FALHA_S = 2.0            # silêncio maior que este recomeça a conta de cima
MUSICA_DESLIGA_S = 10.0         # s de silêncio até tirar o fone: a pausa entre duas faixas não conta
LER_MUSICA_S = 3.0              # s entre uma leitura e outra do que está tocando (mind/musica_ctl.py)
MUSICA_OUVIDA_S = 60.0          # s da mesma música para contar que você ouviu
MUSICA_PULADA_S = 20.0          # trocar antes disto é não querer
TAXA_MUSICA = 0.2               # quanto cada música muda o que ele sabe do seu gosto (core/musica.py)
CONVIVIO_MUSICA = 0.02          # quanto ele passa a gostar de um estilo a cada música ouvida com você
INTERVALO_FESTA_MUSICA_S = 1800.0   # s entre um pulinho e outro ao reconhecer uma música querida
INTERVALO_HUMOR_MUSICA_S = 300.0    # e entre uma melhora de humor e outra por causa de música
DANCA_S = 30.0                  # s dançando, gingando ou batendo cabeça (core/musica.py)
DESCANSO_DANCA_S = 20.0         # e s só balançando, antes de dançar de novo
BATIDA_HZ = 0.8                 # balanços por segundo com o fone
BATIDA_GRAUS = 3.0              # e quanto ele inclina
NOTINHA_CADA_S = 7.0            # s entre uma notinha e outra
NOTINHA_DURA_S = 2.6            # s até ela sumir
NADO_S = 16.0                   # s nadando antes de descer
CAMUFLADO_S = 30.0              # s camuflado antes de voltar à cor sozinho
OPACIDADE_CAMUFLADO = 0.14      # quanto dele ainda se vê
GRUDADO_S = 15.0                # s pendurado na borda da tela
ESPERA_ESCONDE_S = 40.0         # s escondido antes de aparecer sozinho
SEGURA_CURSOR_S = 1.5           # s que ele segura o cursor, no máximo, e só com a permissão
PUXAO_SOLTA_PX = 90.0           # px que você precisa puxar para ele soltar o cursor
TAXA_COSTUME = 0.2              # quanto cada resultado muda o costume daquela situação (core/costumes.py)
EVIDENCIA_COSTUME = 3           # resultados numa situação antes de o costume valer
SENTADO_EM_PAZ_S = 300.0        # s sentado sem ninguém tirar: conta como boa hora para trabalhar junto
FORCA_SONHO = 0.8               # quanto da intensidade original uma lembrança tem no sonho
CENAS_SONHO = 5                 # cenas por sonho, no máximo
REFORCO_SONHO = 1.2             # o que se repetiu no dia fica este tanto mais forte (core/sonhos.py)
ESQUECE_SONHO = 0.5             # o que aconteceu uma vez só fica com este tanto
FORCA_HUMOR = 0.25              # quanto o humor no extremo muda cada ganho da rede (core/humor.py)
SONO_CURA_HUMOR = 0.4           # parte de um humor ruim que some quando ele dorme até descansar
ROSTO_HUMOR = 0.15              # quanto o humor no extremo aparece no rosto em repouso (valência)
TAXA_ROTINA = 0.15              # quanto cada dia muda a rotina daquela hora (core/rotina.py)
EVIDENCIA_ROTINA = 4            # dias vistos numa hora antes de ele contar com ela
AUSENCIA_CHEGADA_S = 1200.0     # s longe do computador para a volta contar como chegada
PERTO_ATE_S = 300.0             # s sem teclado nem mouse em que você ainda conta como presente
COCHILO_ENERGIA = 0.45          # abaixo disso, sozinho numa hora em que você costuma estar longe, ele cochila
TAXA_FRASE = 0.12               # o mesmo, quando quem diz o sentimento é a IA local, que às vezes erra
TAXA_PALAVRA = 0.35             # quanto cada acontecimento ensina sobre o que foi dito (core/palavras.py)
FORCA_PALAVRA = 0.05            # empurrão de um neurônio de palavra na rede (fração do limiar)
INTERVALO_PAPEL = 0.45          # s entre bolinhas de papel na revolução

# ---------------------------------------------------------------------------
# Protesto (raiva) e tristeza
# ---------------------------------------------------------------------------
LIMITES_ESTAGIO = [0.25, 0.5, 0.75, 1.0]   # insatisfação para entrar em 1, 2, 3, 4
HISTERESE = 0.12                # para sair de um estágio, cair isso abaixo
INSATISFACAO_MAXIMA = 1.3
ALIVIO_CARINHO = 0.3            # por segundo de carinho
REPRESSAO = 0.15                # cartaz arrancado à força
CRESCIMENTO_BANDEIRA = 0.25     # cada revolução: bandeira 25% maior
ESCALA_MAXIMA = 2.0
TEMPO_CARTAZ_FIM = 3.5          # s que o cartaz de fim (acordo ou volto) fica

# ---------------------------------------------------------------------------
# Travessuras
# ---------------------------------------------------------------------------
TAMANHO_MEME = 230              # px, lado maior de um meme entregue
TAMANHO_MEME_BAIXADO = 380      # px, lado maior de um meme da internet (o texto deles é miúdo)
TAMANHO_MEME_CANTO = 120        # px, meme pequeno de revolta no cantinho
CHANCE_FALA_NOTA = 0.4          # parte dos post-its sobre uma anotação que ele pode ler, se houver fala pronta
COBRANCA_MINIMA_S = 1200.0      # s, no mínimo, entre duas cobranças de tarefas anotadas (mind/notas_ctl.py)
COBRANCA_RECUPERA_S = 5400.0    # s para a pendência voltar a pesar inteira depois de uma cobrança
LIMIAR_COBRAR_HZ = 10.0         # COBRAR acima disso, em média de COBRANCA_FIRME_S: cobra
COBRANCA_FIRME_S = 20.0
CHANCE_FALA_IA = 0.33           # parte dos post-its que vem da IA local, quando ligada e com fala pronta
VOLTA_RECENTE_S = 180.0         # s depois de você voltar em que a situação ainda é "voltou"
MEMORIA_SOBRA_GB = 0.5          # GB que precisam sobrar livres com o modelo da IA local carregado

# ---------------------------------------------------------------------------
# Fogos de artifício
# ---------------------------------------------------------------------------
TAMANHO_JANELA_FOGOS = 420      # px
TEMPO_FOGUETE = 0.55            # s que o foguete leva para subir
GRAVIDADE_FOGOS = 260.0         # px/s² das partículas
VIDA_PARTICULA = 1.8            # s
ESPERA_FOGOS = 40.0             # s entre um fogo e outro
EUFORIA_MAXIMA = 1.5

# ---------------------------------------------------------------------------
# Mesa (notebook)
# ---------------------------------------------------------------------------
FOCO_MAXIMO_HZ = 6.0           # taxa da população FOCUS que vale foco 1,0
FRACAO_ESCONDIDA_NOTEBOOK = 0.70  # fração da altura do pet escondida atrás da tampa do notebook
DESLOCAMENTO_NOTEBOOK_X = 0.3    # fração da largura do notebook: o pet senta deslocado para a direita, como na foto de referência
ALCANCE_NOTEBOOK = 300          # px: arrastar o notebook além disso faz o pet levantar e reagir
EXCLAMACAO_SEGUNDOS = 1.2       # quanto tempo fica o "!" de quem quer trabalhar e o notebook está longe
INSATISFACAO_NOTEBOOK = 0.35    # quanto a insatisfação sobe quando ele é arrancado da mesa (máximo 1,3)
PEDIDO_VALIDADE_S = 60.0        # s em que um pedido para trabalhar ainda vale
PEDIDO_NO_FOCO = 0.6            # 0 a 1: na sessão de foco, quanto ele é chamado a trabalhar junto
BATERIA_FRACA = 20              # %: abaixo disso, fora da tomada, sai o aviso (se ligado)
INTERVALO_BATERIA_S = 60.0      # s entre uma leitura da bateria e outra
ESPERA_ENTREGA_S = 20.0         # s que um lembrete espera ele ficar livre antes de aparecer num canto
FOCO_ATRASO_MAXIMO_S = 600.0    # fim de foco mais atrasado que isso (computador suspenso) não é avisado
AUSENCIA_VALE_PAUSA_S = 300.0   # s longe do computador que já contam como pausa
JANELA_PEDIDOS_S = 900.0        # s em que os pedidos contam para a frustração

FELIZ_APOS_CARINHO = 1.5        # s com os olhinhos fechados de felicidade depois do último carinho

# ---------------------------------------------------------------------------
# DECISÕES PELA REDE: cada uma é um neurônio motor. O limiar é a taxa de disparo
# (Hz) dele; a frequência de uma travessura ou de uma bolinha é a taxa vezes o ganho.
# ---------------------------------------------------------------------------
LIMIAR_SENTAR_HZ = 6.0          # SENTAR acima disso: senta
LIMIAR_LEVANTAR_HZ = 3.0        # SENTAR abaixo disso: levanta (histerese)
LIMIAR_FUGA_HZ = 2.0            # FUGIR acima disso enche a vontade de fugir; abaixo, ela vaza
CARGA_FUGA_HZ_S = 300.0         # Hz·s acima do limiar para a vontade encher (bravo: ~30 s; entediado: ~50 s)
LIMIAR_CANTO_HZ = 3.0           # CANTO acima disso: vai para o cantinho
GANHO_TRAVESSURA = 0.002        # travessuras por segundo, por Hz do motor TRAVESSURA
GANHO_CARTAZ = 0.5              # cartazes por segundo, por Hz do motor CARTAZ
GANHO_PAPEL = 0.05              # bolinhas de papel por segundo, por Hz do motor PAPEL

# ---------------------------------------------------------------------------
# Rosto e janela
# ---------------------------------------------------------------------------
LADO_JANELA_PET = 200         # px da janela transparente do corpo
ZZZ_QUANTIDADE = 3
ZZZ_PERIODO = 2.4               # s que cada Z leva para subir e sumir

# ---------------------------------------------------------------------------
# Validação
# ---------------------------------------------------------------------------

# nome: (tipo, mínimo, máximo) para números; listas e tuplas têm regra própria
_LIMITES = {
    "COOLDOWN_CUTUCADA": (float, 0.0, 5.0),
    "INSISTENCIA_CUTUCADA": (float, 0.0, 10.0),
    "INSISTENCIA_ARREMESSO": (float, 0.0, 10.0),
    "INSISTENCIA_SEGURAR": (float, 0.0, 10.0),
    "INSISTENCIA_ACORDAR": (float, 0.0, 10.0),
    "INSISTENCIA_LIVRE": (float, 0.0, 9.0),
    "INSISTENCIA_MAXIMA": (float, 9.5, 100.0),
    "INSISTENCIA_TAU": (float, 0.5, 3600.0),
    "INSISTENCIA_TAU_CARINHO": (float, 0.5, 3600.0),
    "TEMPO_MAX_CUTUCADA_MS": (int, 50, 2000),
    "DISTANCIA_INICIO_ARRASTE": (int, 0, 100),
    "VELOCIDADE_ARREMESSO": (float, 100.0, 5000.0),
    "JANELA_CARINHO": (float, 0.1, 10.0),
    "TROCAS_CARINHO": (int, 1, 20),
    "DESLOCAMENTO_CARINHO": (float, 0.0, 1000.0),
    "DURACAO_CARINHO": (float, 0.0, 10.0),
    "BATIDA_FORTE": (float, 100.0, 10000.0),
    "BATIDA_TONTA": (float, 100.0, 10000.0),
    "DURACAO_TONTURA": (float, 0.0, 10.0),
    "INTERVALO_BATIDA": (float, 0.0, 10.0),
    "ATIVIDADE_MINIMA_VOO": (float, 0.0, 100.0),
    "SILENCIO_MOUSE": (float, 0.0, 10.0),
    "ESPERA_MEDIDA_CUTUCADA": (float, 0.0, 5.0),
    "HZ_RESPOSTA_CHEIA": (float, 0.1, 100.0),
    "RESPOSTA_MINIMA": (float, 0.0, 1.0),
    "RECOMPENSA_CARINHO": (float, 0.0, 10.0),
    "PUNICAO_DISPENSA": (float, -10.0, 0.0),
    "DISPENSA_RAPIDA": (float, 0.0, 60.0),
    "PENALIDADE_DISPENSA": (float, 0.0, 60.0),
    "GRAVIDADE": (float, 0.0, 100000.0),
    "QUICA": (float, 0.0, 1.0),
    "ATRITO_CHAO": (float, 0.0, 100.0),
    "ARRASTO_AR": (float, 0.0, 100.0),
    "ARRASTO_GIRO_AR": (float, 0.0, 100.0),
    "MOLA_ENDIREITAR": (float, 0.0, 10000.0),
    "AMORTECIMENTO_ENDIREITAR": (float, 0.0, 1000.0),
    "GIRO_MAXIMO": (float, 0.0, 100000.0),
    "BOTOES_JANELA": (int, 0, 1000),
    "RAIO_BOLINHA": (int, 4, 200),
    "PERTO_BOLINHA": (int, 1, 2000),
    "LONGE_BOLINHA": (int, 1, 5000),
    "MEMORIA_SOLTURA": (float, 0.0, 60.0),
    "REPOUSO_BATIDA": (float, 0.0, 1.0),
    "INTERVALO_CURSOR": (float, 0.0, 10.0),
    "ALCANCE_BRINCADEIRA": (int, 1, 5000),
    "TEMPO_VOO_ARREMESSO": (float, 0.05, 10.0),
    "GANHO_CONVITE": (float, 0.0, 1.0),
    "ESPERA_CONVITE_S": (float, 1.0, 120.0),
    "RODADAS_CONVITE": (int, 1, 100),
    "INTERVALO_CONVITE_S": (float, 0.0, 86400.0),
    "INTERVALO_CONVITE_TESTE_S": (float, 0.0, 86400.0),
    "TAXA_PREFERENCIA": (float, 0.0, 1.0),
    "FORCA_PREFERENCIA": (float, 0.0, 3.0),
    "FORCA_ESTADO": (float, 0.0, 10.0),
    "MUSICA_VOLUME": (float, 0.0, 1.0),
    "MUSICA_LIGA_S": (float, 0.0, 60.0),
    "MUSICA_FALHA_S": (float, 0.5, 60.0),
    "MUSICA_DESLIGA_S": (float, 0.5, 300.0),
    "LER_MUSICA_S": (float, 0.5, 60.0),
    "MUSICA_OUVIDA_S": (float, 5.0, 600.0),
    "MUSICA_PULADA_S": (float, 0.0, 60.0),
    "TAXA_MUSICA": (float, 0.0, 1.0),
    "CONVIVIO_MUSICA": (float, 0.0, 1.0),
    "INTERVALO_FESTA_MUSICA_S": (float, 0.0, 86400.0),
    "INTERVALO_HUMOR_MUSICA_S": (float, 0.0, 86400.0),
    "DANCA_S": (float, 1.0, 3600.0),
    "DESCANSO_DANCA_S": (float, 0.0, 3600.0),
    "BATIDA_HZ": (float, 0.1, 3.0),
    "BATIDA_GRAUS": (float, 0.0, 15.0),
    "NOTINHA_CADA_S": (float, 1.0, 600.0),
    "NOTINHA_DURA_S": (float, 0.5, 10.0),
    "DESEJO_PRIMEIRO_S": (float, 0.0, 86400.0),
    "DESEJO_INTERVALO_S": (float, 0.0, 86400.0),
    "DESEJO_INTERVALO_TESTE_S": (float, 0.0, 3600.0),
    "DESEJO_CRESCE_S": (float, 1.0, 86400.0),
    "DESEJO_DURA_S": (float, 60.0, 604800.0),
    "DESEJO_MOSTRA_S": (float, 5.0, 86400.0),
    "PENSAMENTO_DESEJO_S": (float, 0.5, 60.0),
    "GANHO_DESEJO": (float, 0.0, 10.0),
    "TAXA_DESEJO": (float, 0.0, 1.0),
    "FORCA_DESEJO": (float, 0.0, 3.0),
    "SACIEDADE_S": (float, 1.0, 604800.0),
    "FOME_S": (float, 60.0, 604800.0),
    "POLTRONA_S": (float, 5.0, 3600.0),
    "CAFE_S": (float, 5.0, 3600.0),
    "BISCOITO_S": (float, 2.0, 600.0),
    "OBSERVAR_S": (float, 5.0, 3600.0),
    "REFLETIR_S": (float, 5.0, 3600.0),
    "DESCANSO_POLTRONA_S": (float, 60.0, 86400.0),
    "ENERGIA_CAFE": (float, 0.0, 0.5),
    "GANHO_HABILIDADE": (float, 0.0, 1.0),
    "INTERVALO_HABILIDADE_S": (float, 0.0, 86400.0),
    "INTERVALO_HABILIDADE_TESTE_S": (float, 0.0, 3600.0),
    "NADO_S": (float, 1.0, 120.0),
    "CAMUFLADO_S": (float, 1.0, 600.0),
    "OPACIDADE_CAMUFLADO": (float, 0.05, 1.0),
    "GRUDADO_S": (float, 1.0, 600.0),
    "ESPERA_ESCONDE_S": (float, 5.0, 600.0),
    "SEGURA_CURSOR_S": (float, 0.1, 3.0),
    "PUXAO_SOLTA_PX": (float, 10.0, 400.0),
    "TAXA_COSTUME": (float, 0.0, 1.0),
    "EVIDENCIA_COSTUME": (int, 1, 100),
    "SENTADO_EM_PAZ_S": (float, 1.0, 86400.0),
    "FORCA_SONHO": (float, 0.0, 1.0),
    "CENAS_SONHO": (int, 1, 20),
    "REFORCO_SONHO": (float, 1.0, 2.0),
    "ESQUECE_SONHO": (float, 0.0, 1.0),
    "FORCA_HUMOR": (float, 0.0, 0.6),
    "SONO_CURA_HUMOR": (float, 0.0, 1.0),
    "ROSTO_HUMOR": (float, 0.0, 0.5),
    "TAXA_ROTINA": (float, 0.0, 1.0),
    "EVIDENCIA_ROTINA": (int, 1, 100),
    "AUSENCIA_CHEGADA_S": (float, 60.0, 86400.0),
    "PERTO_ATE_S": (float, 1.0, 3600.0),
    "COCHILO_ENERGIA": (float, 0.2, 0.6),
    "TAXA_FRASE": (float, 0.0, 1.0),
    "TAXA_PALAVRA": (float, 0.0, 1.0),
    "FORCA_PALAVRA": (float, 0.0, 1.0),
    "INTERVALO_PAPEL": (float, 0.05, 60.0),
    "HISTERESE": (float, 0.0, 1.0),
    "INSATISFACAO_MAXIMA": (float, 0.1, 10.0),
    "ALIVIO_CARINHO": (float, 0.0, 10.0),
    "REPRESSAO": (float, 0.0, 10.0),
    "CRESCIMENTO_BANDEIRA": (float, 0.0, 10.0),
    "ESCALA_MAXIMA": (float, 1.0, 10.0),
    "TEMPO_CARTAZ_FIM": (float, 0.0, 60.0),
    "TAMANHO_MEME": (int, 16, 2000),
    "TAMANHO_MEME_BAIXADO": (int, 16, 2000),
    "TAMANHO_MEME_CANTO": (int, 16, 2000),
    "CHANCE_FALA_NOTA": (float, 0.0, 1.0),
    "COBRANCA_MINIMA_S": (float, 60.0, 86400.0),
    "COBRANCA_RECUPERA_S": (float, 60.0, 86400.0),
    "LIMIAR_COBRAR_HZ": (float, 0.0, 200.0),
    "COBRANCA_FIRME_S": (float, 1.0, 600.0),
    "CHANCE_FALA_IA": (float, 0.0, 1.0),
    "VOLTA_RECENTE_S": (float, 0.0, 3600.0),
    "MEMORIA_SOBRA_GB": (float, 0.0, 64.0),
    "TAMANHO_JANELA_FOGOS": (int, 100, 2000),
    "TEMPO_FOGUETE": (float, 0.05, 10.0),
    "GRAVIDADE_FOGOS": (float, 0.0, 100000.0),
    "VIDA_PARTICULA": (float, 0.05, 60.0),
    "ESPERA_FOGOS": (float, 0.0, 3600.0),
    "EUFORIA_MAXIMA": (float, 0.1, 10.0),
    "FOCO_MAXIMO_HZ": (float, 0.1, 500.0),
    "FRACAO_ESCONDIDA_NOTEBOOK": (float, 0.0, 0.9),
    "ALCANCE_NOTEBOOK": (int, 50, 2000),
    "INSATISFACAO_NOTEBOOK": (float, 0.0, 1.3),
    "PEDIDO_VALIDADE_S": (float, 1.0, 600.0),
    "PEDIDO_NO_FOCO": (float, 0.0, 1.0),
    "BATERIA_FRACA": (int, 1, 99),
    "INTERVALO_BATERIA_S": (float, 1.0, 3600.0),
    "ESPERA_ENTREGA_S": (float, 0.0, 600.0),
    "FOCO_ATRASO_MAXIMO_S": (float, 0.0, 86400.0),
    "AUSENCIA_VALE_PAUSA_S": (float, 10.0, 86400.0),
    "JANELA_PEDIDOS_S": (float, 60.0, 86400.0),
    "FELIZ_APOS_CARINHO": (float, 0.0, 30.0),
    "LIMIAR_SENTAR_HZ": (float, 0.0, 200.0),
    "LIMIAR_LEVANTAR_HZ": (float, 0.0, 200.0),
    "LIMIAR_FUGA_HZ": (float, 0.0, 200.0),
    "CARGA_FUGA_HZ_S": (float, 0.1, 10000.0),
    "LIMIAR_CANTO_HZ": (float, 0.0, 200.0),
    "GANHO_TRAVESSURA": (float, 0.0, 1.0),
    "GANHO_CARTAZ": (float, 0.0, 1.0),
    "GANHO_PAPEL": (float, 0.0, 1.0),
    "LADO_JANELA_PET": (int, 100, 1000),
    "ZZZ_QUANTIDADE": (int, 0, 20),
    "ZZZ_PERIODO": (float, 0.1, 60.0),
}


def validar():
    """Confere tipo e limite de cada ajuste. Levanta ValueError com todos os problemas."""
    erros = []
    atuais = globals()
    for nome, (tipo, minimo, maximo) in _LIMITES.items():
        valor = atuais.get(nome)
        if valor is None:
            erros.append(f"{nome}: falta o ajuste")
            continue
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            erros.append(f"{nome}: deveria ser número, veio {type(valor).__name__}")
            continue
        if tipo is int and not float(valor).is_integer():
            erros.append(f"{nome}: deveria ser inteiro, veio {valor}")
        if not (minimo <= valor <= maximo):
            erros.append(f"{nome}: {valor} está fora de [{minimo}, {maximo}]")
    for nome in ("INTERVALO_BRINCADEIRA",):
        par = atuais[nome]
        if not (isinstance(par, tuple) and len(par) == 2 and 0 < par[0] <= par[1] <= 600):
            erros.append(f"{nome}: deveria ser (mínimo, máximo) com 0 < mínimo <= máximo <= 600")
    limites = atuais["LIMITES_ESTAGIO"]
    if not (len(limites) == 4 and all(0 < a < b for a, b in zip(limites, limites[1:]))):
        erros.append("LIMITES_ESTAGIO: deveria ter 4 valores crescentes e positivos")
    if erros:
        raise ValueError("ajustes inválidos:\n  " + "\n  ".join(erros))


validar()
