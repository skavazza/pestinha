# Guia do projeto (leia primeiro)

Pet de desktop em Python 3.11+ e PySide6, com uma rede neural de disparo (498 neurônios). Este arquivo existe para
não ser preciso reler o código inteiro a cada mudança: ache a linha em "Onde mexer", abra só aqueles arquivos e,
no fim, **atualize este guia** se algo daqui mudou. Fale com a pessoa em português simples.

Detalhes: [docs/ARQUITETURA.md](docs/ARQUITETURA.md) (camadas, ciclos, persistência),
[docs/REDE_NEURAL.md](docs/REDE_NEURAL.md) (gerado), o README de cada pasta de `pestinha/` (gerado, uma linha por
arquivo) e [CONTRIBUTING.md](CONTRIBUTING.md) (convenções). O que ficou para depois: [docs/IDEIAS.md](docs/IDEIAS.md).

## Regras que não mudam

- Nunca clica nem move o cursor, nunca rouba o foco, nunca culpa ou pressiona a pessoa. Duas exceções, pedidas pelo dono do
  projeto: cobrar tarefas de notas que a pessoa liberou (`mind/notas_ctl.py`) e segurar o cursor no pega-pega, com a permissão
  `segurar_cursor`, desligada (`mind/jogos_juntos.py`; um teste recusa `setPos` em outro lugar).
- Só lê nome do programa, ocioso, posição do cursor, geometria das janelas e bateria. Nunca título nem conteúdo. Exceção pedida
  pelo dono, desligada: que programas têm som (`fone`) e artista e título do que toca (`gosto_musical`). Nunca o áudio.
- Nada vai para a internet sozinho (só a busca de memes, com clique). Programas só abrem com clique da pessoa.
- Camadas: `core < sense < body < world < mind < ui < controle < app`. `core/` é puro, sem Qt.
- Números de comportamento em `ajustes.py`, com faixa em `_LIMITES` (um teste recusa constante sem uso).
- Arquivos só por `store.py`, caminhos só por `paths.py`. Estado salvo é validado ao ler e tem teste com lixo.
- A primeira frase da docstring do módulo vai para o README da pasta.

## Onde mexer

