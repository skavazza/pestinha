"""
PLATAFORMA - a única parte do código que conhece o sistema operacional.

Cada sistema tem um módulo com as mesmas funções (windows.py, macos.py, linux.py). Este arquivo
escolhe o certo na importação. Os retângulos são em pixels físicos (o app divide pelo dpr).

    ocioso_segundos()            segundos desde o último teclado ou mouse
    processo_ativo()             nome (minúsculo) do programa em primeiro plano
    retangulo_ativo(escala)      retângulo da janela em primeiro plano, ou None
    tela_cheia()                 a janela em primeiro plano cobre o monitor inteiro
    janelas_visiveis(excluir, escala)   [(id, (l, t, r, b), maximizada)] de cima para baixo
    sem_foco_nativo(janela_id)   a janela do pet não rouba o foco (quando o sistema permite); no macOS, fica na frente de tudo
    iniciar_atalho(callback)     Ctrl+Alt+Shift+B; devolve True se registrou
    cursor()                     (x, y) do cursor visto pelo sistema, ou None para usar o do Qt (só o kwin)
    abrir_programa(caminho)      abre um programa que a pessoa escolheu; OSError se não der
    EXTENSOES                    extensões de programa que a escolha aceita; vazio = qualquer arquivo

Só no Windows, por enquanto (TEM_SEGURAR_CURSOR diz se existe):
    botao_apertado()             há um botão do mouse apertado, em qualquer programa

Só no Windows, por enquanto (TEM_SOM diz se existe):
    programas_com_som(minimo)    [(nome, volume de 0 a 1)] dos programas com som agora; nunca o áudio
    midia_tocando()              [{programa, artista, titulo, generos}] do que toca agora; lento, use outra thread

Só no Windows, por enquanto (TEM_INICIO_AUTOMATICO diz se existe):
    inicia_com_sistema()         o programa está marcado para abrir ao entrar no sistema
    definir_inicio_com_sistema(ligado)   liga ou desliga isso; devolve True se conseguiu
"""

import os
import sys

if sys.platform == "win32":
    from . import windows as _backend
elif sys.platform == "darwin":
    from . import macos as _backend
elif os.environ.get("XDG_SESSION_TYPE") == "wayland" and "KDE" in os.environ.get("XDG_CURRENT_DESKTOP", ""):
    from . import kwin as _backend
else:
    from . import linux as _backend

NOME_DO_SISTEMA = {"win32": "Windows", "darwin": "macOS"}.get(sys.platform, "Linux")

ocioso_segundos = _backend.ocioso_segundos
processo_ativo = _backend.processo_ativo
retangulo_ativo = _backend.retangulo_ativo
tela_cheia = _backend.tela_cheia
janelas_visiveis = _backend.janelas_visiveis
sem_foco_nativo = _backend.sem_foco_nativo
iniciar_atalho = _backend.iniciar_atalho
abrir_programa = _backend.abrir_programa
EXTENSOES = _backend.EXTENSOES
cursor = getattr(_backend, "cursor", lambda: None)

TEM_SEGURAR_CURSOR = hasattr(_backend, "botao_apertado")
botao_apertado = getattr(_backend, "botao_apertado", lambda: False)

TEM_SOM = hasattr(_backend, "programas_com_som")
programas_com_som = getattr(_backend, "programas_com_som", lambda minimo=0.0: [])
midia_tocando = getattr(_backend, "midia_tocando", lambda: [])

TEM_INICIO_AUTOMATICO = hasattr(_backend, "definir_inicio_com_sistema")
inicia_com_sistema = getattr(_backend, "inicia_com_sistema", lambda: False)
definir_inicio_com_sistema = getattr(_backend, "definir_inicio_com_sistema", lambda ligado: False)
