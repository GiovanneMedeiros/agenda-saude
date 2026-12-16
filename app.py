"""Painel do AgendaSaúde. Rode com: ./run.sh"""
import os
import sqlite3
import tempfile
import zipfile
from datetime import date
from pathlib import Path

import plotly.express as px
import streamlit as st

from agenda_saude.banco import conectar, salvar
from agenda_saude.gerador import gerar_planilhas
from agenda_saude.limpeza import ler_planilha, limpar
from agenda_saude.metricas import faltas_por, resumo_geral
from agenda_saude.resumo_ia import ResumoIndisponivel, gerar_resumo, montar_contexto

CAMINHO_DB = Path(os.environ.get("AGENDA_DB", Path(__file__).parent / "dados" / "agenda.db"))
COR = "#0F766E"


def importar(conn: sqlite3.Connection, caminho: Path):
    validas, rejeitadas = limpar(ler_planilha(caminho))
    return salvar(conn, validas), rejeitadas


def carregar_exemplo_se_vazio(conn: sqlite3.Connection) -> None:
    if conn.execute("SELECT COUNT(*) FROM consultas").fetchone()[0] == 0:
        with tempfile.TemporaryDirectory() as pasta:
            for caminho in gerar_planilhas(Path(pasta)):
                importar(conn, caminho)


def area_de_importacao(conn: sqlite3.Connection) -> None:
    st.header("Importar agenda")
    arquivo = st.file_uploader("Planilha .csv ou .xlsx", type=["csv", "xlsx"])
    if arquivo is None or not st.button("Importar"):
        return
    with tempfile.TemporaryDirectory() as pasta:
        caminho = Path(pasta) / ("planilha" + Path(arquivo.name).suffix.lower())
        caminho.write_bytes(arquivo.getvalue())
        try:
            novas, rejeitadas = importar(conn, caminho)
        except (ValueError, zipfile.BadZipFile) as erro:
            st.error(f"Não consegui ler a planilha. {erro}")
            return
    st.success(f"{novas} consultas novas importadas.")
    if not rejeitadas.empty:
        st.warning(f"{len(rejeitadas)} linhas precisam de correção:")
        st.dataframe(rejeitadas.astype(str), hide_index=True)


def grafico(df, dimensao: str, titulo: str):
    fig = px.bar(
        df, x=dimensao, y="taxa_falta", title=titulo,
        labels={dimensao: "", "taxa_falta": "Taxa de falta"},
        color_discrete_sequence=[COR],
    )
    fig.update_yaxes(tickformat=".0%")
    fig.update_layout(height=340)
    return fig


def main() -> None:
    st.set_page_config(page_title="AgendaSaúde", page_icon="🩺", layout="wide")
    CAMINHO_DB.parent.mkdir(parents=True, exist_ok=True)
    conn = conectar(CAMINHO_DB)
    carregar_exemplo_se_vazio(conn)

    with st.sidebar:
        area_de_importacao(conn)
        st.header("Filtros")
        primeira, ultima = (
            date.fromisoformat(d)
            for d in conn.execute("SELECT MIN(data), MAX(data) FROM consultas").fetchone()
        )
        inicio = st.date_input("De", primeira, primeira, ultima, format="DD/MM/YYYY")
        fim = st.date_input("Até", ultima, primeira, ultima, format="DD/MM/YYYY")
        opcoes = [
            linha[0] for linha in
            conn.execute("SELECT DISTINCT especialidade FROM consultas ORDER BY 1")
        ]
        especialidades = st.multiselect("Especialidades", opcoes, default=opcoes)

    st.title("🩺 AgendaSaúde")
    st.caption("Onde a clínica está perdendo horários com faltas · dados fictícios de exemplo")

    if inicio > fim:
        st.info("A data inicial está depois da data final. Ajuste o período.")
        return
    resumo = resumo_geral(conn, inicio, fim, especialidades)
    if resumo["total"] == 0:
        st.info("Nenhuma consulta com esses filtros.")
        return

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Consultas", f"{resumo['total']:,}".replace(",", "."), border=True)
    c2.metric("Taxa de falta", f"{resumo['taxa_falta']:.1%}".replace(".", ","), border=True)
    c3.metric("Ocupação", f"{resumo['ocupacao']:.1%}".replace(".", ","), border=True)
    c4.metric("Cancelamentos", f"{resumo['canceladas']:,}".replace(",", "."), border=True)

    args = (inicio, fim, especialidades)
    esquerda, direita = st.columns(2)
    esquerda.plotly_chart(
        grafico(faltas_por(conn, "especialidade", *args), "especialidade",
                "Faltas por especialidade")
    )
    direita.plotly_chart(
        grafico(faltas_por(conn, "dia_semana", *args), "dia_semana", "Faltas por dia da semana")
    )
    st.plotly_chart(grafico(faltas_por(conn, "medico", *args), "medico", "Faltas por médico"))

    st.subheader("Resumo para a operação")
    tem_chave = bool(os.environ.get("ANTHROPIC_API_KEY"))
    if not tem_chave:
        st.caption("Defina a variável ANTHROPIC_API_KEY para ativar o resumo com IA.")
    if st.button("Gerar resumo com Claude", type="primary", disabled=not tem_chave):
        with st.spinner("Analisando os indicadores..."):
            try:
                st.markdown(gerar_resumo(montar_contexto(conn, *args)))
            except ResumoIndisponivel as erro:
                st.error(str(erro))


main()
