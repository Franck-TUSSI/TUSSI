"""
TUSSI - Compilation en application executable
==============================================
Ce script compile TUSSI en une application standalone :
  - Windows : TUSSI_Setup.exe (installateur)
  - Linux   : TUSSI (binaire)
  - macOS   : TUSSI.app

Utilise PyInstaller pour empaqueter le projet.

Utilisation :
  python build_app.py                  # Compiler pour l'OS actuel
  python build_app.py --onefile        # Tout en 1 fichier (plus lent au démarrage)
  python build_app.py --clean          # Nettoyer avant de compiler
"""

import os
import sys
import shutil
import subprocess
import platform
import argparse
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.resolve()
DIST_DIR = PROJECT_ROOT / "dist"
BUILD_DIR = PROJECT_ROOT / "build"
SPEC_FILE = PROJECT_ROOT / "TUSSI.spec"


def print_banner():
    print("""
╔══════════════════════════════════════════════════╗
║  TUSSI - Compilation en Application              ║
╚══════════════════════════════════════════════════╝
    """)


def clean():
    """Nettoie les artefacts de compilation précédents."""
    print("🧹 Nettoyage des fichiers de compilation précédents...")
    for d in [DIST_DIR, BUILD_DIR]:
        if d.exists():
            shutil.rmtree(d)
            print(f"  ✅ Supprimé : {d}")
    if SPEC_FILE.exists():
        SPEC_FILE.unlink()
        print(f"  ✅ Supprimé : {SPEC_FILE}")
    print()


def check_pyinstaller():
    """Vérifie que PyInstaller est installé."""
    try:
        import PyInstaller
        print(f"✅ PyInstaller {PyInstaller.__version__} disponible\n")
        return True
    except ImportError:
        print("❌ PyInstaller non installé.")
        print("   Installez-le avec : pip install pyinstaller")
        return False


def get_hidden_imports() -> list[str]:
    """Retourne la liste des imports cachés nécessaires."""
    return [
        "transformers",
        "huggingface_hub",
        "psutil",
        "tkinter",
        "tkinter.scrolledtext",
        "tkinter.ttk",
        "PIL",
        "PIL.Image",
        "torch",
        "accelerate",
        "sentencepiece",
        "peft",
        "diffusers",
        "requests",
        "urllib.request",
        "json",
        "threading",
        "subprocess",
        "pathlib",
        "datetime",
        "base64",
        "random",
        "platform",
        "psutil._pslinux",
        "psutil._pswindows",
        "psutil._psosx",
    ]


def get_datas() -> list[tuple[str, str]]:
    """Retourne les fichiers/dossiers à inclure dans l'application."""
    datas = []

    # Inclure les modules TUSSI
    modules_dir = PROJECT_ROOT / "modules"
    if modules_dir.exists():
        datas.append((str(modules_dir), "modules"))

    # Inclure le fichier de configuration
    config_file = PROJECT_ROOT / "config.json"
    if config_file.exists():
        datas.append((str(config_file), "."))

    # Inclure le dossier de clé (sans la clé elle-même)
    c_dir = PROJECT_ROOT / ".c"
    if c_dir.exists():
        datas.append((str(c_dir / "keygen.py"), ".c"))

    return datas


