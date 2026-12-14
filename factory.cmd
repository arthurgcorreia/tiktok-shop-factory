@echo off
rem Atalho Windows: usa o .venv do repo se existir.
set "DIR=%~dp0"
if exist "%DIR%.venv\Scripts\python.exe" (
  "%DIR%.venv\Scripts\python.exe" "%DIR%factory.py" %*
) else (
  python "%DIR%factory.py" %*
)
