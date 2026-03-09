#!/bin/bash
echo "============================================================"
echo "  🎬 LEGENDADOR - Instalação Automática (macOS/Linux)"
echo "============================================================"
echo ""

# Verificar Python
if ! command -v python3 &> /dev/null; then
    echo "[ERRO] Python3 não encontrado!"
    echo "Instale com: brew install python (macOS) ou sudo apt install python3 (Linux)"
    exit 1
fi
echo "[OK] Python3 encontrado."

# Verificar FFmpeg
if ! command -v ffmpeg &> /dev/null; then
    echo "[INFO] FFmpeg não encontrado. Instalando..."
    if command -v brew &> /dev/null; then
        brew install ffmpeg
    elif command -v apt &> /dev/null; then
        sudo apt update && sudo apt install -y ffmpeg
    elif command -v pacman &> /dev/null; then
        sudo pacman -S --noconfirm ffmpeg
    else
        echo "[ERRO] Instale o FFmpeg manualmente: https://ffmpeg.org/download.html"
        exit 1
    fi
fi
echo "[OK] FFmpeg encontrado."

# Criar venv
echo ""
echo "[INFO] Criando ambiente virtual..."
python3 -m venv venv
source venv/bin/activate

# Instalar dependências
echo "[INFO] Instalando dependências Python..."
pip install -r requirements.txt

echo ""
echo "============================================================"
echo "  ✅ Instalação concluída!"
echo "  Para iniciar, execute: ./iniciar.sh"
echo "============================================================"