| Para mudar... | Abra | Testes |
|---|---|---|
| Rede: canais, neurônios, conexões | `core/nervous_system.py` (`SENSORY_SPEC`, `INTER_SPEC`, `MOTOR_SPEC`, `CONNECTIONS`) | `test_nucleo`, `test_incomodo` |
| Jeito de cada pet | `pets/<id>.json` (`temperamento`) | `test_kraken`, `test_jorge` |
| Controles de personalidade | `config.TRACOS`, `LIFBrain.ajustar`, `ui/ui.py` (`_grupo_personalidade`) | `test_personalidade` |
| O que os sentidos medem | `sense/senses.py`; valores entram em `app.think` | `test_incomodo` |
| **Quando** é boa hora (por situação) | `core/costumes.py`; ligado em `app.py` | `test_costumes` |
| **Qual** travessura fazer | `core/episodic.py`, `mind/mischief_ctl.py` | `test_nucleo` |
| Sono / sonhos | `mind/sleep.py` / `core/sonhos.py`, `app.think`, `app._motores` | `test_sonhos` |
| Humor que dura | `core/humor.py`, `app._atualizar_humor`, `config.ganhos_da_rede` | `test_humor` |
| Horários da pessoa (opcional) | `core/rotina.py`, `app._acompanhar_rotina` | `test_rotina` |
| Palavras (falar com ele) | `core/palavras.py`, `interacao.dizer`, `ui/conversa.py` | `test_palavras` |
| Entender frases (regras e IA local) | `core/frases.py`, `mind/ouvido.py`, `interacao._entender_frase` | `test_frases` |
| Convite para brincar | `mind/convite.py`, `app._pode_convidar` | `test_convite` |
| Brincadeiras (bolhas, novelo, caixa, esconde, pega) | `mind/brincadeiras_ctl.py`, `mind/jogo.py`, `mind/jogos_*.py`, desenhos em `world/` | `test_brincadeiras` |
| De qual brincadeira a pessoa gosta | `core/brincadeiras.py`, `app._escolher_brincadeira`, pesos em `pets/*.json` | `test_brincadeiras` |
| Habilidades do personagem (nadar, tinta, camuflar, grudar) | `core/habilidades.py`, `mind/habilidades_ctl.py`, `world/tinta.py`, lista em `pets/<id>.json` | `test_habilidades` |
| Desejos (quais, pesos, fome) | `core/desejos.py`, `app._desejar`, `app._opcoes_de_desejo`, `desejos` em `pets/*.json` | `test_desejos` |
| Poltrona, café, biscoito, observar, refletir | `mind/sossego.py`, `world/poltrona.py`, `body/desenho_desejos.py`, `app._atualizar_sossego` | `test_desejos` |
| Fone de ouvido, notinhas | `sense/som.py`, `body/desenho_fone.py`, `app._ouvir_musica`, `app._pode_curtir` | `test_fone` |
| Dançar, bater cabeça, relaxar | jeito por estilo em `core/musica.py` (`JEITOS`, `jeito_de_ouvir`), movimento em `body/danca.py` | `test_fone` |
| Gosto musical (seu e do pet) | `core/musica.py`, `mind/musica_ctl.py`, `ui/gosto_musical.py`, `assets/comum/estilos.json`, `musica` em `pets/*.json` | `test_musica` |
| Notebook (sentar) | `mind/mesa.py`, `app._atualizar_mesa` | `test_mesa*` |
| Raiva, protesto, tristeza | `core/protesto.py`, `mind/protest_ctl.py`, `mind/revolucao.py` | `test_nucleo`, `test_monitor` |
| Painel de sentimentos | `ui/sentimentos.py` (chave `greve`, por causa da posição salva), contas em `core/sentimentos.py` | `test_sentimentos` |
| Castigo | `mind/castigo_ctl.py` | `test_castigo*` |
| Andar, pular, girar | `body/behavior.py`, `core/physics.py` | `test_giro_antecipacao` |
| Desenho | `body/pet.py`, `body/desenho_rosto.py`, `body/desenho_polvo.py` (Kraken) | `test_kraken` |
| Lembretes, foco, pausas, bateria | `core/lembretes.py`, `mind/lembretes_ctl.py`, `ui/lembretes.py` | `test_lembretes`, `test_acoes_uteis` |
| Notas que o pet lê, cobrança | `core/anotacoes.py`, `mind/notas_ctl.py`, `ui/anotacoes.py` | `test_notas` |
| Peso das tarefas, vontade de cobrar | `core/pendencia.py`, sentidos `PENDENCIA` e `ALIVIO`, motor `COBRAR` | `test_pendencia` |
| Data no texto ("amanhã às 15h") | `core/datas.py` | `test_notas` |
| Anotações e atalhos de programas | `core/anotacoes.py`, `core/atalhos.py`, `ui/anotacoes.py` | `test_acoes_uteis` |
| Falas com IA local (Ollama) | `core/falas.py`, `mind/ia_local.py`, `mind/falas_ctl.py` | `test_falas_ia` |
| Busca de memes | `mind/memes_web.py`, `ui/busca_memes.py` | `test_memes_web` |
| Permissões | `config.DEFAULT_PERMISSIONS` e `PERMISSION_GROUPS` (a tela se monta sozinha) | `test_configuracoes` |
| Configurações, bandeja / visual | `ui/ui.py` / `ui/estilo.py` | `test_configuracoes` |
| Painéis: moldura, X de fechar / quais aparecem | `ui/estilo.py` (`PainelFlutuante`, `BotaoFechar`) / `ui/float_manager.py` | `test_paineis` |
| Ícone da bandeja e das janelas | `ui/ui.py` (`face_icon`) | `test_aparencia` |
| Menu do botão direito | `controle/interacao.py` (`show_pet_menu`) | `test_acoes_uteis` |
| Áreas do cérebro (monitor e página) | `core/grafo.py` (`REGIOES`), `ui/grafo.py`, `ferramentas/cerebro_modelo.html` | `test_monitor` |
| Ligações nascidas do aprendizado | `core/grafo.py` (`nascidas`, `NASCEU`), `ui/grafo.py` (`so_aprendido`), `ui/monitor.py` (`o_que_mudou`) | `test_monitor` |
| Monitor neural | `ui/monitor.py`, `ui/grafo.py`; frases em `mind/motivos.py`, causa em `core/porque.py` | `test_monitor`, `test_motivos` |
| Janelas e programas do sistema | `plataforma/<sistema>.py`, mesmas funções em todos | `test_plataforma` |

