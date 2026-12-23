# Pestinha

Pets de tela para Windows, macOS e Linux, cada um com o próprio cérebro. São três personagens por enquanto:

- **Bryan**, o original: uma telinha com dois olhos que mora no seu monitor principal. Cai, quica, pousa nas
  barras de título das janelas, brinca com uma bolinha, trabalha num notebook quando você programa, apronta
  com memes e post-its, protesta contra o cursor quando fica bravo e aprende com o seu carinho.
- **Jorge**, um personagem de sátira: um "coach" de finanças e IA que vive tentando vender mentorias para
  quem está na frente do computador. **Jorge não é uma referência a nenhum coach, empresa ou pessoa real.**
  É um personagem inventado para fazer piada com a cultura de promessas de enriquecimento rápido. Não vende,
  cobra nem pede nada de ninguém.
- **Kraken**, o polvo mascote da Kraken Tech: um colega de TI simpático, com tentáculos que balançam conforme o humor.

Os três têm a mesma rede neural, mas cada um tem seu temperamento, seu conteúdo e sua memória, separados.
Quem decide o que o pet sente e faz é uma **rede neural pulsada** de 498 neurônios (integração e disparo com
vazamento), alimentada pelo que acontece no seu computador e pelo que você faz com ele. Algumas regras
do programa (limiares, o que pode ou não acontecer) são escritas à mão; a seção
[Como a decisão funciona](docs/ARQUITETURA.md#como-a-decisão-funciona) explica o que é aprendido e o que é regra.

> Projeto em desenvolvimento. Algumas coisas podem não funcionar direito e o comportamento pode
> mudar entre versões.

## Personagens

Cada personagem é um `pets/<pet>.json` (quem ele é) mais uma pasta `pets/<pet>/` (as frases, cartazes e
memes dele). Todos usam a mesma rede neural, mas cada um tem a própria memória: o que um aprende não
passa para o outro. Você escolhe o personagem em **Configurações**; a troca vale na próxima vez que abrir.
Para criar um, veja [pets/README.md](pets/README.md).

| Personagem | Quem é |
|---|---|
| **Bryan** | Revoltado contra o cursor, o Alt+F4 e o Gerenciador de Tarefas. Protesta, faz greve e revolução. |
| **Jorge** | Personagem de sátira. Não é referência a nenhum coach, empresa ou pessoa real. Os mesmos estágios viram prospecção, marketing agressivo, "assinatura premium" (só no cartaz) e colapso financeiro; ele atira panfletos de mentoria. É sátira: não vende, cobra nem bloqueia nada. Tem cinco memes felizes, contentes, curiosos e bravos próprios; as outras emoções ainda não têm. |
| **Kraken** | Polvo mascote da Kraken Tech e colega de TI. Curioso, gosta de acompanhar o trabalho e demora a se irritar. Os estágios viram chamado aberto, prioridade crítica, sistema em manutenção e "LIBEREM O KRAKEN!". Ainda não tem memes. |

## O que o pet faz

| | |
|---|---|
| **Corpo** | Gravidade, quique, giro, pouso nas barras de título. Você arrasta, joga e gira com a rodinha. |
| **Emoções** | Saem dos motores da rede: feliz, contente, curioso, observando, bravo, triste, assustado, dramático, dormindo. |
| **Carinho** | Passe o mouse de um lado para o outro em cima dele: fecha os olhinhos de felicidade e aprende com isso. |
| **Bolinha** | Ele chuta e arremessa uma bolinha de tênis; você pode pegar, levar embora (ele reage) ou guardar. |
| **Convite para brincar** | Entediado, ele traz a bolinha até perto do cursor e espera. Jogou, ele busca; ignorou, ele desiste sem se frustrar. Nunca durante o foco. |
| **Habilidades do Kraken** | No menu, em **Habilidades**: nadar pela tela, ficar camuflado, grudar na borda e soltar tinta. Ele também usa sozinho, e a tinta sai quando leva um susto. |
| **Mais brincadeiras** | No menu, em **Brincar**: bolhas de sabão, novelo de lã, caixa de papelão, esconde-esconde e pega-pega. Ele também começa sozinho quando está entediado e aprende de quais você gosta. |
| **Notebook** | Quando você trabalha (VS Code, Visual Studio, PyCharm, Claude, Codex), ele pode sentar atrás do notebook e trabalhar junto. Você também pode pedir; ele decide se quer. |
| **Lembretes e foco** | Traz um post-it azul na hora que você marcou. Na sessão de foco (25 ou 50 minutos), não apronta e tenta trabalhar junto. |
| **Lê as suas anotações** | Só as que você liberar: comenta o assunto em post-its, sente o peso das tarefas em aberto (idade, prazo, importância) e cobra até você marcar Feito. |
| **Ações úteis** | Anotações rápidas, com lembrete quando houver data, atalhos para os seus programas e aviso opcional de bateria fraca. |
| **Aprende a hora certa** | Descobre com o uso em que situações você gosta que ele chame, apronte ou trabalhe junto. |
| **Sonha** | Dormindo, revive o que aconteceu e fixa o que se repetiu. O tema aparece numa nuvem de pensamento. |
| **Tem humor** | Um dia bom o deixa mais animado por horas; um dia ruim, mais quieto. Passa sozinho, e dormir ajuda. |
| **Conhece os seus horários** | Opcional: aprende quando você costuma estar por perto, cochila na sua ausência e festeja a chegada. |
| **Aprende palavras** | Fale com ele e mostre o que cada palavra quer dizer, com carinho, brincadeira ou botões. |
| **Tem desejos** | Quer uma coisa de cada vez: poltrona, cafezinho, biscoito, ver o que você faz, refletir, brincar ou carinho. Realiza sozinho na boa hora, ou você oferece no menu. |
| **Ouve música com você** | Opcional, no Windows: põe um fone quando toca música e, se você deixar, aprende seus artistas e estilos, passa a gostar também e dança, bate cabeça ou relaxa conforme o estilo. |
| **Personalidade** | Curiosidade, vontade de brincar e paciência, ajustáveis nas configurações para cada personagem. |
| **Painel de sentimentos** | Quanto de raiva e de tristeza ele acumulou, o que está pesando, o que acalma e como foi a última hora. |
| **Monitor neural** | Mostra o cérebro dele ao vivo e, em uma linha, a última coisa que ele fez e por quê. O cérebro gira sozinho; clique numa área ou num neurônio para explorar, ou em "O que aprendeu" para ver as ligações que nasceram depois. |
| **Travessuras** | Traz memes, fotos e post-its para a tela. Com que frequência é decidido pela rede (tédio, curiosidade). |
| **Protesto** | Bravo por muito tempo: reclamação, manifestação, greve e revolução contra o cursor, com cartazes e bolinhas de papel. |
| **Tristeza** | Sozinho ou ignorado, fica triste, vai para o cantinho e cola bilhetes tristes. |
| **Cantinho do castigo** | Uma placa que você arrasta para onde quiser. Solte ele na frente dela e ele fica de castigo: olha para você, vira de costas, xinga em cartazes e, se a frustração durar, foge. Carinho faz ele perdoar. |
| **Sono e fogos** | Dorme quando a energia acaba. Muito feliz, solta fogos de artifício. |

Tudo o que ele aprende (carinho, condicionamento, o que deu certo nas travessuras, fugas do castigo)
fica salvo localmente e muda o jeito dele com o tempo.

## Requisitos

- Windows 10 ou 11, macOS (Quartz/pyobjc), Linux com X11 ou KDE Plasma 6 com Wayland.
- Python 3.11 ou mais novo.
- No Linux, para as janelas e o tempo ocioso: `xdotool`, `wmctrl` e `xprintidle`. Sem eles, o pet continua
  andando, mas não enxerga as janelas.
- No Wayland, o pet precisa do XWayland (no Arch e no CachyOS: `xorg-xwayland`); sem ele, avisa e não abre.
- No KDE Plasma 6 com Wayland, o pet roda pelo XWayland e um script do KWin, carregado enquanto ele está
  aberto, informa as janelas, o cursor e o atalho, e tira as janelas do pet da barra de tarefas. Não precisa
  dos comandos do X11. Para o tempo ocioso,
  instale também `pip install "pywayland>=0.4.19"` (fica fora do `requirements.txt` porque só tem pacote pronto
  para x86_64 com glibc 2.34 ou mais nova; sem ele, o pet age como se você estivesse sempre ativo).
- Cerca de 70 MB de RAM com ele rodando.

## Instalação e uso

```bash
pip install -r requirements.txt
```
```bash
python main.py
```

Na primeira vez, um passo a passo explica o que ele vê e não vê, e depois abre a tela de permissões. Depois
de clicar em **Começar**, as próximas aberturas vão direto para o pet. A tela volta a aparecer se o pânico
tiver desligado o programa. Para abrir a tela de propósito:

```bash
python main.py --configurar
```

Com o programa aberto, as opções também ficam em **Configurações**, no ícone da bandeja. No Windows, é lá que
se marca **Abrir o Pestinha ao entrar no Windows**. Só uma cópia abre por vez.

### Como interagir

| Gesto | Efeito |
|---|---|
| Clique rápido | Cutucada |
| Passar o mouse de um lado para o outro em cima dele | Carinho |
| Segurar e arrastar / soltar rápido | Leva junto / arremessa |
| Rodinha do mouse | Gira |
| Botão direito | Menu: cutucar, carinho, bolinha, brincar, dormir, travessura, trabalhar, notebook, cantinho do castigo, painéis, configurações, esconder, fechar |

Insistir demais (muitas cutucadas seguidas, segurar por muito tempo, arremessar sem parar ou acordar ele) incomoda e o
deixa frustrado. Passa sozinho em menos de um minuto, e carinho acalma na hora.

### Pânico

`Ctrl + Alt + Shift + B` desliga tudo na hora, e ele continua desligado até você religar em
Configurações.

### Modo teste

Desligado por padrão. Ligado, os tempos ficam curtos (emoções, travessuras e protesto acontecem em
segundos), os painéis de desenvolvimento ficam na tela (monitor neural e painel de sentimentos) e o
terminal mostra as decisões.

## Privacidade

Ele roda só no seu computador e não acessa a internet sozinho: a única exceção é a busca de memes, que só
acontece quando você clica em Buscar e não leva nada sobre você. Lê o **nome** do programa em primeiro
plano, o tempo sem usar teclado e mouse, a posição do cursor e a geometria das janelas. **Nunca** lê
conteúdo nem título de janela. Tudo o que ele grava fica na pasta de dados e pode ser apagado pela tela de
configurações: `memory/`, rodando pelo código, ou `%LOCALAPPDATA%\Pestinha`, no executável do Windows.
Detalhes em [PRIVACIDADE.md](PRIVACIDADE.md).

## Lembretes e foco

Clique nele com o botão direito (ou use o ícone da bandeja) e abra **Lembretes e foco...**:

- **Lembretes:** escreva o texto e escolha daqui a quanto tempo ou a que horas. O post-it fica na tela até você clicar.
- **Sessão de foco:** 25 ou 50 minutos sem travessuras, com aviso no fim. Os 25 minutos também estão direto no menu.
- **Água e descanso para os olhos:** desligado por padrão; você escolhe o intervalo.

O programa precisa estar aberto para avisar. O que venceu com ele fechado aparece quando você abrir. No pânico, nada
avisa até você religar.

## Memes da internet (opcional)

Em **Configurações**, no cartão Travessuras, clique em **Buscar memes na internet...**, escolha o assunto (em português
ou de programação, em inglês) e clique em **Buscar**. Ele mostra um meme por vez: **Guardar** ou **Descartar**. O pet
só traz os guardados, na emoção que você escolher, com **Travessuras** e **Trazer memes** ligados. Para apagar um,
clique em **Abrir pasta** e apague o arquivo.

## Falas com IA local (opcional)

O pet pode ter parte dos post-its escrita por uma IA que roda no seu computador. Vem desligado.

1. Instale o [Ollama](https://ollama.com), baixe um modelo de conversa (`ollama pull qwen2.5:3b`, cerca de 2 GB) e
   deixe o Ollama aberto.
2. Em **Configurações**, ligue **Travessuras**, **Deixar bilhetes** e **Falas com IA local**.

Ele só gera falas com você longe do teclado, na tomada, sem tela cheia e com memória livre: um lote de 6 a cada
30 minutos, no máximo. Se você volta, ele para. Cada frase passa por um filtro (tamanho, repetição, links, inglês e
ofensas), mas o filtro não sabe se a piada é boa. Cerca de 1 em cada 3 post-its vem da IA, também enquanto você
programa; os cartazes são sempre os escritos à mão. As frases ficam em `falas_ia.txt`, na memória do personagem,
e você pode editar. Sem o Ollama, tudo funciona como antes.

## Entender frases com IA local (opcional)

Em **Falar com ele...**, o pet aprende palavras soltas e entende "não", "muito" e os pedidos "vai dormir", "vem brincar"
e "vamos trabalhar". Para ele sentir a frase inteira, como "hoje foi um dia difícil", deixe o Ollama aberto (passo 1
acima) e ligue **Entender frases com IA local** nas Configurações, em Interação. A primeira resposta pode levar uns
20 segundos; as seguintes, uns 2. A IA diz só o sentimento, e quem reage é a rede dele.

## Personalizar

- **Memes, recadinhos e cartazes do Bryan:** pasta `pets/bryan/`, explicada em [pets/README.md](pets/README.md).
  Pode editar com ele aberto.
- **Bolinhas, notebook e suas fotos:** `assets/comum/`, valem para qualquer personagem
  ([assets/LEIA-ME.txt](assets/LEIA-ME.txt)).
- **Programas que ele reconhece:** `assets/comum/programas.json` soma programas à lista de trabalho, jogo, música etc.
- **Estilos de música:** `assets/comum/estilos.json` diz o estilo de cada artista; acrescente os seus.
- **Personalidade:** `pets/bryan.json` (semente da rede, temperamento, pesos de brincadeira, reação ao notebook).
- **Números do comportamento:** `pestinha/ajustes.py`, todos validados ao abrir.

## Estrutura

| Pasta | O que tem |
|---|---|
| `pestinha/` | O código, em camadas ([pestinha/README.md](pestinha/README.md)) |
| `assets/comum/` | Imagens da bolinha e do notebook, e suas fotos: valem para qualquer pet |
| `pets/` | Cada pet: `<pet>.json` (quem ele é) e `<pet>/` (frases, cartazes e memes dele) |
| `tests/` | Testes automáticos |
| `ferramentas/fuzz_pestinha.py` | Fuzzer: roda ações aleatórias e checa invariantes |
| `ferramentas/` | Geradores de documentação |
| `docs/` | Arquitetura, rede neural e relatórios ([docs/README.md](docs/README.md)) |
| `memory/` | Gerada em uso, com o que ele aprende. Não vai para o repositório |

## Documentação

- [docs/ARQUITETURA.md](docs/ARQUITETURA.md): como as partes conversam.
- [docs/cerebro.html](docs/cerebro.html): o cérebro funcionando, em animação (abra no navegador).
- [docs/REDE_NEURAL.md](docs/REDE_NEURAL.md): canais, interneurônios, motores e decisões da rede.
- [pestinha/README.md](pestinha/README.md) e o README de cada pasta: o que cada arquivo faz.
- [CONTRIBUTING.md](CONTRIBUTING.md): como rodar os testes e contribuir.
- [CHANGELOG.md](CHANGELOG.md): o que mudou.

## Desenvolvimento

```bash
pip install -r requirements-dev.txt
```
```bash
python -m pytest -q
```

Os testes rodam sem abrir janelas (Qt em modo offscreen). Mais detalhes em [CONTRIBUTING.md](CONTRIBUTING.md).

### Gerar o executável

Há duas formas: gerar no seu computador (só o sistema em que você está) ou deixar o GitHub gerar os três.
O PyInstaller só gera o executável do sistema onde roda, por isso um Windows não gera o de Mac.

#### Opção 1: no seu computador

1. Instale as dependências de desenvolvimento (inclui o PyInstaller):

   ```bash
   pip install -r requirements-dev.txt
   ```

2. Gere o executável, no Windows:

   ```bash
   python -m PyInstaller --noconfirm --onefile --windowed --name Pestinha --distpath build/onefile --workpath build/work --specpath build --hidden-import win32timezone main.py
   ```

   No macOS e no Linux, use o mesmo comando sem `--windowed` e sem `--hidden-import win32timezone`. No Linux,
   acrescente `--add-data "$PWD/pestinha/plataforma/kwin_ponte.js:pestinha/plataforma"` (script do KWin).

3. O resultado fica em `build/onefile/` (`Pestinha.exe` no Windows, `Pestinha` nos outros).

4. Monte a pasta de entrega: copie o executável e as pastas `assets/` e `pets/` para uma mesma pasta.
   O programa lê o conteúdo dessas pastas ao lado do executável. No Windows, a memória fica em
   `%LOCALAPPDATA%\Pestinha`, a menos que já exista uma pasta `memory/` ao lado dele. Nos outros sistemas, a
   `memory/` é criada sozinha na primeira execução, então não copie a sua.

5. Opcional, no Windows: gere o instalador com o [Inno Setup 6](https://jrsoftware.org/isinfo.php). Ele usa o
   executável do passo 3, instala só para o usuário atual e não pede administrador:

   ```bash
   ISCC instalador/pestinha.iss
   ```

   O resultado fica em `instalador/saida/`.

#### Opção 2: pelo GitHub (os três sistemas de uma vez)

O workflow `.github/workflows/executaveis.yml` gera Windows, macOS e Linux em máquinas do próprio GitHub.

1. Suba o repositório para o GitHub (`git push`).
2. Para gerar sem criar versão: na aba **Actions**, escolha **executáveis**, clique em **Run workflow**.
3. Para gerar e publicar uma versão: crie uma tag e envie. Por exemplo:

   ```bash
   git tag v0.8.0
   git push origin v0.8.0
   ```

4. Ao terminar (alguns minutos), a execução tem três artefatos, um por sistema, com a pasta pronta
   (executável + `assets/` + `pets/`). Baixe pela própria página da execução, na seção **Artifacts**.

Para distribuir para quem não é do projeto, publique esses artefatos na aba **Releases** (use "Draft a new release"
na tag criada), e não dentro do repositório: cada executável tem cerca de 60 MB.

#### Depois de gerar

- Para testar sem misturar com a sua memória, crie uma pasta `memory/` vazia ao lado do executável de teste.
- O executável não é assinado: o Windows e o macOS avisam na primeira execução. No macOS, a permissão de
  Acessibilidade é necessária para o atalho Ctrl+Alt+Shift+B; no Linux, o atalho e as janelas precisam de
  `xdotool`, `wmctrl` e `xprintidle`.

## Licença

O código do Pestinha é software livre, sob a [GNU General Public License v3.0 ou posterior](LICENSE)
(GPL-3.0-or-later). Você pode usar, estudar, modificar e redistribuir, mas toda versão distribuída,
modificada ou não, precisa continuar aberta e sob a mesma licença.

As imagens e os textos de `assets/` não estão cobertos por esta licença

## Limitações conhecidas

- Linux ainda não foi testado numa máquina real: a parte de leitura das janelas e do teclado foi escrita e
  testada só nas partes de texto (ver `tests/test_plataforma.py`). No macOS, `tests/test_macos_real.py` abre
  janelas de verdade e lê o sistema num Mac real, inclusive no CI.
- No macOS, o pet precisa da permissão de Acessibilidade para o atalho Ctrl+Alt+Shift+B funcionar.
- No Wayland fora do KDE Plasma 6 (GNOME, Sway, Hyprland), o pet não enxerga janelas nem o tempo ocioso, e o
  atalho global não funciona.
- Pouco testado com escala de tela acima de 100% e com vários monitores. A tela cheia num monitor esconde o
  pet em todos.
- Jogos em janela sem borda podem não ser detectados como tela cheia.
- O executável não é assinado; o Windows pode avisar na primeira execução.
