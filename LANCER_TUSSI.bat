@echo off
:: ═══════════════════════════════════════════════════════════
::  TUSSI - Lanceur Windows
::  Double-cliquez pour demarrer TUSSI
:: ═══════════════════════════════════════════════════════════
title TUSSI — IA

cd /d "%~dp0"

:: Activer l'environnement virtuel si présent
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

:: Vérifier si un modèle est téléchargé
if not exist "models\active_model.json" (
    echo.
    echo  Aucun modele detecte.
    echo  Lancement du telechargement...
    echo.
    echo  Recommandation pour votre machine :
    echo    [1] mT5-small  : 300 Mo  (demarrage rapide)
    echo    [2] Phi-2      : 1.8 Go  (meilleures reponses)
    echo.
    python download_model.py
    echo.
)

:: Démarrer TUSSI
echo  Demarrage de TUSSI...
echo.
python tussi_chat.py

if errorlevel 1 (
    echo.
    echo  TUSSI a rencontre une erreur.
    echo  Lancez INSTALLER_WINDOWS.bat pour reparer.
    pause
)
