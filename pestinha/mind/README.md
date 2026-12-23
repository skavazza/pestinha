# `pestinha/mind/`

> Gerado por `ferramentas/gerar_readmes.py` a partir das docstrings. Não edite à mão: rode o script.

Controladores de decisão: ligam o que a rede decide à cena (sono, mesa, protesto, travessuras, festa, revolução, cantinho do castigo).

**Pode importar de:** core, sense, body, world (e dos módulos compartilhados). A regra é verificada por `tests/test_arquitetura.py`.

| Arquivo | O que faz |
|---|---|
| `brincadeiras_ctl.py` | Uma brincadeira por vez: começa, conduz e encerra (as de cada tipo estão em mind/jogos_*.py). |
| `castigo_ctl.py` | Uma plaquinha de cartoon que você arrasta para onde quiser. |
| `convite.py` | Entediado, o pet traz a bolinha até perto do cursor e espera para ver se você quer brincar. |
| `falas_ctl.py` | Quando pedir falas novas à IA local e quando usar uma delas num post-it. |
| `festa.py` | O fogo de artifício do pet feliz: a alegria da rede enche a euforia. |
| `habilidades_ctl.py` | As habilidades do personagem: nadar pela tela, soltar tinta, camuflar-se e grudar na borda. |
| `ia_local.py` | Conversa com o Ollama deste computador para escrever falas e entender frases, e com mais ninguém. |
| `jogo.py` | O que toda brincadeira tem em comum: fases, convite por balãozinho e um jeito de andar e pular. |
| `jogos_brinquedos.py` | Bolhas de sabão, novelo de lã e caixa de papelão. |
| `jogos_juntos.py` | Esconde-esconde e pega-pega: as brincadeiras que precisam de você, e por isso ele pergunta antes. |
| `lembretes_ctl.py` | Na hora marcada, faz o pet trazer o post-it com o aviso da pessoa. |
| `memes_web.py` | Busca memes públicos do Reddit, só quando você clica em Buscar. |
| `mesa.py` | O computadorzinho do pet: sentar e levantar do notebook. |
| `mischief_ctl.py` | Quando e como ele apronta, e o que a dispensa causa. |
| `motivos.py` | A última coisa que o pet fez e por quê, em uma frase para o monitor neural. |
| `musica_ctl.py` | Acompanha o que toca, aprende o seu gosto e forma o do pet. |
| `notas_ctl.py` | O que o pet faz com as anotações que a pessoa liberou: comenta em post-its e cobra tarefas. |
| `ouvido.py` | Leva uma frase sua à IA local e traz de volta só o sentimento dela. |
| `protest_ctl.py` | Liga o protesto (core/protesto.py) à cena: cartaz, estágio, repressão. |
| `revolucao.py` | As bolinhas de papel que o pet atira no cursor quando está em revolução. |
| `sleep.py` | Quando ele dorme, quando acorda, e o que acontece ao adormecer. |
| `sossego.py` | O que ele faz quieto, por desejo: descansar na poltrona, tomar café, comer biscoito, observar e refletir. |