`app.py` cria tudo e tem os ciclos: `frame` (16 ms, corpo), `think` (100 ms, rede), `sense` (500 ms, programa ativo),
`ver_lembretes` (1 s) e `save` (30 s). `controle/` são mixins do app.

## Como a decisão funciona

sentidos (0 a 1) → rede → Hz dos motores → vontade → regras de "pode agora?" → ação.

- `temperamento`: ganhos nas sinapses dos sentidos. `"PRE->POS"` **substitui** o ganho geral `"POS"`, não multiplica.
- `LIFBrain.ajustar` multiplica por cima, sem acumular e sem apagar o aprendizado. `brain.save` guarda só a semente,
  a habituação e o que foi aprendido; os pesos nascem da semente.
- Mudar a rede muda "quem ele é": `test_incomodo` confere a assinatura das conexões. Canal novo vai **no fim** e em
  `SENTIDOS_NOVOS`; motor novo, no fim e em `MOTORES_NOVOS` (não compete com os outros motores).
  Os dois precisam de uma área em `grafo.REGIOES`.

### Costumes (`core/costumes.py`)

Um valor de -1 a 1 por (hábito, situação), com `V += 0,2 * (resultado - V)`. A situação é o tipo de programa
(`activity`); `AWAY` não ensina. Vira um ganho, e só a partir de 3 resultados.

| Hábito | Ganho | Onde age | O que ensina |
|---|---|---|---|
| convite | 0,35 a 1,8 | divide o **intervalo** entre convites | jogou +1 (uma vez por convite), ignorou -0,6 |
| travessura | 0,35 a 1,8 | multiplica a chance por segundo | valência do episódio, se maior que 0,1 em módulo |
| notebook | 0,6 a 1,3 | multiplica os Hz de `SENTAR` | pedido +0,6, 5 min em paz +0,4, esconder -0,6, arrancar -0,8 |

- Fica fora da rede de propósito: os sentidos de situação habituam, e o aprendizado sumiria ao longo da sessão.
- No convite o ganho age no intervalo: com tédio o sorteio sai em segundos, então mexer nele quase não muda nada.
- Medido: `SENTAR` fica perto de 10 Hz com você trabalhando e de 6 a 9 Hz com a bolinha perto; o limiar é 6.
- Simulado (10 dias, 6 h/dia): navegando, com 10% de aceite, cai de 3 ou 4 convites por dia para 1; com música, 80% de
  aceite, sobe de uns 10 para 15.
- O monitor mostra os Hz de `SENTAR` sem o ganho do costume.

### Brincadeiras (`mind/brincadeiras_ctl.py`)

- Uma por vez, como a missão `("brincadeira", controlador)`. `mover` roda só com ele no chão; `tick`, sempre; `objetos`, mesmo
  depois do fim (o novelo ainda rola). Jogo novo: classe de `Jogo`, entrada em `jogos`, `NOMES` e `motivos.BRINCADEIRAS`.
- `app.impedido_de_brincar` diz por que não dá (foco, tela cheia, castigo...): vale para começar, parar e para o texto do menu.
- Quando chamar é do convite (`mind/convite.py`), para todas; **qual** é um sorteio: gosto do pet vezes `Preferencias.peso` vezes
  `combina` (sono puxa a caixa e tira do pega-pega; `PLAYFUL`, o pega-pega; `CURIOUS`, o novelo; até 3 vezes).
