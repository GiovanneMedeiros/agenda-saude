from datetime import date

import pandas as pd
import pytest

from agenda_saude.banco import conectar, salvar
from agenda_saude.metricas import faltas_por, resumo_geral

INICIO, FIM = date(2026, 10, 1), date(2026, 10, 31)


def consulta(data, hora, medico, especialidade, status):
    return {"data": data, "hora": hora, "paciente_id": "P0001",
            "medico": medico, "especialidade": especialidade, "status": status}


@pytest.fixture
def conn():
    conexao = conectar(":memory:")
    salvar(conexao, pd.DataFrame([
        # segunda, 05/10
        consulta("2026-10-05", "08:00", "Ana", "Cardiologia", "realizada"),
        consulta("2026-10-05", "08:30", "Ana", "Cardiologia", "falta"),
        consulta("2026-10-05", "09:00", "Ana", "Cardiologia", "cancelada"),
        # terça, 06/10
        consulta("2026-10-06", "08:00", "Bia", "Pediatria", "realizada"),
        consulta("2026-10-06", "08:30", "Bia", "Pediatria", "realizada"),
    ]))
    yield conexao
    conexao.close()


def test_resumo_geral(conn):
    r = resumo_geral(conn, INICIO, FIM)
    assert (r["total"], r["realizadas"], r["faltas"], r["canceladas"]) == (5, 3, 1, 1)
    assert r["taxa_falta"] == pytest.approx(1 / 4)
    assert r["ocupacao"] == pytest.approx(4 / 32)  # 2 médico-dias x 16 horários


def test_filtro_de_especialidade(conn):
    r = resumo_geral(conn, INICIO, FIM, ["Pediatria"])
    assert (r["total"], r["faltas"]) == (2, 0)


def test_filtro_de_periodo_inclui_as_pontas(conn):
    assert resumo_geral(conn, date(2026, 10, 6), date(2026, 10, 6))["total"] == 2


@pytest.mark.parametrize("especialidades", [None, [], ["Não existe"]])
def test_sem_resultado_nao_divide_por_zero(especialidades):
    vazio = conectar(":memory:")
    r = resumo_geral(vazio, INICIO, FIM, especialidades)
    assert r == {"total": 0, "realizadas": 0, "faltas": 0, "canceladas": 0,
                 "taxa_falta": 0.0, "ocupacao": 0.0}
    assert faltas_por(vazio, "medico", INICIO, FIM, especialidades).empty


def test_lista_vazia_de_especialidades_nao_traz_tudo(conn):
    assert resumo_geral(conn, INICIO, FIM, [])["total"] == 0


def test_importar_de_novo_nao_duplica(conn):
    repetida = pd.DataFrame([consulta("2026-10-05", "08:00", "Ana", "Cardiologia", "realizada")])
    assert salvar(conn, repetida) == 0
    assert resumo_geral(conn, INICIO, FIM)["total"] == 5


def test_faltas_por_medico(conn):
    df = faltas_por(conn, "medico", INICIO, FIM).set_index("medico")
    assert df.loc["Ana", "taxa_falta"] == pytest.approx(0.5)
    assert df.loc["Bia", "taxa_falta"] == 0


def test_faltas_por_dia_da_semana_em_ordem(conn):
    df = faltas_por(conn, "dia_semana", INICIO, FIM)
    assert list(df["dia_semana"]) == ["Segunda", "Terça"]


def test_dimensao_invalida(conn):
    with pytest.raises(ValueError):
        faltas_por(conn, "1; DROP TABLE consultas", INICIO, FIM)
