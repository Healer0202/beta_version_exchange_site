@echo off
cd /d "%~dp0"
echo Запуск из папки: %cd%
python -m streamlit run ui.py
pause