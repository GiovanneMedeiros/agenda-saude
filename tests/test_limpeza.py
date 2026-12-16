import pandas as pd
import pytest

from agenda_saude.gerador import gerar_planilhas
from agenda_saude.limpeza import ler_planilha, limpar


def linha(**mudancas):
    base = {
        "Data": "05/10/2026", "Hora": "08:30", "Paciente": "P0001",
        "Médico": "Dra. Ana Lima", "Especialidade": "Cardiologia", "Status": "Realizada",
    }
    return {**base, **mudancas}


def test_converte_data_brasileira_para_iso():
    validas, _ = limpar(pd.DataFrame([linha()]))
    assert validas.iloc[0]["data"] == "2026-10-05"


def test_aceita_data_iso_e_data_do_excel():
    df = pd.DataFrame([linha(Data="2026-10-05"), linha(Data=pd.Timestamp("2026-10-06"))])
    validas, _ = limpar(df)
    assert list(validas["data"]) == ["2026-10-05", "2026-10-06"]


@pytest.mark.parametrize("escrito, esperado", [
    ("COMPARECEU", "realizada"), (" não veio ", "falta"), ("No-show", "falta"),
    ("desmarcou", "cancelada"), ("Cancelada", "cancelada"),
])
def test_padroniza_status(escrito, esperado):
    validas, _ = limpar(pd.DataFrame([linha(Status=escrito)]))
    assert validas.iloc[0]["status"] == esperado


def test_tira_espacos_sobrando_do_nome():
    validas, _ = limpar(pd.DataFrame([linha(**{"Médico": "  Dra.  Ana   Lima "})]))
    assert validas.iloc[0]["medico"] == "Dra. Ana Lima"


@pytest.mark.parametrize("mudanca, motivo", [
    ({"Data": "31/02/2026"}, "data inválida"),
    ({"Hora": "25:90"}, "hora inválida"),
    ({"Status": "???"}, "status desconhecido"),
    ({"Médico": None}, "medico vazio"),
])
def test_linha_ruim_e_rejeitada_e_o_resto_importa(mudanca, motivo):
    validas, rejeitadas = limpar(pd.DataFrame([linha(), linha(**mudanca)]))
    assert len(validas) == 1
    assert list(rejeitadas["motivo"]) == [motivo]


def test_coluna_faltando_diz_qual():
    df = pd.DataFrame([linha()]).drop(columns=["Status"])
    with pytest.raises(ValueError, match="status"):
        limpar(df)


def test_planilha_vazia_com_colunas():
    df = pd.DataFrame([linha()]).iloc[0:0]
    validas, rejeitadas = limpar(df)
    assert validas.empty and rejeitadas.empty


def test_gerador_cria_csv_e_excel_que_passam_pela_limpeza(tmp_path):
    caminhos = gerar_planilhas(tmp_path, seed=42)
    assert {c.suffix for c in caminhos} == {".csv", ".xlsx"}
    for caminho in caminhos:
        validas, rejeitadas = limpar(ler_planilha(caminho))
        assert len(validas) > 500
        assert 0 < len(rejeitadas) < len(validas) * 0.1
