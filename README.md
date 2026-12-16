# 🩺 AgendaSaúde

Transforma as planilhas de agendamento de uma clínica em um painel que mostra **onde os horários estão sendo perdidos com faltas**, com um resumo para a equipe escrito pelo Claude.

![Painel do AgendaSaúde com indicadores de consultas, taxa de falta, ocupação e gráficos por especialidade e dia da semana](docs/imagens/painel.png)

## O problema

Paciente que não aparece é um horário pago ao médico, sem receita, e que poderia ter sido de outra pessoa na fila. A informação para agir costuma existir, mas está espalhada em planilhas preenchidas à mão: `Faltou`, `não veio`, `no-show`, datas digitadas errado.

## A solução

```mermaid
flowchart LR
    A[Planilhas<br>CSV e Excel] --> B[Limpeza e validação<br>pandas]
    B --> C[(SQLite)]
    C --> D[Indicadores<br>SQL]
    D --> E[Painel<br>Streamlit]
    D --> F[Resumo para a operação<br>Claude]
```

- **Importa** `.csv` e `.xlsx`, padroniza datas, horários e status
- **Não descarta nada em silêncio:** linha com problema volta para a tela com o motivo
- **Não duplica:** importar a mesma planilha duas vezes não altera os números
- **Mostra** taxa de falta por especialidade, médico e dia da semana, além da ocupação da agenda
- **Resume com IA** os achados em linguagem simples, para a recepção e a gestão

## Como rodar

Você precisa do Python 3.9 ou mais novo.

```bash
./run.sh
```

Na primeira vez o script instala as dependências. O painel abre em `http://localhost:8501`, já com 6 meses de dados fictícios.

O resumo com IA é opcional e usa a API do Claude. Para ativar:

```bash
export ANTHROPIC_API_KEY="sua-chave"
```

## Tecnologias

| Camada | Ferramenta |
|---|---|
| Limpeza e integração de dados | Python, pandas, openpyxl |
| Armazenamento e indicadores | SQLite, SQL puro |
| Interface | Streamlit, Plotly |
| IA | Claude (SDK oficial da Anthropic) |
| Qualidade | pytest, Ruff, GitHub Actions |

## Estrutura

```text
├── app.py                  # a tela
├── agenda_saude/
│   ├── gerador.py          # cria as planilhas fictícias
│   ├── limpeza.py          # lê, padroniza e valida
│   ├── banco.py            # grava no SQLite
│   ├── metricas.py         # calcula os indicadores
│   ├── resumo_ia.py        # conversa com a API do Claude
│   └── sql/                # esquema e consultas SQL
└── tests/
```

## Decisões de projeto

- **SQL puro, sem ORM.** São poucas consultas, e assim dá para ler exatamente o que roda no banco.
- **Canceladas ficam fora da taxa de falta.** Quem cancela avisa e libera o horário; misturar as duas coisas esconderia o problema.
- **Ocupação considera 16 horários por médico por dia** (08h às 16h, de meia em meia hora), nos dias em que o médico teve agenda.
- **Só dados agregados vão para a IA.** Nenhuma linha de paciente sai da máquina, pensando na LGPD. Há um [teste](tests/test_resumo_ia.py) para isso.

## Testes

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

A API do Claude é simulada nos testes: não precisa de chave nem de internet.

## Sobre os dados

Todos os dados são **fictícios**, gerados por [`gerador.py`](agenda_saude/gerador.py). Nomes de médicos e códigos de pacientes foram inventados.

## Como foi feito

Projeto desenvolvido com auxílio do Claude Code.
