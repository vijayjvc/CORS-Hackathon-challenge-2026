@echo off
cd /d D:\cors-rural-gis
start "" http://localhost:8502/
py -m streamlit run .\app.py --server.port 8502
pause