def build(onefile: bool = False, debug: bool = False):
    """Lance la compilation avec PyInstaller."""
    os_name = platform.system()
    print(f"🏗️  Compilation pour : {os_name}")
    print(f"   Mode      : {'Fichier unique' if onefile else 'Dossier'}")
    print(f"   Source    : {PROJECT_ROOT / 'tussi_chat.py'}\n")

    # Construire la commande PyInstaller
    cmd = [
        sys.executable, "-m", "PyInstaller",
        str(PROJECT_ROOT / "tussi_chat.py"),
        "--name", "TUSSI",
        "--distpath", str(DIST_DIR),
        "--workpath", str(BUILD_DIR),
        "--noconfirm",
        "--clean",
    ]

    # Mode fichier unique vs dossier
    if onefile:
        cmd.append("--onefile")
    else:
        cmd.append("--onedir")

    # Interface graphique (pas de console sur Windows en prod)
    if os_name == "Windows" and not debug:
        cmd.append("--noconsole")  # Cache la console sur Windows
    else:
        cmd.append("--console")  # Garde la console (debug + Linux/macOS)

    # Imports cachés
    for imp in get_hidden_imports():
        cmd.extend(["--hidden-import", imp])

    # Données à inclure
    sep = ";" if os_name == "Windows" else ":"
    for src, dst in get_datas():
        cmd.extend(["--add-data", f"{src}{sep}{dst}"])

    # Icône (si disponible)
    icon_file = PROJECT_ROOT / "assets" / "tussi_icon.jpg"
    if icon_file.exists():
        cmd.extend(["--icon", str(icon_file)])
    else:
        print(f"💢💔💔💔💔🛑🛑❌❌❌❌❌❌❌❌❌❌❌❌❌❌❌❌❌❌❌❌\n\t\t icon non trouver {icon_file}")
        sys.exit(1)

    print(" Démarrage de la compilation...\n")
    print(f"   Commande : {' '.join(cmd[:5])} ...\n")

    result = subprocess.run(cmd, cwd=str(PROJECT_ROOT))

    if result.returncode == 0:
        print("\n" + "═" * 55)
        print("✅ Compilation réussie !")

        if os_name == "Windows":
            exe_path = DIST_DIR / "TUSSI" / "TUSSI.exe" if not onefile else DIST_DIR / "TUSSI.exe"
        elif os_name == "Darwin":
            exe_path = DIST_DIR / "TUSSI.app"
        else:
            exe_path = DIST_DIR / "TUSSI" / "TUSSI" if not onefile else DIST_DIR / "TUSSI"

        print(f"   Application : {exe_path}")
        print(f"\n💡 Pour distribuer TUSSI, copiez le dossier 'dist/TUSSI/'")
        print("   (incluez aussi les dossiers 'models/' et '.c/' dans la distribution)")
        print("═" * 55 + "\n")

        # Créer le script d'installation (Windows uniquement)
        if os_name == "Windows":
            _create_windows_installer()
    else:
        print("\n❌ La compilation a échoué. Vérifiez les erreurs ci-dessus.")
        sys.exit(1)


def _create_windows_installer():
    """Crée un script NSIS pour Windows (si NSIS est installé)."""
    nsis_script = PROJECT_ROOT / "installer" / "tussi_installer.nsi"
    nsis_script.parent.mkdir(exist_ok=True)

    script_content = '''
; TUSSI - Script d'installation NSIS
; Compilez avec : makensis tussi_installer.nsi

!define PRODUCT_NAME "TUSSI"
!define PRODUCT_VERSION "1.0"
!define PRODUCT_PUBLISHER "TUSSI AI"

Name "${PRODUCT_NAME} ${PRODUCT_VERSION}"
OutFile "TUSSI_Setup.exe"
InstallDir "$PROGRAMFILES64\\TUSSI"
InstallDirRegKey HKCU "Software\\TUSSI" ""
RequestExecutionLevel admin

Section "TUSSI (requis)"
  SetOutPath "$INSTDIR"
  File /r "..\\dist\\TUSSI\\*.*"

  ; Créer les dossiers nécessaires
  CreateDirectory "$INSTDIR\\models"
  CreateDirectory "$INSTDIR\\history"
  CreateDirectory "$INSTDIR\\.c"

  ; Raccourci Bureau
  CreateShortcut "$DESKTOP\\TUSSI.lnk" "$INSTDIR\\TUSSI.exe"

  ; Raccourci Menu Démarrer
  CreateDirectory "$SMPROGRAMS\\TUSSI"
  CreateShortcut "$SMPROGRAMS\\TUSSI\\TUSSI.lnk" "$INSTDIR\\TUSSI.exe"

  ; Clé de désinstallation
  WriteRegStr HKCU "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\TUSSI" "DisplayName" "TUSSI"
  WriteRegStr HKCU "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\TUSSI" "UninstallString" "$INSTDIR\\uninstall.exe"
  WriteUninstaller "$INSTDIR\\uninstall.exe"
SectionEnd

Section "Uninstall"
  Delete "$INSTDIR\\uninstall.exe"
  RMDir /r "$INSTDIR"
  Delete "$DESKTOP\\TUSSI.lnk"
  RMDir /r "$SMPROGRAMS\\TUSSI"
  DeleteRegKey HKCU "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\TUSSI"
SectionEnd
'''
    with open(nsis_script, "w", encoding="utf-8") as f:
        f.write(script_content)
    print(f"\n📦 Script d'installation Windows créé : {nsis_script}")
    print("   Pour créer l'installateur .exe : installez NSIS et compilez ce fichier")


if __name__ == "__main__":
    print_banner()

    parser = argparse.ArgumentParser(description="TUSSI - Compilation en application")
    parser.add_argument("--onefile", action="store_true", help="Compiler en un seul fichier")
    parser.add_argument("--clean", action="store_true", help="Nettoyer avant de compiler")
    parser.add_argument("--debug", action="store_true", help="Mode debug (avec console)")
    args = parser.parse_args()

    if not check_pyinstaller():
        sys.exit(1)

    if args.clean:
        clean()

    build(onefile=args.onefile, debug=args.debug)
