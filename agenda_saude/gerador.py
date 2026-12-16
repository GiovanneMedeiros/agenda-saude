"""Gera agendas fictícias de uma clínica, com os defeitos típicos de planilha real.

Nenhum dado aqui é de uma pessoa de verdade: nomes e números são inventados.
"""
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

MEDICOS = [
    # (nome, especialidade, chance de o paciente faltar)
    ("Dra. Ana Lima", "Cardiologia", 0.19),
    ("Dr. Bruno Teixeira", "Cardiologia", 0.16),
    ("Dra. Carla Nunes", "Dermatologia", 0.11),
    ("Dr. Diego Martins", "Ortopedia", 0.13),
    ("Dra. Elisa Rocha", "Pediatria", 0.08),
    ("Dr. Felipe Souza", "Clínica Geral", 0.14),
]
# 16 horários por dia: 08:00, 08:30, ..., 15:30
HORARIOS = [f"{h:02d}:{m:02d}" for h in range(8, 16) for m in (0, 30)]
# Cada status aparece escrito de vários jeitos, como quando várias pessoas digitam.
GRAFIAS = {
    "realizada": ["Realizada", "realizada", "REALIZADA", "Compareceu"],
    "falta": ["Falta", "faltou", "Não veio", "no-show"],
    "cancelada": ["Cancelada", "cancelado", "Desmarcou"],
}


def _gerar_linhas(rng: random.Random, inicio: date, fim: date) -> list:
    linhas = []
    dia = inicio
    while dia <= fim:
        if dia.weekday() < 5:  # segunda a sexta
            for medico, especialidade, chance_falta in MEDICOS:
                if dia.weekday() == 0:
                    chance_falta *= 1.5  # segunda-feira tem mais falta
                horarios = sorted(rng.sample(HORARIOS, rng.randint(9, 15)))
                for hora in horarios:
                    sorteio = rng.random()
                    if sorteio < chance_falta:
                        status = "falta"
                    elif sorteio < chance_falta + 0.07:
                        status = "cancelada"
                    else:
                        status = "realizada"
                    linhas.append({
                        "Data": dia.strftime("%d/%m/%Y"),
                        "Hora": hora,
                        "Paciente": f"P{rng.randint(1, 2500):04d}",
                        "Médico": medico if rng.random() > 0.1 else f"  {medico} ",
                        "Especialidade": especialidade,
                        "Status": rng.choice(GRAFIAS[status]),
                    })
        dia += timedelta(days=1)

    # Estraga cerca de 2% das linhas, para a limpeza ter o que rejeitar.
    for linha in rng.sample(linhas, len(linhas) // 50):
        campo, valor = rng.choice([
            ("Data", "31/02/2026"), ("Hora", "--"), ("Status", "ver com recepção"), ("Médico", ""),
        ])
        linha[campo] = valor
    return linhas


def gerar_planilhas(pasta: Path, seed: int = 42) -> list:
    """Cria um CSV (1º trimestre do período) e um Excel (2º) e devolve os caminhos."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)

    caminho_csv = pasta / "agenda_jun_ago.csv"
    df = pd.DataFrame(_gerar_linhas(rng, date(2026, 6, 1), date(2026, 8, 31)))
    df.to_csv(caminho_csv, sep=";", index=False, encoding="utf-8")

    caminho_xlsx = pasta / "agenda_set_dez.xlsx"
    df = pd.DataFrame(_gerar_linhas(rng, date(2026, 9, 1), date(2026, 12, 11)))
    df.to_excel(caminho_xlsx, index=False)

    return [caminho_csv, caminho_xlsx]
