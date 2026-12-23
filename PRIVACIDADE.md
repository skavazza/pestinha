# Privacidade do Pestinha

O Pestinha roda só no seu computador. Ele não acessa a internet sozinho, com uma única exceção que só acontece
quando você pede: a busca de memes.

## Buscar memes na internet (só quando você clica)

Em **Configurações**, **Buscar memes na internet...** abre uma janela. Nada sai do computador até você clicar em
**Buscar** nela.

- **Para onde vai:** `meme-api.com`, um serviço de terceiros que lista posts públicos do Reddit, e `i.redd.it`, onde
  ficam as imagens. Nenhum outro endereço, sempre por HTTPS.
- **O que vai:** só o nome do assunto escolhido na lista e o pedido de cada imagem. Nada sobre você, o pet, seus
  programas ou sua rotina. Como em qualquer página, esses sites veem o endereço da sua conexão (IP).
- **O que fica:** as imagens esperam na memória RAM. Só as que você guardar são gravadas, em `memory/memes/<pet>/`,
  convertidas e sem metadados. Apagar todos os dados também as apaga.
- **Conteúdo:** o que o Reddit marca como adulto ou spoiler fica de fora, mas a marcação é feita por pessoas e pode
  falhar. Por isso nenhum meme aparece na tela pelo pet sem você ter visto antes.
- Os memes são de quem os fez. Eles ficam no seu computador; não os inclua ao distribuir o projeto.

## Falas com IA local (desligado por padrão)

