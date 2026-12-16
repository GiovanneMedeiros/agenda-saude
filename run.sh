#!/usr/bin/env bash
# Prepara o ambiente (só na primeira vez) e abre o painel no navegador.
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -x .venv/bin/streamlit ]; then
    echo "Primeira vez: instalando as dependências..."
    python3 -m venv .venv
    .venv/bin/pip install --quiet --upgrade pip
    .venv/bin/pip install --quiet -r requirements.txt
fi

exec .venv/bin/streamlit run app.py "$@"
