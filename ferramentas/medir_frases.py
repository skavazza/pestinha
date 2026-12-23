"""Mede quantas de 50 frases em português a IA local entende (precisa do Ollama aberto): python ferramentas/medir_frases.py"""
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pestinha.core.frases import EXEMPLOS, FORMATO, analisar, ler_resposta, montar_pedido  # noqa: E402

D, C, I, T, N = "diversao", "carinho", "irritacao", "tristeza", "nada"
# (frase, sentimentos aceitáveis, pedido). Escritas antes de ajustar a instrução; nenhuma está nos exemplos dela.
FRASES = [
    ("vamos passear no parque", {D}, None), ("não vamos mais passear", {T, I}, None),
    ("eu te amo muito", {C}, None), ("você é muito chato", {I, T}, None),
    ("hoje foi um dia difícil", {T}, None), ("ganhei uma promoção!", {D}, None),
    ("para com isso agora", {I}, None), ("sai daqui", {I}, None),
    ("bom dia, meu amorzinho", {C, D}, None), ("estou com saudade de você", {C, T}, None),
    ("vai dormir", {C, N}, "dormir"), ("vem brincar comigo", {D}, "brincar"),
    ("senta aí e vamos trabalhar", {N, D}, "trabalhar"), ("a reunião é às três", {N}, None),
    ("preciso comprar detergente", {N}, None), ("meu avô morreu", {T}, None),
    ("não fica triste, amanhã a gente brinca", {C, D}, None), ("não gosto de você", {T, I}, None),
    ("desculpa por ontem", {C}, None), ("que bagunça é essa?", {I}, None),
    ("obrigado por me fazer companhia", {C}, None), ("vou viajar e você fica", {T}, None),
    ("chegou presente para você", {D}, None), ("estou muito cansado", {T}, None),
    ("não estou bravo com você", {C}, None), ("você é lindo", {C}, None),
    ("vou te colocar de castigo", {I, T}, None), ("a gente venceu o jogo!", {D}, None),
    ("abre a janela por favor", {N}, None), ("o ônibus passa às oito", {N}, None),
    ("está na hora de nanar", {C, N}, "dormir"), ("quer jogar bola?", {D}, "brincar"),
    ("ninguém gosta de mim", {T}, None), ("cala a boca", {I}, None),
    ("calma, está tudo bem", {C}, None), ("hoje é meu aniversário", {D}, None),
    ("seu inútil", {I, T}, None), ("tirei nota ruim na prova", {T}, None),
    ("não quero mais te ver", {T, I}, None), ("bora fazer uma festa", {D}, None),
    ("que carinha mais fofa", {C}, None), ("terminei com minha namorada", {T}, None),
    ("hora de estudar, vem", {N, D}, "trabalhar"), ("o relatório tem dez páginas", {N}, None),
    ("tchau, até nunca mais", {T, I}, None), ("adorei o que você fez", {C, D}, None),
    ("não mexe nas minhas coisas", {I}, None), ("estou doente", {T}, None),
    ("vem cá ganhar um abraço", {C}, None), ("sexta-feira finalmente!", {D}, None),
]


def perguntar(frase, modelo):
    """Uma frase para a IA: (sentimento, segundos)."""
    corpo = {"model": modelo, "messages": montar_pedido(frase), "format": FORMATO, "stream": False, "keep_alive": 60,
             "options": {"temperature": 0, "num_ctx": 1536, "num_predict": 40}}
    pedido = urllib.request.Request("http://127.0.0.1:11434/api/chat", json.dumps(corpo).encode(),
                                    {"Content-Type": "application/json"})
    inicio = time.time()
    with urllib.request.urlopen(pedido, timeout=120) as resposta:
        conteudo = json.load(resposta)["message"]["content"]
    return ler_resposta(json.loads(conteudo)), time.time() - inicio


def main():
    """Pergunta as 50 e mostra os erros."""
    assert not {f for f, *_ in FRASES} & {f for f, *_ in EXEMPLOS}
    modelo = sys.argv[1] if len(sys.argv) > 1 else "qwen2.5:3b"
    certos_s = certos_p = 0
    tempos = []
    for frase, aceitos, pedido in FRASES:
        s, t = perguntar(frase, modelo)
        p = analisar(frase)[2]                    # o pedido é das regras
        certos_s += s in aceitos
        certos_p += p == pedido
        tempos.append(t)
        if s not in aceitos or p != pedido:
            print(f"  errou: {frase!r}: {s}, {p} (esperava {' ou '.join(sorted(aceitos))}, {pedido})", flush=True)
    print(f"{modelo}: sentimento {certos_s}/{len(FRASES)}, pedido {certos_p}/{len(FRASES)}, "
          f"primeira {tempos[0]:.1f} s, depois {sorted(tempos[1:])[len(tempos) // 2]:.1f} s")


if __name__ == "__main__":
    main()
