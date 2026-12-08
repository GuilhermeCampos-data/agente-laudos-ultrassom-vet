#!/bin/bash
cd "$(dirname "$0")"

export PATH="$(pwd)/bin:$(pwd)/venv/bin:$PATH"

echo "=========================================================="
echo "🩺 DUDA Diagnóstica • Escriba Clínico Veterinário (100% Local)"
echo "Iniciando servidor web local seguro..."
echo "=========================================================="

PORT=8000
(sleep 1 && open "http://localhost:${PORT}") &
./venv/bin/python app.py ${PORT}
