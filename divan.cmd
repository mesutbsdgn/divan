@echo off
rem Divan (EN: Diwan) — Windows başlatıcısı. Modlar kabuk betiğidir: Git Bash (Git for Windows) ya da WSL gerekir.
rem Python arka ucu (doktor, isler, guncelle, kur, karar) Windows'ta doğrudan çalışır.
setlocal
set "KOK=%~dp0"
set "BASH="
for %%P in ("%ProgramFiles%\Git\bin\bash.exe" "%ProgramFiles(x86)%\Git\bin\bash.exe" "%LocalAppData%\Programs\Git\bin\bash.exe") do if exist %%P if not defined BASH set "BASH=%%~P"
if not defined BASH for /f "delims=" %%B in ('where bash 2^>nul') do if not defined BASH set "BASH=%%B"
if defined BASH (
  "%BASH%" "%KOK%divan" %*
  exit /b %errorlevel%
)
where wsl >nul 2>nul
if %errorlevel%==0 (
  wsl.exe bash -lc "\"$(wslpath -a '%KOK%')divan\" %*"
  exit /b %errorlevel%
)
echo divan: bash bulunamadi. Git for Windows (Git Bash) ya da WSL kurun. 1>&2
exit /b 127
