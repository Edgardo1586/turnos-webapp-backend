@echo off
title Sincronizar Estado de Pago Online
cd /d %~dp0
python online_sync.py
pause
