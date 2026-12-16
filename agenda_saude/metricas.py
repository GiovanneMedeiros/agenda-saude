"""Indicadores da clínica. As consultas SQL ficam na pasta sql/."""
import json
import sqlite3
from datetime import date
from typing import List, Optional

import pandas as pd

from agenda_saude.banco import PASTA_SQL

HORARIOS_POR_DIA = 16  # capacidade de cada médico: 08:00 às 16:00, de meia em meia hora

DIAS = ["Domingo", "Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado"]

# dimensão -> (expressão SQL de agrupamento, ordenação)
DIMENSOES = {
    "medico": ("medico", "taxa_falta DESC"),
    "especialidade": ("especialidade", "taxa_falta DESC"),
    "dia_semana": ("CAST(strftime('%w', data) AS INTEGER)", "grupo"),
}


def _parametros(inicio: date, fim: date, especialidades: Optional[List[str]]) -> dict:
    return {
        "inicio": inicio.isoformat(),
        "fim": fim.isoformat(),
        "especialidades": None if especialidades is None else json.dumps(list(especialidades)),
    }


def resumo_geral(
    conn: sqlite3.Connection, inicio: date, fim: date, especialidades: Optional[List[str]] = None
) -> dict:
    sql = (PASTA_SQL / "resumo_geral.sql").read_text(encoding="utf-8")
    total, realizadas, faltas, canceladas, dias = conn.execute(
        sql, _parametros(inicio, fim, especialidades)
    ).fetchone()
    ocupados = realizadas + faltas  # horários que ficaram reservados até o fim
    capacidade = dias * HORARIOS_POR_DIA
    return {
        "total": total,
        "realizadas": realizadas,
        "faltas": faltas,
        "canceladas": canceladas,
        "taxa_falta": faltas / ocupados if ocupados else 0.0,
        "ocupacao": ocupados / capacidade if capacidade else 0.0,
    }


def faltas_por(
    conn: sqlite3.Connection,
    dimensao: str,
    inicio: date,
    fim: date,
    especialidades: Optional[List[str]] = None,
) -> pd.DataFrame:
    if dimensao not in DIMENSOES:
        raise ValueError(f"Dimensão inválida: {dimensao}")
    expressao, ordem = DIMENSOES[dimensao]
    sql = (PASTA_SQL / "faltas_por.sql").read_text(encoding="utf-8")
    df = pd.read_sql_query(
        sql.format(dimensao=expressao, ordem=ordem),
        conn,
        params=_parametros(inicio, fim, especialidades),
    )
    if dimensao == "dia_semana":
        df["grupo"] = df["grupo"].map(lambda n: DIAS[int(n)])
    return df.rename(columns={"grupo": dimensao})
