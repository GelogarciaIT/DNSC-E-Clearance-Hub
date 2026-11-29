
@echo off
cd /d "C:\Users\Shaun Garcia\Downloads\DNSC E-Clearance Hub"

".venv\Scripts\python.exe" -m automation.daily_hold_report

exit /b %ERRORLEVEL%