- Medido com tédio: `PLAYFUL` de 1 a 6 Hz, 8 a 11 com carinho ou brinquedo perto; `CURIOUS` de 7 a 14 Hz, 23 a 25 com novidade.
- Pedir pelo menu ensina +0,6, topar +1, recusar -0,5, ele brincar sozinho -0,15. Recusar nunca frustra.
- O corpo escondido é só desenho: `PetState.desvio` move a janela dele, `visivel` recorta e `opacidade` some. `encerrar` devolve
  tudo ao normal; campo novo desses entra lá.
- Na caixa ele pode dormir (`na_caixa`), e cochila com menos de 45% de energia. Dormindo, `impedido_de_brincar` deixa a caixa
  seguir; por isso um pedido novo confere `asleep` à parte (`interacao._por_que_nao`).
- O menu encerra fora do ciclo: `encerrar` marca `acabou` (nas habilidades, `_acabou`), e o descanso é contado no quadro seguinte.
- Cursor: segura até 1,5 s, três vezes por partida; solta com 90 px de puxão, botão, pausa ou pânico. Enquanto segura, o
  movimento não conta como carinho (`segurando_cursor`).
- Um clique com o mouse parado parece teclado por 0,3 s: por isso o controlador só para com 0,8 s de teclas (`DIGITOU_S`).

### Habilidades (`mind/habilidades_ctl.py`)

- Só para quem tem `habilidades` no `.json`. É a missão `("habilidade", controlador)`; cada fase é um método `_<fase>`. Habilidade
  nova: `NOMES` e `pesos` em `core/habilidades.py`, `motivos.HABILIDADES` e, se começa no ar, `_comecar_<nome>`.
- No ar, `Body.flutua` desliga gravidade e pouso, e quem segura o corpo na tela é `_conter`. Para parar, use `parar` (ele desce
  nadando); `encerrar` solta na hora e, do alto, vira batida e susto. `recolher` é para quando ele some da tela.
- A inclinação é só desenho (`PetState.lean`), com `body.angle` em 0; por isso `_corrigir_olhar` desgira o olhar.
- **Quando**: `WANDER` mais `SETTLE` vezes `GANHO_HABILIDADE`, 10 min depois da última. **Qual**: sorteio com `pesos`.
- Medido no Kraken: `WANDER` 6 a 8 Hz navegando ou com tédio, 13 com novidade; `SETTLE` 7 com música, 12 com carinho; `WATCH` até 3.
- A tinta é reflexo do susto (`app._soltar_tinta`), não entra no sorteio.
- O nado desenha os tentáculos até 30 px abaixo do corpo (`ALCANCE_NADO`): a imagem guardada cresce só enquanto ele nada.

### Desejos (`core/desejos.py`, `mind/sossego.py`)

- Um por vez: `necessidades` dá peso e motivo pelo estado, vezes o gosto do personagem, o aprendido e a saciedade. Desejo novo:
  `NOMES`, `necessidades` e um tema em `desenho_desejos.TEMAS`; se tem cena, também `SOSSEGO` (core e motivos) e uma classe.
- `SossegoController` herda de `BrincadeirasController`, com a missão `("desejo", controlador)`. Para pelos mesmos motivos
  (`impedido_de_brincar`), mas digitar não para: são cenas quietas. `realizou` só é marcado quando a cena vai até o fim.
- Só os de sossego ele começa por desejo. Os outros não criam interrupção nova: o desejo escolhe **qual** brincadeira ou nado,
  quando o convite ou a rede já decidiram a hora; carinho e música só esperam acontecer.
- Sentado no notebook ele não começa (sairia do trabalho). Não realizar nunca frustra, e ele nunca pede: seria pressão.
- Observar é seguir o cursor com os olhos. **Não ler a tela.** A fome só pesa no sorteio.
- A poltrona fica atrás dele e deixa passar cliques; "sentar" é `PetState.desvio`. Em `app._aconchegado` (caixa ou poltrona) dorme.
- Simulado, fora do notebook: 1 cena de sossego por hora navegando e 2 a 2,6 com você trabalhando.

### Música (`sense/som.py`, `mind/musica_ctl.py`)

- `plataforma.programas_com_som` lê o medidor de volume por programa (3 a 6 ms, na thread do Qt); `midia_tocando` lê o que toca
  (uns 40 ms, **sempre em outra thread**). As duas falam com o Windows só por ctypes, pela posição do método na tabela.
