@echo off
cd /d C:\Users\123\Documents\Codex\2026-06-01\a
curl.exe -s -o nul -w "%%{http_code}" "https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=1.600519&fields1=f1&fields2=f51&klt=101&fqt=1&beg=20250520&end=20250601" > quick_result.txt 2>&1
curl.exe -s -o nul -w "%%{http_code}" "https://www.baidu.com" >> quick_result.txt 2>&1
exit
