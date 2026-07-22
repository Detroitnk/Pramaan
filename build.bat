@echo off
REM FolderHash Desktop -- Windows build wrapper (Version 1.1.0).
REM
REM Usage:
REM     build.bat              Build the executable bundle (default)
REM     build.bat portable     Build the portable ZIP archive
REM     build.bat installer    Build the NSIS installer
REM     build.bat all          Build everything
REM     build.bat clean        Clean build artifacts
REM
REM Requires Python 3.10+ and the dev dependencies (pip install -r requirements-dev.txt).

setlocal enabledelayedexpansion

set "TARGET=%~1"
if "%TARGET%"=="" set "TARGET=exe"

cd /d "%~dp0"

if /i "%TARGET%"=="clean" (
    echo [build] Cleaning build artifacts...
    python clean.py
    exit /b %errorlevel%
)

if /i "%TARGET%"=="exe" (
    python build/build.py --target exe
    exit /b %errorlevel%
)

if /i "%TARGET%"=="portable" (
    python build/build.py --target portable
    exit /b %errorlevel%
)

if /i "%TARGET%"=="installer" (
    python build/build.py --target installer
    exit /b %errorlevel%
)

if /i "%TARGET%"=="all" (
    python build/build.py --target all
    exit /b %errorlevel%
)

echo Unknown target: %TARGET%
echo Usage: build.bat [exe^|portable^|installer^|all^|clean]
exit /b 1
