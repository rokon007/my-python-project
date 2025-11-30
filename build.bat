@echo off
REM Crazy Time Analyzer Bot - Build Executable
REM Windows Batch File

echo ========================================
echo Building Crazy Time Analyzer EXE
echo ========================================
echo.

REM Activate virtual environment
if not exist "venv\" (
    echo [ERROR] Virtual environment not found!
    echo Please run setup.bat first.
    pause
    exit /b 1
)

echo [INFO] Activating virtual environment...
call venv\Scripts\activate.bat

REM Check if PyInstaller is installed
python -c "import PyInstaller" 2>nul
if %ERRORLEVEL% neq 0 (
    echo [ERROR] PyInstaller not found!
    echo Installing PyInstaller...
    pip install pyinstaller
)

echo.
echo [INFO] Cleaning previous builds...
if exist "build\" rmdir /s /q build
if exist "dist\" rmdir /s /q dist
if exist "*.spec" del /q *.spec

echo.
echo ========================================
echo Build Options:
echo ========================================
echo.
echo 1. Quick build (single file, no optimization)
echo 2. Optimized build (with spec file, smaller size)
echo 3. Debug build (with console for troubleshooting)
echo.
set /p choice="Select option (1-3): "

if "%choice%"=="1" goto quick_build
if "%choice%"=="2" goto optimized_build
if "%choice%"=="3" goto debug_build

echo Invalid option. Using default (Quick build)...
goto quick_build

:quick_build
echo.
echo [INFO] Starting quick build...
echo.
pyinstaller --onefile --windowed ^
    --name="CrazyTimeAnalyzer" ^
    --add-data=".env.example;." ^
    --add-data="data;data" ^
    --hidden-import="PyQt5.QtCore" ^
    --hidden-import="PyQt5.QtGui" ^
    --hidden-import="PyQt5.QtWidgets" ^
    --hidden-import="PyQt5.QtChart" ^
    --hidden-import="qasync" ^
    --hidden-import="websockets" ^
    --hidden-import="sklearn.utils._cython_blas" ^
    --hidden-import="sklearn.neighbors._typedefs" ^
    main.py
goto build_complete

:optimized_build
echo.
echo [INFO] Creating spec file for optimized build...
echo.

REM Create spec file
(
echo # -*- mode: python ; coding: utf-8 -*-
echo.
echo block_cipher = None
echo.
echo a = Analysis^(
echo     ['main.py'],
echo     pathex=[],
echo     binaries=[],
echo     datas=[^('.env.example', '.'^^), ^('data', 'data'^^)],
echo     hiddenimports=[
echo         'PyQt5.QtCore', 'PyQt5.QtGui', 'PyQt5.QtWidgets', 'PyQt5.QtChart',
echo         'qasync', 'websockets', 'aiohttp',
echo         'sklearn.utils._cython_blas',
echo         'sklearn.neighbors._typedefs',
echo         'sklearn.neighbors._partition_nodes',
echo         'sklearn.tree._utils',
echo     ],
echo     hookspath=[],
echo     hooksconfig={},
echo     runtime_hooks=[],
echo     excludes=['matplotlib', 'scipy', 'pandas.plotting'],
echo     win_no_prefer_redirects=False,
echo     win_private_assemblies=False,
echo     cipher=block_cipher,
echo     noarchive=False,
echo ^^)
echo.
echo pyz = PYZ^(a.pure, a.zipped_data, cipher=block_cipher^^)
echo.
echo exe = EXE^(
echo     pyz,
echo     a.scripts,
echo     a.binaries,
echo     a.zipfiles,
echo     a.datas,
echo     [],
echo     name='CrazyTimeAnalyzer',
echo     debug=False,
echo     bootloader_ignore_signals=False,
echo     strip=False,
echo     upx=True,
echo     upx_exclude=[],
echo     runtime_tmpdir=None,
echo     console=False,
echo     disable_windowed_traceback=False,
echo     argv_emulation=False,
echo     target_arch=None,
echo     codesign_identity=None,
echo     entitlements_file=None,
echo ^^)
) > build_config.spec

echo [INFO] Building with spec file...
pyinstaller --clean build_config.spec
goto build_complete

:debug_build
echo.
echo [INFO] Starting debug build (with console)...
echo.
pyinstaller --onefile ^
    --name="CrazyTimeAnalyzer_Debug" ^
    --add-data=".env.example;." ^
    --add-data="data;data" ^
    --hidden-import="PyQt5.QtCore" ^
    --hidden-import="PyQt5.QtGui" ^
    --hidden-import="PyQt5.QtWidgets" ^
    --hidden-import="qasync" ^
    main.py
goto build_complete

:build_complete
echo.
if %ERRORLEVEL% equ 0 (
    echo ========================================
    echo Build Successful!
    echo ========================================
    echo.
    echo Executable location:
    dir dist\*.exe
    echo.
    echo Creating distribution package...

    REM Create distribution folder
    if not exist "CrazyTimeAnalyzer_Package\" mkdir CrazyTimeAnalyzer_Package

    REM Copy files
    copy dist\CrazyTimeAnalyzer.exe CrazyTimeAnalyzer_Package\ >nul 2>&1
    copy dist\CrazyTimeAnalyzer_Debug.exe CrazyTimeAnalyzer_Package\ >nul 2>&1
    copy .env.example CrazyTimeAnalyzer_Package\.env.example >nul 2>&1
    copy SETUP_GUIDE.md CrazyTimeAnalyzer_Package\README.txt >nul 2>&1

    REM Create empty folders
    if not exist "CrazyTimeAnalyzer_Package\data\" mkdir CrazyTimeAnalyzer_Package\data
    if not exist "CrazyTimeAnalyzer_Package\logs\" mkdir CrazyTimeAnalyzer_Package\logs
    if not exist "CrazyTimeAnalyzer_Package\models\" mkdir CrazyTimeAnalyzer_Package\models

    echo.
    echo Distribution package created in: CrazyTimeAnalyzer_Package\
    echo.
    echo Next steps:
    echo 1. Go to CrazyTimeAnalyzer_Package folder
    echo 2. Rename .env.example to .env
    echo 3. Edit .env with your settings
    echo 4. Run CrazyTimeAnalyzer.exe
    echo.
) else (
    echo ========================================
    echo Build Failed!
    echo ========================================
    echo.
    echo Check the error messages above.
    echo.
    echo Common issues:
    echo - Missing dependencies: Run setup.bat again
    echo - Antivirus blocking: Temporarily disable antivirus
    echo - Disk space: Ensure you have enough free space
    echo.
    echo Try debug build for more information:
    echo Run this script again and select option 3
    echo.
)

deactivate
pause