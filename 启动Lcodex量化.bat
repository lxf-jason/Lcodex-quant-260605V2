@echo off
chcp 65001 >nul
cd /d "C:\Users\123\Documents\Codex\2026-06-01\a"
echo ============================================
echo   Lcodex量化260605V2.0 - A股量化交易系统
echo ============================================
echo.
echo 正在启动Web界面...
echo.
C:\Users\123\.workbuddy\binaries\python\versions\3.13.12\python.exe -m streamlit run app.py --server.port=8501
pause