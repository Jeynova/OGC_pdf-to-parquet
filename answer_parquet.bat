@echo off
echo Starting Interactive Parquet Viewer with Answer Editor...
echo.

REM Start the interactive web server for parquet viewing and answering
python interactive_parquet_viewer.py "out_test\train-00000-of-00049.parquet"

pause