- O fone entra com 4 s de som e sai com 10 s de silêncio. `PetState.fone` e `embalo` são só animação (0 a 1).
- Tocando, o sentido `SOUND` fica em 1 com qualquer programa na frente. Medido: `CALM` passa de 2 para 8 Hz trabalhando, e
  `SENTAR` não muda (11 para 10,7 no Kraken).
- A dança é só desenho (`danca.passo`): o corpo não sai do lugar, e o compasso é fixo, porque ele não ouve o áudio. O jeito só
  troca com `embalo` em 0, senão o desenho saltaria. Ocupado ou sentado, só balança (`app._escolher_jeito`).
- Seu gosto: 60 s da mesma faixa valem +1, trocar antes de 20 s, -0,5. O do pet sobe 2 a 4% por música e 12% com carinho, e
  nunca desce. Ele nunca reclama de música.
- **A IA não escolhe o estilo de propósito.** Medido com qwen2.5:3b, fora da lista: 12 de 20 certos, e perguntar de dois
  jeitos e exigir a mesma resposta ainda deu 6 errados em 15. Ela só diz se um vídeo do navegador é música: os 6 vídeos
  comuns foram barrados, e música de artista pouco conhecido às vezes também (melhor assim).
- Do navegador, nada é gravado antes de se saber que é música. **Nome de música ou canal nunca vai para o log.**
- No Windows, o Firefox aparece como um número (`senses.FIREFOX`). Spotify e YouTube não informam o gênero.

### Sonhos (`core/sonhos.py`)

- Acordado, recompensa e brincadeira viram lembranças (tipo e sentidos). Dormindo há `sonho_espera`, até 5 cenas de
  `sonho_cena` segundos entram na rede no lugar do mundo. Um sonho por sono.
- O corpo lê os motores por `app._motores()`, que dá zero durante a cena: um sonho com dispensa chega a 20 Hz de raiva no
  Jorge e viraria protesto. **Código novo que age pelo motor usa `_motores()`, nunca `brain.motor_activity()`.**
- `brain.learn` fica suspenso na cena, senão um carinho real ensinaria a lembrança.
- No fim, só a mudança desde o último sonho é revista: 2 ou mais lembranças, ou de acordo com o que já sabia, x1,2; senão x0,5.
- Sonhar não gasta a habituação. `sonhos.json` só vale se a rede também foi restaurada, e inteiro (não item a item).
- Simulado em 14 dias: o repetido fica uns 18% mais forte, e o que houve uma vez cai pela metade.

### Humor (`core/humor.py`)

- Um valor de -1 a 1 que cai a um terço em `humor_dura` (4 h), também com o app fechado. O que empurra está em
  `ACONTECIMENTOS`; dormir até descansar tira 40% de um humor ruim.
- Vira ganho de até 25% em CURIOUS, PLAYFUL, FRUSTRATION e GLOOM. **Quem chama `brain.ajustar` é só `_ajustar_rede`**, com
  personalidade vezes humor, limitados a 0,55 a 1,6. A rede é reajustada a cada 0,1 de humor (custa uns 2 ms).
- Medido nos extremos: alegria e passeio mudam uns 15 a 30%, e `SENTAR` com a bolinha perto fica entre 7 e 12 Hz (limiar 6).
- Simulado: dia bom chega a +0,4; seis horas de provocação chegam a -0,8, e na manhã seguinte volta a 0.
- O pet nunca comenta o humor com a pessoa (seria pressão): só o rosto, de leve, e o monitor.

### Horários (`core/rotina.py`)

- Permissão `horarios`, desligada; é outra coisa que `rotina`, que grava `timeline.csv` por minuto e o pet não usa.
- Uma fração de presença por hora, em dias úteis e fins de semana. Vale a partir de 4 dias. **Nunca guardar datas nem
  programas aqui.** Desligar apaga `rotina.json`, também se foi com o app fechado (ao abrir).
