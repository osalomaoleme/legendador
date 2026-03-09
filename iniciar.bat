@echo off
chcp 65001 >nul
echo ============================================================
echo   🎬 LEGENDADOR - Iniciando...
echo ============================================================
echo.
echo Abrindo no navegador: http://localhost:5000
echo Feche esta janela para parar o servidor.
echo.
start http://localhost:5000
python app.py
pause
