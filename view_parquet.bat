@echo off
echo Starting Parquet Web Viewer...
echo.

REM Start the web server for parquet viewing
python parquet_web_viewer.py "out_test\train-00000-of-00049.parquet"

pause
