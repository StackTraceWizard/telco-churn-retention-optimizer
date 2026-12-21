@echo off
REM Runs every Python step in order. Set DB_USER and DB_PASSWORD first:
REM   set DB_USER=root
REM   set DB_PASSWORD=your_password
cd /d "%~dp0"
python python\01_clean_and_model.py || goto :error
python python\02_load_to_mysql.py || goto :error
python python\03_export_for_powerbi.py || goto :error
python python\04_build_excel_workbook.py || goto :error
python python\05_make_charts.py || goto :error
echo Pipeline finished. Open excel\Retention_Budget_Optimizer.xlsx
goto :eof
:error
echo A step failed. Read the message above.
exit /b 1
