#!/bin/bash
echo "============================================================"
echo "  🎬 LEGENDADOR - Iniciando..."
echo "============================================================"
echo ""
echo "Acesse: http://localhost:5000"
echo "Pressione Ctrl+C para parar."
echo ""

# Ativar venv se existir
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Abrir navegador
if command -v open &> /dev/null; then
    open http://localhost:5000 &
elif command -v xdg-open &> /dev/null; then
    xdg-open http://localhost:5000 &
fi

python3 app.py
