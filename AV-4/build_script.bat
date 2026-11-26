@echo off
echo ========================================================
echo   Gerando executavel Schulz_Calibracao.exe (AV04)
echo ========================================================

python -m pip install pyinstaller openpyxl fpdf2

python -m PyInstaller --noconfirm --onefile --windowed --name Schulz_Calibracao --add-data "04_classes.py;." --hidden-import=04_classes 07_gerador_certificado.py

if exist "dist\Schulz_Calibracao.exe" (
    copy /Y "dist\Schulz_Calibracao.exe" "Schulz_Calibracao.exe"
    echo.
    echo [SUCESSO] Executavel gerado em: AV-4\Schulz_Calibracao.exe
) else (
    echo.
    echo [ERRO] Falha ao gerar o executavel. Verifique o log acima.
)
pause