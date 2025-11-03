@echo off
REM Script para compilar o Extrator SIAPE em executavel standalone

echo ================================================================
echo COMPILANDO EXTRATOR SIAPE
echo ================================================================
echo.

REM Limpa compilacoes anteriores
echo Limpando compilacoes anteriores...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist *.spec del /q *.spec

echo.
echo Compilando executavel...
echo.

REM Compila o executavel
pyinstaller --onefile --name=ExtratorSIAPE --clean extrair_siape.py

echo.
echo ================================================================
echo COMPILACAO CONCLUIDA!
echo ================================================================
echo.
echo Executavel gerado em: dist\ExtratorSIAPE.exe
echo.

pause

