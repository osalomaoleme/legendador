@echo off
chcp 65001 >nul
echo ============================================================
echo   🎬 LEGENDADOR - Instalacao Automatica (Windows)
echo ============================================================
echo.

:: Verificar Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERRO] Python nao encontrado!
    echo Baixe em: https://www.python.org/downloads/
    echo IMPORTANTE: Marque "Add Python to PATH" durante a instalacao.
    pause
    exit /b 1
)
echo [OK] Python encontrado.

:: Verificar FFmpeg
ffmpeg -version >nul 2>&1
if %errorlevel% neq 0 (
    echo [INFO] FFmpeg nao encontrado. Instalando via winget...
    winget install --id Gyan.FFmpeg -e --accept-package-agreements --accept-source-agreements
    if %errorlevel% neq 0 (
        echo [ERRO] Falha ao instalar FFmpeg.
        echo Baixe manualmente em: https://ffmpeg.org/download.html
        pause
        exit /b 1
    )
    echo [OK] FFmpeg instalado. REINICIE o terminal apos a instalacao.
) else (
    echo [OK] FFmpeg encontrado.
)

:: Instalar dependencias Python
echo.
echo [INFO] Instalando dependencias Python...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERRO] Falha ao instalar dependencias.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo   ✅ Instalacao concluida!
echo   Para iniciar, execute: iniciar.bat
echo ============================================================
pause
