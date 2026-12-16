from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parent.parent / "app.py")


def abrir(monkeypatch, tmp_path):
    monkeypatch.setenv("AGENDA_DB", str(tmp_path / "teste.db"))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    return AppTest.from_file(APP, default_timeout=60).run()


def test_abre_com_dados_de_exemplo(monkeypatch, tmp_path):
    app = abrir(monkeypatch, tmp_path)
    assert not app.exception
    assert [m.label for m in app.metric] == [
        "Consultas", "Taxa de falta", "Ocupação", "Cancelamentos"
    ]


def test_sem_chave_o_botao_da_ia_fica_desligado(monkeypatch, tmp_path):
    app = abrir(monkeypatch, tmp_path)
    botao = next(b for b in app.button if "Claude" in b.label)
    assert botao.disabled


def test_nenhuma_especialidade_selecionada_nao_quebra(monkeypatch, tmp_path):
    app = abrir(monkeypatch, tmp_path)
    app.multiselect[0].set_value([]).run()
    assert not app.exception
    assert "Nenhuma consulta" in app.info[0].value
