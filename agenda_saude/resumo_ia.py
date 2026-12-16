"""Pede ao Claude um resumo dos indicadores, em linguagem de gente.

Importante (LGPD): só números agregados saem daqui. Nenhuma linha de paciente
é enviada para a API.
"""
import sqlite3
from datetime import date
from typing import List, Optional

import anthropic

from agenda_saude.metricas import faltas_por, resumo_geral

MODELO = "claude-opus-5-5"

INSTRUCOES = """Você ajuda a equipe de operação de uma clínica a entender a agenda.
A partir dos indicadores recebidos, escreva em português um resumo de até 150 palavras:
o que mais chama atenção e duas ações práticas para reduzir faltas.
Quem vai ler trabalha na recepção ou na gestão: nada de termos técnicos.
Use somente os números fornecidos."""


class ResumoIndisponivel(Exception):
    """Não deu para gerar o resumo. A mensagem pode ser mostrada na tela."""


def montar_contexto(
    conn: sqlite3.Connection, inicio: date, fim: date, especialidades: Optional[List[str]] = None
) -> str:
    geral = resumo_geral(conn, inicio, fim, especialidades)
    linhas = [
        f"Período: {inicio:%d/%m/%Y} a {fim:%d/%m/%Y}",
        f"Consultas: {geral['total']}",
        f"Taxa de falta: {geral['taxa_falta']:.1%}",
        f"Ocupação da agenda: {geral['ocupacao']:.1%}",
        f"Cancelamentos: {geral['canceladas']}",
    ]
    titulos = {"especialidade": "especialidade", "medico": "médico", "dia_semana": "dia"}
    for dimensao, titulo in titulos.items():
        linhas.append(f"\nTaxa de falta por {titulo}:")
        for _, r in faltas_por(conn, dimensao, inicio, fim, especialidades).iterrows():
            linhas.append(f"- {r[dimensao]}: {r['taxa_falta']:.1%} ({r['consultas']} consultas)")
    return "\n".join(linhas)


def gerar_resumo(contexto: str, cliente=None) -> str:
    try:
        cliente = cliente or anthropic.Anthropic(timeout=60.0)
        resposta = cliente.beta.messages.create(
            model=MODELO,
            max_tokens=16000,
            output_config={"effort": "low"},
            # Se o modelo recusar o pedido, a própria API tenta com outro modelo.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=INSTRUCOES,
            messages=[{"role": "user", "content": contexto}],
        )
    except anthropic.AuthenticationError:
        raise ResumoIndisponivel("A chave da API não foi aceita. Confira a ANTHROPIC_API_KEY.")
    except anthropic.RateLimitError:
        raise ResumoIndisponivel("O limite de uso da API foi atingido. Tente daqui a pouco.")
    except anthropic.APIStatusError as erro:
        raise ResumoIndisponivel(f"A API respondeu com erro {erro.status_code}. Tente de novo.")
    except anthropic.APIConnectionError:
        raise ResumoIndisponivel("Não foi possível conectar à API. Confira sua internet.")

    if resposta.stop_reason == "refusal":
        raise ResumoIndisponivel("O Claude não gerou um resumo para esses dados.")
    texto = "".join(b.text for b in resposta.content if b.type == "text").strip()
    if not texto:
        raise ResumoIndisponivel("O Claude respondeu sem texto. Tente de novo.")
    return texto
