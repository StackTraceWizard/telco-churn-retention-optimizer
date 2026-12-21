#!/usr/bin/env bash
# Runs every Python step in order. Set DB_USER and DB_PASSWORD first.
set -e
cd "$(dirname "$0")"
python python/01_clean_and_model.py
python python/02_load_to_mysql.py
python python/03_export_for_powerbi.py
python python/04_build_excel_workbook.py
python python/05_make_charts.py
echo "Pipeline finished. Open excel/Retention_Budget_Optimizer.xlsx"