- Usa em três coisas: cochilar com menos de 45% de energia, carência três vezes mais lenta, e festejar a chegada depois de
  20 min fora. Só festeja: nunca reclama de atraso nem de falta (seria pressão).
- Presente é menos de 5 min sem mexer, ou tela cheia. Computador suspenso conta como ausência; pausa do pet, não.
- Simulado: aprende na primeira semana útil e troca de horário em cerca de uma.

### Palavras (`core/palavras.py`)

- Área à parte ligada por `brain.ouvido` (somada em `_substep` só enquanto ele escuta): os 498 neurônios, as conexões e o
  "quem ele é" não mudam. Não é modelo de linguagem: palavra → sentimento, sem ordem, frase nem negação.
- Cada palavra acende 8 de 8192 neurônios (4 pelo começo dela, 4 pela palavra inteira). Só os acesos são calculados.
- Aprende pelo erro de previsão, até 20 s depois da fala, uma vez por fala e por acontecimento. Dita sem nada acontecer,
  perde 5%.
- Medido com 100 palavras: 100% de acerto e 5% das nunca ouvidas despertam algo por engano (com 2048 neurônios, 40%; com
  160, todas). Três repetições já movem o corpo (uns 10 a 19 Hz). Ouvir custa uns 2 ms a mais por ciclo de 100 ms.
- Só ouve o que a pessoa escreve em "Falar com ele...". As anotações não passam por aqui.

### Frases (`core/frases.py`, `mind/ouvido.py`)

- A IA (Ollama) só escolhe UM sentimento de `SENTIMENTOS`; quem reage é a rede (`palavras.entender`). Permissão
  `entender_frases`, desligada. **A frase nunca vai para arquivo nem log.**
- Pedidos são só das regras (`PEDIDOS`), e só fazem o que o menu já faz: a IA mandou dormir quem disse "estou muito cansado".
- Palavra negada desperta o avesso (`AVESSO`) e não aprende nem desgasta.
- Medido com qwen2.5:3b (`ferramentas/medir_frases.py`): 46 de 50, e 23 de 24 frases inéditas. Primeira resposta de 9 a
  23 s, depois 1,6 s. Mudou a instrução ou os exemplos: meça de novo, com frases que não estejam nos exemplos.
- O modelo fica 60 s na memória. Já carregado (`/api/ps`), a conta de memória livre não vale: ele mesmo a ocupa.

### Notas que o pet lê (`mind/notas_ctl.py`)

- Só por `anotacoes.legiveis()`. Tudo o que ele cria mora dentro da `Nota`, então apagar ou proibir apaga junto. Quem muda
  uma nota pela janela chama `sincronizar`, que recolhe os post-its. **O texto da nota nunca vai para o log.**
- Comentário: 3 falas por nota, no mesmo horário das outras falas da IA (longe do teclado, na tomada), com prioridade.
- Cobrança: sem IA, uma por vez, pelo canal dos lembretes (`avisar`, chave `nota:<id>`). Quem decide a hora é a rede.
- Medido com qwen2.5:3b em 6 notas: 17 de 18 falas passam no filtro e quase todas fazem sentido; assunto triste sai pior.

### Pendência (`core/pendencia.py`)

- Cada tarefa liberada pesa de 0 a 1 (idade, prazo escrito na nota, caixa **Importante**). Juntas viram o sentido `PENDENCIA`,
  que não habitua; dormindo ou preso, vale 0. O prazo conta do dia em que a nota foi escrita (`achar(texto, nota.quando)`).
- `PENDENCIA` puxa `FOCUS` (e por ele `SENTAR`), tira de `PLAYFUL`, incomoda um pouco e acende `COBRAR`. Foco, brincadeira e
  cansaço seguram `COBRAR`. Ele cobra com a média de `COBRANCA_FIRME_S` acima de `LIMIAR_COBRAR_HZ`.
- Cobrar zera o peso sentido, que volta em `COBRANCA_RECUPERA_S` (90 min); nunca antes de `COBRANCA_MINIMA_S` (20 min).
- Marcar **Feito** acende `ALIVIO` (4 s), melhora o humor e ele festeja. Apagar a nota, não.
- Medido, minutos entre cobranças navegando: tarefa nova de 56 (Jorge) a 77 (Kraken), atrasada de 34 a 46, prazo a mais de 3
  dias nunca. Com você trabalhando, uns 10 a 20 min a mais, e o Bryan nem cobra a tarefa nova.
