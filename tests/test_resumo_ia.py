from datetime import date
from types import SimpleNamespace
from unittest.mock import MagicMock

import anthropic
import pandas as pd
import pytest

from agenda_saude.banco import conectar, salvar
from agenda_saude.resumo_ia import ResumoIndisponivel, gerar_resumo, montar_contexto


def cliente_que_responde(texto="Faltas estáveis.", stop_reason="end_turn"):
    cliente = MagicMock()
    cliente.beta.messages.create.return_value = SimpleNamespace(
        stop_reason=stop_reason,
        content=[SimpleNamespace(type="thinking"), SimpleNamespace(type="text", text=texto)],
    )
    return cliente


def test_contexto_tem_agregados_e_nenhum_dado_de_paciente():
    conn = conectar(":memory:")
    salvar(conn, pd.DataFrame([{
        "data": "2026-10-05", "hora": "08:30", "paciente_id": "P9876",
        "medico": "Dra. Ana", "especialidade": "Cardiologia", "status": "falta",
    }]))
    contexto = montar_contexto(conn, date(2026, 10, 1), date(2026, 10, 31))
    assert "Cardiologia" in contexto and "100.0%" in contexto
    assert "P9876" not in contexto and "08:30" not in contexto


def test_devolve_o_texto_do_claude():
    assert gerar_resumo("dados", cliente=cliente_que_responde()) == "Faltas estáveis."


def test_recusa_vira_mensagem_amigavel():
    with pytest.raises(ResumoIndisponivel):
        gerar_resumo("dados", cliente=cliente_que_responde(stop_reason="refusal"))


def test_resposta_sem_texto_vira_mensagem_amigavel():
    with pytest.raises(ResumoIndisponivel):
        gerar_resumo("dados", cliente=cliente_que_responde(texto=""))


@pytest.mark.parametrize("classe, status, trecho", [
    (anthropic.AuthenticationError, 401, "chave"),
    (anthropic.RateLimitError, 429, "limite"),
    (anthropic.InternalServerError, 500, "erro 500"),
])
def test_erros_http(classe, status, trecho):
    cliente = MagicMock()
    resposta = MagicMock(status_code=status)
    cliente.beta.messages.create.side_effect = classe("x", response=resposta, body=None)
    with pytest.raises(ResumoIndisponivel, match=trecho):
        gerar_resumo("dados", cliente=cliente)


def test_sem_internet():
    cliente = MagicMock()
    cliente.beta.messages.create.side_effect = anthropic.APIConnectionError(request=MagicMock())
    with pytest.raises(ResumoIndisponivel, match="conectar"):
        gerar_resumo("dados", cliente=cliente)
