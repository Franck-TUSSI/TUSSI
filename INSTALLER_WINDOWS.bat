@echo off
:: ═══════════════════════════════════════════════════════════
::  TUSSI - Installation automatique Windows
::  Compatible Python 3.8, 3.9, 3.10, 3.11, 3.12, 3.13
:: ═══════════════════════════════════════════════════════════
title TUSSI — Installation Windows

cd /d "%~dp0"

echo.
echo  ╔════════════════════════════════════════════════════════╗
echo  ║   TUSSI - Installation Windows                         ║
echo  ║   Compatible Python 3.8+                              ║
echo  ╚════════════════════════════════════════════════════════╝
echo.

:: ── Vérifier Python ──────────────────────────────────────────
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] Python non detecte dans PATH.
    echo.
    echo  Solutions :
    echo  1. Telechargez Python 3.11 : https://python.org/downloads/
    echo  2. IMPORTANT : Cochez "Add Python to PATH" lors de l'installation
    echo.
    pause
    exit /b 1
)

echo [OK] Python detecte :
python --version
echo.

:: ── IMPORTANT : Supprimer l'ancien venv si présent ──────────
if exist "venv\" (
    echo [INFO] Un environnement virtuel existe deja.
    echo [INFO] Il sera verifie et recree si necessaire...
    echo.
)

:: ── Lancer l'installation Python ─────────────────────────────
echo [1/3] Lancement de install_deps.py...
python install_deps.py
if errorlevel 1 (
    echo.
    echo [ERREUR] Probleme lors de l'installation.
    echo Lisez les messages ci-dessus pour identifier le probleme.
    pause
    exit /b 1
)

:: ── Raccourci bureau ─────────────────────────────────────────
echo.
echo [2/3] Creation du raccourci bureau...
copy "LANCER_TUSSI.bat" "%USERPROFILE%\Desktop\TUSSI.bat" >nul 2>&1
if not errorlevel 1 (
    echo [OK] Raccourci cree sur le bureau
)

:: ── Télécharger le modèle ────────────────────────────────────
echo.
echo [3/3] Telechargement du modele IA
echo.
echo  Recommandation pour votre machine (6 Go RAM) :
echo    [1] mT5-small  : 300 Mo  — demarre en 2 minutes
echo    [2] Phi-2      : 1.8 Go  — meilleures reponses
echo.
set /p DL="Telecharger maintenant ? (o/n) [o] : "
if /i not "%DL%"=="n" (
    call venv\Scripts\activate.bat
    python download_model.py
)

echo.
echo  ╔════════════════════════════════════════════════════════╗
echo  ║   Installation terminee !                              ║
echo  ║   Double-cliquez sur LANCER_TUSSI.bat pour demarrer   ║
echo  ╚════════════════════════════════════════════════════════╝
echo.
pause