Com essa opção ligada, parte dos post-its é escrita por uma IA que roda **neste computador**, pelo
[Ollama](https://ollama.com), um programa à parte que você instala e abre.

- O Pestinha só fala com `127.0.0.1:11434` (o próprio computador) e **recusa modelos na nuvem** do Ollama.
- O que a IA recebe: o nome e o jeito do personagem, frases dele como exemplo e uma situação genérica, como "a pessoa
  está programando", "é de madrugada" ou "acabou de voltar". Nunca nomes de programas, janelas ou o que você digita.
- Ele não abre o Ollama nem baixa modelos. O que o Ollama faz por conta própria segue as regras dele.

## Entender frases com IA local (desligado por padrão)

Com essa opção ligada, o que você escreve em **Falar com ele...** vai para a mesma IA deste computador, com as mesmas
regras acima (só `127.0.0.1`, nada de modelos na nuvem).

- A IA recebe a frase como você escreveu e devolve uma palavra de uma lista fixa: diversão, carinho, irritação,
  tristeza ou nada. Ela não executa nada nem escolhe ações.
- O pet não grava a frase, nem no log. Ficam só as palavras soltas, em `palavras.json`.
- Aqui as suas anotações não entram: elas têm a própria escolha, abaixo.

## Anotações que o pet pode ler (nenhuma, por padrão)

Cada anotação tem a caixa **O pet pode ler**, que nasce desligada. Sem ela marcada, o pet não usa a nota.

- **Com a caixa marcada**, o texto da nota vai para a IA deste computador, se "Falas com IA local" estiver ligada, para
  ela escrever post-its sobre o assunto. As regras são as mesmas acima: só `127.0.0.1`, nada de modelos na nuvem.
- **Tarefas** (notas que começam com um verbo) são cobradas em post-its com o texto da nota. Isso não usa IA.
  O peso delas (idade, prazo escrito na nota e a caixa **Importante**) é calculado aqui e não é gravado.
- **Esses post-its aparecem na tela.** Quem estiver por perto pode ler o assunto. Não marque notas com senhas.
- **Apagar a nota ou desligar a caixa** apaga as falas, a contagem de cobranças e o gosto pelo assunto, e recolhe os
  post-its que estiverem na tela. Marcar **Feito** apaga as falas e para as cobranças.
- O texto das notas nunca vai para o log.
- A oferta de **Criar lembrete** é feita pela janela, com regras simples que procuram uma data no que você acabou de
  guardar. Vale para qualquer nota, sem IA, e nada é criado sem o seu clique.

## O que ele lê

- O **nome** do programa em primeiro plano (por exemplo `code.exe`). Nunca o título nem o conteúdo da janela.
- Quanto tempo você está sem usar teclado ou mouse, e se o teclado ou o mouse foram usados agora.
- A posição do cursor, para saber se ele encostou na bolinha, se você está em cima do pet (carinho,
  cutucar) ou perto dele no cantinho do castigo.
- Se há um botão do mouse apertado, só durante o pega-pega e só com "Segurar o cursor no pega-pega" ligado (vem desligado),
  para soltar o cursor na hora. É também a única situação em que ele move o cursor. Ele nunca clica.
- Se uma janela cobre a tela inteira (para não aparecer em jogos ou apresentações, nem mostrar o texto de um lembrete).
- A posição e o tamanho das janelas abertas, para ele poder pousar nas barras de título.
- A carga da bateria e se ela está na tomada, uma vez por minuto. Só com "Avisar de bateria fraca" ligado.
- No KDE Plasma com Wayland, essas leituras vêm de um script do KWin (`pestinha/plataforma/kwin_ponte.js`)
  que só existe enquanto o pet está aberto e manda geometria, pid e estado das janelas, nunca títulos.
- Quais programas estão com som e o volume de cada um, a cada meio segundo. Só com "Fone de ouvido com música" ligado, que
  vem desligado. Nada disso é gravado.
- O **artista, o título e o gênero** do que está tocando, os mesmos que o Windows mostra no painel de volume. Só com "Aprender
  meu gosto musical" ligado, que vem desligado. Do navegador, só com "Contar o som do navegador" também ligado: aí ele lê
  o canal e o título do vídeo que estiver tocando, seja música ou não.

Ele **nunca** abre o áudio nem o microfone, e **não** lê o conteúdo nem o título de nenhuma janela, página, documento ou
conversa. A única exceção é o título do que está tocando, acima.

## Gosto musical (desligado por padrão)

- Fica só neste computador. Ele guarda artistas, músicas, estilos e quantas vezes ouviu, sem datas nem horários.
- **Do navegador**, só é gravado o que ele reconhecer como música, pela lista de artistas ou pela IA local. O que não for
  música, ou ficar em dúvida, espera só na memória RAM e é esquecido.
- Para isso, o canal e o título vão para a IA **deste computador** (Ollama, em `127.0.0.1`), se ele estiver aberto, com você
  longe do teclado. Sem o Ollama, vale só a lista de artistas.
- Os nomes nunca vão para o log. Em **Gosto musical...**, no menu dele, você vê tudo e apaga um artista ou todos.
- Desligar a opção apaga o seu gosto e o de todos os personagens.

## O que ele grava

Tudo fica na pasta de dados, mostrada na tela de configurações. Ela é `memory/` ao lado do programa ou, no
executável do Windows, `%LOCALAPPDATA%\Pestinha` (a menos que já exista uma `memory/` ao lado dele). Abaixo,
`memory/` significa essa pasta. Desinstalar o programa não apaga esses dados.

Do app e seu, direto em `memory/`:

| Arquivo | Conteúdo |
|---|---|
| `permissions.json` | As opções que você escolheu |
| `lembretes.json` | Os lembretes que você escreveu e ainda não viu, o foco em andamento e o intervalo das pausas. Um lembrete sai do arquivo quando você clica nele ou o apaga |
| `anotacoes.json` | As anotações que você escreveu, até você apagar cada uma. Nas que o pet pode ler, também as falas prontas sobre ela, quantas vezes ele cobrou, quando, se é importante e se você gostou do assunto |
| `atalhos.json` | Nome e caminho dos programas que você escolheu para o menu |
| `timeline.csv` | Uma linha por minuto: hora, categoria de programa, trocas de janela, ocioso. Só com "Registrar minha rotina" ligado, que vem desligado. O pet ainda não usa esse histórico |
| `rotina.json` | Para cada hora do dia, em dias úteis e fins de semana, a fração do tempo em que houve alguém no computador e em quantos dias isso foi visto. Sem datas nem programas. Só com "Conhecer meus horários" ligado, que vem desligado; desligar apaga o arquivo |
| `musica.json` | Até 200 artistas e 200 músicas que você ouviu, o quanto parece gostar de cada um, quantas vezes e o estilo. Só com "Aprender meu gosto musical" ligado; desligar apaga o arquivo |
| `memes/<pet>/` | Os memes da internet que você guardou para cada personagem |
| `panels.json` | Posição dos painéis, do notebook e da placa |
| `logs/pestinha.log` | Mensagens do programa e erros inesperados (sem conteúdo de janelas) |

De cada personagem, em `memory/pets/<pet>/` (um personagem não lê a memória do outro):

| Arquivo | Conteúdo |
|---|---|
| `nervous.json` | Estado da rede neural (habituação e aprendizado) |
| `episodes.jsonl`, `preferences.json` | Resultado de cada travessura e preferências aprendidas |
| `conditioning.json` | O que ele aprendeu a antecipar |
| `costumes.json` | Por tipo de programa (navegador, jogo, música...), se costuma dar certo ele chamar, aprontar ou sentar. Sem nomes de programas nem horários |
| `brincadeiras.json` | Um número por brincadeira: o quanto você costuma topar cada uma, e quantas vezes ele viu isso |
| `musica.json` | Um número por estilo de música: o quanto o personagem gosta. Só com "Aprender meu gosto musical" ligado |
| `desejos.json` | O que o personagem quer agora e por quê, a fome dele e o quanto gosta de cada coisa. Nada sobre você além de frases prontas, como "você está trabalhando" |
| `sonhos.json` | Até 40 lembranças para o próximo sonho: o que houve (carinho, brincadeira, dispensa, castigo) e o que os sentidos dele captavam, como o tipo de programa. Sem nomes nem horários. Apagadas depois do sonho |
| `humor.json` | Um número com o humor do pet e quando foi gravado |
| `palavras.json` | As palavras que você disse a ele em "Falar com ele..." (até 300), quantas vezes, e o que cada uma o faz sentir. Nunca a frase, nem nada que tenha número. A janela mostra todas e apaga uma ou todas |
| `drives.json` | Energia, estimulação e carência |
| `protest.json`, `sad_protest.json` | Insatisfação e tristeza |
| `falas_ia.txt` | Frases escritas pela IA local, prontas e já usadas. Só com "Falas com IA local" ligado |
| `castigo.json` | Fugas do cantinho, rancor e receio |
| `.migrado` | Só existe se a memória veio da versão antiga: quando migrou e o hash de cada arquivo |

Quem usou uma versão antiga (arquivos soltos em `memory/`) tem a memória migrada sozinha na primeira
abertura. Os originais não são apagados: ficam em `memory/legado/<pet>/`. Se a migração não puder ser
concluída (por exemplo, um arquivo já existe com outro conteúdo), nada é sobrescrito, ele continua usando
os arquivos antigos e avisa no ícone da bandeja.

## Como apagar

- Na tela de configurações, **Apagar histórico** apaga a rotina (`timeline.csv`), inclusive o minuto que
  ainda estava na memória, e os horários aprendidos (`rotina.json`).
- **Apagar todos os dados do Pestinha** apaga a pasta `memory/` inteira, com a memória de todos os personagens (pede confirmação, desliga o início com o Windows e fecha o programa). Se algum arquivo não puder ser apagado, ele avisa quais foram antes de fechar.
- Você também pode apagar a pasta `memory/` manualmente, com o programa fechado.

## Fora da pasta de dados

- **Abrir ao entrar no Windows** (desligado por padrão) grava uma entrada em
  `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`, só para o seu usuário.
- Um arquivo de trava na pasta temporária do sistema impede abrir duas cópias. Não contém dados seus além do
  número do processo e do nome do computador.

## Controle

- Cada permissão pode ser desligada na tela de configurações; desligar uma permissão também recolhe o que
  já estava na tela.
- O atalho **Ctrl + Alt + Shift + B** desliga tudo na hora, e ele continua desligado até você religar.
