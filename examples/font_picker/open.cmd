@echo off
cd /d "%~dp0"
..\..\.runtime\Scripts\python.exe -m manim --renderer=opengl --live-preview scene.py FontPicker
