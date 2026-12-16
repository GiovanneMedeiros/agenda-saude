"""Conexão com o SQLite e gravação das consultas."""
import sqlite3
from pathlib import Path

import pandas as pd

PASTA_SQL = Path(__file__).parent / "sql"


def conectar(caminho) -> sqlite3.Connection:
    conn = sqlite3.connect(str(caminho))
    conn.executescript((PASTA_SQL / "esquema.sql").read_text(encoding="utf-8"))
    return conn


def salvar(conn: sqlite3.Connection, df: pd.DataFrame) -> int:
    """Grava as consultas e devolve quantas eram novas (repetidas são ignoradas)."""
    antes = conn.total_changes
    with conn:  # transação: ou grava tudo, ou não grava nada
        conn.executemany(
            """
            INSERT INTO consultas (data, hora, paciente_id, medico, especialidade, status)
            VALUES (:data, :hora, :paciente_id, :medico, :especialidade, :status)
            ON CONFLICT (data, hora, medico) DO NOTHING
            """,
            df.to_dict("records"),
        )
    return conn.total_changes - antes
