# Ideias para próximas versões

O que foi pensado e ainda **não existe** no programa. Ao fazer uma, tire daqui e conte no `CHANGELOG.md`.

## Cérebro que cresce: neurônios novos

Anotado em 23/12/2026, a pedido do dono do projeto.

**Hoje:** são 498 neurônios desde o nascimento. Aprender muda só o peso das ligações dos sentidos com quatro sentimentos
(`LIFBrain.learn`). Parte delas nasce zerada e passa a funcionar, e o botão **O que aprendeu**, no monitor neural, mostra
quais. O pet aprende cada sentido em separado, não a **combinação** deles: "música" e "noite", mas não "música à noite".

**A ideia:** uma experiência marcante, que se repete, ganha um grupo pequeno de neurônios só dela. Ele dispara quando a
mesma combinação de sentidos volta e puxa o sentimento que veio junto.

Um caminho possível:

1. **Quando nasce:** no sono, em `core/sonhos.py`, que já separa o que se repetiu do que houve uma vez só.
2. **Onde fica:** numa área à parte, somada à rede como `brain.ouvido` faz com as palavras. Assim as conexões de nascença,
   o "quem ele é" e a assinatura conferida em `test_incomodo` não mudam.
3. **Quanto cresce:** com um teto (por exemplo, 20 grupos de 6). Cheio, o menos usado dá lugar ao novo.
4. **Como some:** o grupo que não dispara enfraquece aos poucos, até sair.
5. **O que aparece:** os neurônios novos no cérebro do monitor, com a data e o que os fez nascer.

O que decidir ou medir antes:

- Se a combinação ensina algo que os sentidos em separado não ensinam. Sem isso, o crescimento é só enfeite.
- O custo por ciclo de 100 ms com a área cheia (as palavras custam uns 2 ms).
- Se a raiva média continua abaixo de 0,50 no pior caso; acima disso vira protesto (ver "Pendência" no `CLAUDE.md`).
- Posições para os neurônios novos: as de hoje são fixas, em `core/grafo_posicoes.py`.
- O que gravar: só os sentidos e o peso de cada grupo, validados ao ler, e o `PRIVACIDADE.md` atualizado.
