"""Lê a planilha da clínica e separa as linhas boas das que têm problema."""
import unicodedata
from datetime import date, datetime
from pathlib import Path
from typing import Optional, Tuple

import pandas as pd

COLUNAS = ["data", "hora", "paciente_id", "medico", "especialidade", "status"]

# Como as colunas aparecem na planilha -> como se chamam no banco.
NOMES_DE_COLUNA = {"paciente": "paciente_id"}

STATUS = {
    "realizada": "realizada", "realizado": "realizada", "compareceu": "realizada",
    "falta": "falta", "faltou": "falta", "nao veio": "falta", "no-show": "falta",
    "cancelada": "cancelada", "cancelado": "cancelada", "desmarcou": "cancelada",
}


def _simplificar(texto: str) -> str:
    """'  Não Veio ' -> 'nao veio' (sem acento, minúsculo, sem espaço sobrando)."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(sem_acento.lower().split())


def _texto(valor) -> str:
    return "" if pd.isna(valor) else " ".join(str(valor).split())


def _data_iso(valor) -> Optional[str]:
    if isinstance(valor, (datetime, date)) and not pd.isna(valor):
        return valor.strftime("%Y-%m-%d")
    for formato in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(_texto(valor), formato).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return None


def _hora(valor) -> Optional[str]:
    texto = _texto(valor)
    for formato in ("%H:%M", "%H:%M:%S"):
        try:
            return datetime.strptime(texto, formato).strftime("%H:%M")
        except ValueError:
            pass
    return None


def ler_planilha(caminho: Path) -> pd.DataFrame:
    """Lê um .csv (separado por ;) ou um .xlsx."""
    caminho = Path(caminho)
    if caminho.suffix.lower() == ".csv":
        return pd.read_csv(caminho, sep=";", dtype=str, encoding="utf-8-sig")
    if caminho.suffix.lower() == ".xlsx":
        return pd.read_excel(caminho)
    raise ValueError(f"Formato não suportado: {caminho.suffix} (use .csv ou .xlsx)")


def limpar(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Devolve (válidas, rejeitadas). As rejeitadas ganham uma coluna 'motivo'."""
    df = df.rename(columns=lambda c: NOMES_DE_COLUNA.get(_simplificar(c), _simplificar(c)))
    faltando = [c for c in COLUNAS if c not in df.columns]
    if faltando:
        raise ValueError(f"A planilha não tem a(s) coluna(s): {', '.join(faltando)}")

    validas, rejeitadas = [], []
    for original in df[COLUNAS].to_dict("records"):
        linha = {
            "data": _data_iso(original["data"]),
            "hora": _hora(original["hora"]),
            "paciente_id": _texto(original["paciente_id"]),
            "medico": _texto(original["medico"]),
            "especialidade": _texto(original["especialidade"]),
            "status": STATUS.get(_simplificar(_texto(original["status"]))),
        }
        motivo = None
        vazios = [c for c in ("paciente_id", "medico", "especialidade") if not linha[c]]
        if linha["data"] is None:
            motivo = "data inválida"
        elif linha["hora"] is None:
            motivo = "hora inválida"
        elif linha["status"] is None:
            motivo = "status desconhecido"
        elif vazios:
            motivo = f"{vazios[0]} vazio"

        if motivo:
            rejeitadas.append({**original, "motivo": motivo})
        else:
            validas.append(linha)

    return (
        pd.DataFrame(validas, columns=COLUNAS),
        pd.DataFrame(rejeitadas, columns=COLUNAS + ["motivo"]),
    )