- Medido com pendência máxima, navegando: `SENTAR` do Kraken passa de 0 para uns 10 Hz (limiar 6), o dos outros fica em 4 a 5.
- **Cuidado com `PENDENCIA->FRUSTRATION`:** ela dura horas, e raiva média acima de 0,50 vira protesto. Pior caso (Jorge, mau
  humor, ganho 1,6): 0,46. Com 0,03 no peso geral em vez de 0,012, a raiva triplicava.

## Comandos

```bash
python main.py                       # --direto abre com as permissões salvas; --sair-em 25 fecha sozinho
python -m pyflakes pestinha tests main.py ferramentas conftest.py
python ferramentas/gerar_readmes.py  # criou módulo ou mudou docstring
python ferramentas/gerar_doc_rede.py # mudou a rede ou limiares
python ferramentas/gerar_cerebro.py  # mudou a rede ou pets/*.json (docs/cerebro.html)
```

Suíte completa em paralelo (uns 100 s; em série passa de 5 min):

```bash
fs=(tests/test_*.py); N=11; T=$(mktemp -d)
for ((i=0;i<N;i++)); do g=(); for ((j=i;j<${#fs[@]};j+=N)); do g+=(${fs[j]}); done
  python -m pytest "${g[@]}" -q > "$T/$i.txt" 2>&1 & done; wait
grep -hE "^FAILED|^ERROR|passed|failed" "$T"/*.txt
```

Executável de Windows: comando no README, "Gerar o executável" (uns 2 min). Teste numa pasta à parte com uma `memory/`
ao lado e depois copie `Pestinha.exe`, `assets/` e `pets/` para `executáveis/windows/`. Ele **não** se atualiza sozinho.

## Armadilhas já encontradas

- Teste do app: use as fixtures `mundo` (`test_convite`, `test_lembretes`) e `monitor` (`test_monitor`), com relógio
  na mão do teste. `behavior` sorteia pulinhos e passeios: fixe `next_roam` ou a semente.
- Fixture de outro arquivo de teste: `import test_x` e `mundo = test_x.mundo`. Com `from ... import`, o pyflakes acusa
  redefinição e a verificação do GitHub falha (ele não respeita `noqa`).
- A fixture `mundo` só avança `frame()`; para a rede andar, chame também `b.think()` (`pensar`, em `test_sonhos`).
- Teste da rede tem ruído: compare com folga, nunca com o limite colado no valor medido.
- `test_convite.mundo` desliga `brincadeiras`, para o convite ser sempre o da bolinha; `test_brincadeiras.jogo` religa.
- Janela sem tela (offscreen): use `grab()`, porque `repaint()` não desenha. Para ver texto, carregue as fontes com
  `QFontDatabase.addApplicationFont`.
- Desenho em movimento: linha transparente custa cinco vezes a opaca. Girando, `ui/grafo.py` usa metade das linhas, opacas e
  sem suavizar (66 ms por quadro viraram 20).
- Sem fontes, dois textos podem sair iguais em pixels: teste o texto passado a `_texto`, não a imagem.
- Simular a rede custa caro: até uns 100 s simulados por processo, com vários processos em paralelo.
- Permissão salva só é aceita com exatamente o mesmo tipo do padrão (`config.permissoes_validas`).
- Os arquivos misturam finais de linha CRLF e LF: preserve o de cada um.
- Arquivo novo de memória por pet: propriedade em `PetPaths`, mas fora de `todos()`, que é a lista da migração antiga.
- Dados gravados ou lidos a mais: atualize também o `PRIVACIDADE.md`.

## Ao terminar uma mudança

Teste novo, pyflakes, suíte completa, `gerar_readmes.py`, uma seção no topo do `CHANGELOG.md`, a linha no `README.md`
se for algo que a pessoa usa, e este guia. Commit só quando a pessoa pedir, em branch, sem enviar.
