@echo off
rem Opens Tinesight Studio, the live preview of the theme, in your browser.
rem It reloads by itself whenever the theme is rebuilt. Close this window to stop it.
cd /d "%~dp0"
python tools\serve_preview.py --open
pause
