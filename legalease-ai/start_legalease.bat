@echo off
title LegalEase AI - Intelligent Legal Document Translator (v2.2-verified)
cd /d "%~dp0"
echo.
echo  =======================================================
echo    LegalEase AI - Restarting Clean Server (Engine 2.2)
echo    Open http://127.0.0.1:8000 in your browser
echo    Tip: Close any old LegalEase terminal window first!
echo  =======================================================
echo.
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
pause
