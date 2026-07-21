@echo off
cd /d "%~dp0langchain\libs\langchain"
uv run --no-group dev python main.py
