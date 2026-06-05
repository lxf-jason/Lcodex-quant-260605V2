@echo off
chcp 65001 >nul
cd /d "C:\Users\123\Documents\Codex\2026-06-01\a"

set PYTHON=C:\Users\123\AppData\Local\Programs\Python\Python312\python.exe

echo.
echo ╔══════════════════════════════════════╗
echo ║   AQuant - A股量化交易系统 v1.0     ║
echo ╚══════════════════════════════════════╝
echo.
echo   1. 查看所有策略
echo   2. 回测贵州茅台 (MACD)
echo   3. 回测平安银行 (双均线)
echo   4. 批量扫描 (茅台+五粮液+平安)
echo   5. 运行完整演示
echo   6. 自定义回测 (手动输入)
echo   0. 退出
echo.
set /p choice=请输入选项 (0-6): 

if "%choice%"=="1" goto list
if "%choice%"=="2" goto moutai
if "%choice%"=="3" goto pingan
if "%choice%"=="4" goto scan
if "%choice%"=="5" goto demo
if "%choice%"=="6" goto custom
if "%choice%"=="0" goto end
goto end

:list
%PYTHON% main.py list
pause
goto menu

:moutai
%PYTHON% main.py backtest --code 600519 --strategy macd --start 20240101
pause
goto menu

:pingan
%PYTHON% main.py backtest --code 000001 --strategy ma_cross --start 20240101
pause
goto menu

:scan
%PYTHON% main.py scan --codes "600519,000858,000001" --strategy macd --start 20240101
pause
goto menu

:demo
%PYTHON% test_demo.py
pause
goto menu

:custom
set /p code=股票代码 (如 600519): 
set /p strategy=策略名称 (ma_cross/macd/mean_rev/momentum): 
set /p start=起始日期 (如 20240101): 
%PYTHON% main.py backtest --code %code% --strategy %strategy% --start %start%
pause
goto menu

:end
echo 再见!
exit
