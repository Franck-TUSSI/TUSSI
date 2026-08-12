"""
TUSSI - Script d'installation automatique des dépendances
===========================================================
Version corrigée — Compatible Python 3.8, 3.9, 3.10, 3.11, 3.12, 3.13
Résout automatiquement les problèmes courants Windows :
  - Pas de Visual C++ Build Tools
  - Conflit de versions Python
  - Erreurs de compilation (psutil, numpy, etc.)
  - Problème PyTorch multi-argument

Utilisation :
  python install_deps.py           # Installation complète
  python install_deps.py --check   # Vérifier seulement
  python install_deps.py --license # Générer une licence
"""

import os
import sys
import subprocess
import platform
import argparse
from pathlib import Path
from datetime import datetime, timedelta

PROJECT_ROOT = Path(__file__).parent.resolve()


# ══════════════════════════════════════════════════════════════════════════════
#  BANNIÈRE
# ══════════════════════════════════════════════════════════════════════════════
def print_banner():
    print("""
╔══════════════════════════════════════════════════════════╗
║  TUSSI - Installation des dépendances                    ║
║  Technologies Universelles pour les Systèmes             ║
║  Stratégiques et Intelligentes                           ║
╚══════════════════════════════════════════════════════════╝
    """)


# ══════════════════════════════════════════════════════════════════════════════
#  VÉRIFICATION PYTHON
# ══════════════════════════════════════════════════════════════════════════════
def check_python_version() -> bool:
    """
    Vérifie la version Python.
    Python 3.8 est toléré avec des versions de librairies adaptées.
    Python 3.10+ est recommandé.
    Retourne True si on peut continuer.
    """
    v = sys.version_info
    print(f"🐍 Python {v.major}.{v.minor}.{v.micro} détecté")
    print(f"   Chemin : {sys.executable}")

    if v.major < 3 or (v.major == 3 and v.minor < 8):
        print("❌ Python 3.8 minimum requis !")
        print("   Téléchargez Python 3.11 sur : https://python.org/downloads/")
        print("   Cochez 'Add Python to PATH' lors de l'installation !")
        sys.exit(1)

    if v.major == 3 and v.minor < 10:
        print(f"⚠️  Python {v.minor} détecté — certaines librairies seront en version réduite.")
        print("   Recommandé : Python 3.11 pour les meilleures performances.")
        print("   TUSSI fonctionnera quand même correctement.\n")
    else:
        print("✅ Version Python compatible\n")

    return True


# ══════════════════════════════════════════════════════════════════════════════
#  DÉTECTION CONFLIT PYTHON / VENV
# ══════════════════════════════════════════════════════════════════════════════
def check_venv_conflict() -> bool:
    """
    Détecte si le venv existant a été créé avec une version Python différente.
    Si conflit détecté, propose de supprimer et recréer le venv.
    """
    venv_path = PROJECT_ROOT / "venv"
    if not venv_path.exists():
        return True  # Pas de venv → pas de conflit

    # Lire la version Python du venv
    if platform.system() == "Windows":
        venv_python = venv_path / "Scripts" / "python.exe"
    else:
        venv_python = venv_path / "bin" / "python"

    if not venv_python.exists():
        return True

    try:
        result = subprocess.run(
            [str(venv_python), "--version"],
            capture_output=True, text=True, timeout=5
        )
        venv_ver = result.stdout.strip() + result.stderr.strip()
        current_ver = f"Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"

        print(f"📋 Venv Python  : {venv_ver}")
        print(f"📋 Python actuel: {current_ver}")

        # Extraire la version mineure du venv
        parts = venv_ver.replace("Python ", "").split(".")
        venv_minor = int(parts[1]) if len(parts) > 1 else 0
        curr_minor = sys.version_info.minor

        if venv_minor != curr_minor:
            print(f"\n⚠️  CONFLIT DÉTECTÉ : le venv utilise Python 3.{venv_minor} "
                  f"mais vous lancez Python 3.{curr_minor}.")
            print("   Cela cause des erreurs de compilation (cpython-313 vs 38, etc.)")
            print("\n   Solutions :")
            print("   [1] Supprimer et recréer le venv (recommandé)")
            print("   [2] Continuer quand même (risqué)")
            choice = input("\n   Votre choix [1] : ").strip()
            if choice != "2":
                print("\n🗑️  Suppression de l'ancien venv...")
                import shutil
                shutil.rmtree(str(venv_path))
                print("✅ Ancien venv supprimé\n")
        else:
            print("✅ Venv compatible avec Python actuel\n")
    except Exception:
        pass

    return True


# ══════════════════════════════════════════════════════════════════════════════
#  CRÉATION DU VENV
# ══════════════════════════════════════════════════════════════════════════════
def create_venv() -> Path:
    """Crée l'environnement virtuel avec le Python actuel."""
    venv_path = PROJECT_ROOT / "venv"
    if venv_path.exists():
        print(f"ℹ️  Environnement virtuel existant : {venv_path}")
        return venv_path

    print(f"📦 Création du venv avec {sys.executable}...")
    subprocess.run([sys.executable, "-m", "venv", str(venv_path)], check=True)
    print(f"✅ Venv créé : {venv_path}\n")
    return venv_path


def get_pip(venv_path: Path) -> str:
    """Retourne le chemin pip du venv."""
    if platform.system() == "Windows":
        return str(venv_path / "Scripts" / "pip.exe")
    return str(venv_path / "bin" / "pip")


def get_python(venv_path: Path) -> str:
    """Retourne le chemin python du venv."""
    if platform.system() == "Windows":
        return str(venv_path / "Scripts" / "python.exe")
    return str(venv_path / "bin" / "python")


# ══════════════════════════════════════════════════════════════════════════════
#  INSTALLATION D'UN PACKAGE AVEC RETRY ET FALLBACK
# ══════════════════════════════════════════════════════════════════════════════
def run_pip(pip: str, args: list, description: str) -> bool:
    """
    Lance pip avec les arguments donnés.
    Retourne True si succès, False sinon.
    """
    print(f"  📥 {description}...")
    try:
        result = subprocess.run(
            [pip] + args,
            timeout=600,
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            print(f"  ✅ {description}")
            return True
        else:
            # Afficher seulement la dernière ligne d'erreur (plus lisible)
            err_lines = [l for l in result.stderr.split("\n") if l.strip()]
            short_err = err_lines[-1] if err_lines else "Erreur inconnue"
            print(f"  ⚠️  {description} — {short_err[:120]}")
            return False
    except subprocess.TimeoutExpired:
        print(f"  ⚠️  {description} — Timeout (connexion lente ?)")
        return False
    except Exception as e:
        print(f"  ⚠️  {description} — {e}")
        return False


def install_package_smart(pip: str, package_name: str,
                           fallback: str = None, description: str = "") -> bool:
    """
    Installe un package en gérant les cas courants d'échec Windows :
    - Essaie d'abord les wheels précompilés (--only-binary)
    - Si échec, essaie la version fallback (plus ancienne, souvent compatible)
    - Si toujours échec, affiche un message d'aide clair

    Args:
        pip          : Chemin vers pip
        package_name : Nom du package (ex: "psutil>=5.9.0")
        fallback     : Version de fallback (ex: "psutil==5.8.0")
        description  : Nom lisible
    """
    desc = description or package_name

    # Tentative 1 : wheels précompilés (évite de compiler du C/C++)
    ok = run_pip(pip, ["install", package_name, "--only-binary=:all:", "--quiet"], desc)
    if ok:
        return True

    # Tentative 2 : installation normale
    ok = run_pip(pip, ["install", package_name, "--quiet"], desc)
    if ok:
        return True

    # Tentative 3 : version fallback si fournie
    if fallback:
        print(f"     → Essai avec version de compatibilité : {fallback}")
        ok = run_pip(pip, ["install", fallback, "--only-binary=:all:", "--quiet"], desc + " (compatibilité)")
        if ok:
            return True
        ok = run_pip(pip, ["install", fallback, "--quiet"], desc + " (compatibilité)")
        if ok:
            return True

    print(f"  ❌ Impossible d'installer {desc}")
    return False


# ══════════════════════════════════════════════════════════════════════════════
#  INSTALLATION DE PYTORCH (cas spécial — plusieurs arguments)
# ══════════════════════════════════════════════════════════════════════════════
def install_pytorch(pip: str):
    """
    Installe PyTorch CPU de façon compatible.
    CORRECTION du bug précédent : les arguments --index-url doivent être
    passés séparément, pas dans un seul string.
    """
    print("\n  📥 PyTorch CPU (peut prendre 5-10 min)...")
    v = sys.version_info

    # Choisir la bonne version selon Python
    if v.minor <= 8:
        # Python 3.8 → PyTorch 2.0.x (dernière version compatible)
        torch_ver = "torch==2.0.1"
        whl_url   = "https://download.pytorch.org/whl/cpu"
    elif v.minor == 9:
        torch_ver = "torch==2.1.2"
        whl_url   = "https://download.pytorch.org/whl/cpu"
    else:
        # Python 3.10+ → dernière version stable
        torch_ver = "torch"
        whl_url   = "https://download.pytorch.org/whl/cpu"

    # ── Méthode correcte : arguments séparés ─────────────────────────────
    result = subprocess.run(
        [pip, "install", torch_ver, "--index-url", whl_url, "--quiet"],
        timeout=600,
        capture_output=True,
        text=True
    )
    if result.returncode == 0:
        print("  ✅ PyTorch CPU installé")
        return True

    # Fallback : sans --index-url (version PyPI directe, un peu plus lourde)
    print("     → Essai sans index spécifique...")
    result2 = subprocess.run(
        [pip, "install", "torch", "--quiet"],
        timeout=600, capture_output=True, text=True
    )
    if result2.returncode == 0:
        print("  ✅ PyTorch installé (version PyPI)")
        return True

    print("  ❌ PyTorch non installé")
    print("     Installez-le manuellement : pip install torch --index-url https://download.pytorch.org/whl/cpu")
    return False


# ══════════════════════════════════════════════════════════════════════════════
#  INSTALLATION PRINCIPALE
# ══════════════════════════════════════════════════════════════════════════════
def install_all(minimal: bool = False):
    """
    Installe toutes les dépendances avec des versions adaptées à Python 3.8+.
    Utilise uniquement des wheels précompilés quand possible pour éviter
    les erreurs de compilation (Visual C++, Rust, etc.).
    """
    venv_path = create_venv()
    pip       = get_pip(venv_path)
    v         = sys.version_info

    # Mise à jour de pip
    print("📦 Mise à jour de pip...\n")
    subprocess.run([pip, "install", "--upgrade", "pip", "--quiet"])

    # ── Dépendances de base ───────────────────────────────────────────────
    print("📦 Installation des dépendances de base...\n")

    # psutil : wheels disponibles pour toutes les versions Windows
    install_package_smart(pip, "psutil", "psutil==5.9.5",
                          "Moniteur système (CPU/RAM/Disque)")

    install_package_smart(pip, "requests", description="Requêtes HTTP")

    if minimal:
        print("\n✅ Installation minimale terminée.")
        return

    # ── Modules IA ───────────────────────────────────────────────────────
    print("\n📦 Installation des modules IA...\n")

    # transformers : version compatible Python 3.8
    if v.minor <= 8:
        install_package_smart(
            pip, "transformers==4.35.2",
            fallback="transformers==4.30.0",
            description="Transformers HuggingFace (compatible Python 3.8)"
        )
        install_package_smart(
            pip, "huggingface-hub==0.19.4",
            fallback="huggingface-hub==0.16.4",
            description="HuggingFace Hub (compatible Python 3.8)"
        )
        install_package_smart(
            pip, "accelerate==0.24.1",
            description="Accelerate (compatible Python 3.8)"
        )
    else:
        install_package_smart(
            pip, "transformers>=4.36.0",
            description="Transformers HuggingFace"
        )
        install_package_smart(
            pip, "huggingface-hub>=0.20.0",
            description="HuggingFace Hub"
        )
        install_package_smart(
            pip, "accelerate>=0.26.0",
            description="Accelerate"
        )

    install_package_smart(pip, "sentencepiece", description="SentencePiece (tokenizer)")

    # peft : versions compatibles Python 3.8
    if v.minor <= 8:
        install_package_smart(pip, "peft==0.6.2", description="PEFT LoRA (Python 3.8)")
    else:
        install_package_smart(pip, "peft>=0.9.0", description="PEFT LoRA")

    # datasets : numpy requis avant, version sans pandas pour Python 3.8
    if v.minor <= 8:
        run_pip(pip, ["install", "numpy==1.24.4", "--only-binary=:all:", "--quiet"], "NumPy (Python 3.8)")
        install_package_smart(pip, "datasets==2.14.7", description="Datasets (Python 3.8)")
    else:
        run_pip(pip, ["install", "numpy", "--only-binary=:all:", "--quiet"], "NumPy")
        install_package_smart(pip, "datasets>=2.16.0", description="Datasets HuggingFace")

    # ── PyTorch ───────────────────────────────────────────────────────────
    print("\n📦 Installation de PyTorch...\n")
    install_pytorch(pip)

    # ── Images ───────────────────────────────────────────────────────────
    print("\n📦 Installation des modules image...\n")
    install_package_smart(pip, "Pillow", description="Pillow (traitement images)")
    install_package_smart(pip, "pdfplumber", description="PDFPlumber (extraction PDF)")

    # ── PyInstaller ───────────────────────────────────────────────────────
    print("\n📦 Installation de PyInstaller...\n")
    if v.minor <= 8:
        install_package_smart(pip, "pyinstaller==5.13.2", description="PyInstaller (Python 3.8)")
    else:
        install_package_smart(pip, "pyinstaller>=6.0.0", description="PyInstaller")

    # ── Résumé ────────────────────────────────────────────────────────────
    print("\n" + "═" * 58)
    print("  Installation terminée !")
    print()
    print("  Prochaines étapes :")
    if platform.system() == "Windows":
        print("    1. Activez le venv  : venv\\Scripts\\activate")
    else:
        print("    1. Activez le venv  : source venv/bin/activate")
    print("    2. Téléchargez un modèle : python download_model.py")
    print("    3. Démarrez TUSSI        : python tussi_chat.py")
    print("═" * 58 + "\n")


# ══════════════════════════════════════════════════════════════════════════════
#  VÉRIFICATION DE L'INSTALLATION
# ══════════════════════════════════════════════════════════════════════════════
def check_installation():
    """Vérifie quelles dépendances sont installées."""
    print("🔍 Vérification de l'installation...\n")
    checks = [
        ("psutil",           "Moniteur système"),
        ("transformers",     "Transformers IA"),
        ("torch",            "PyTorch"),
        ("huggingface_hub",  "HuggingFace Hub"),
        ("sentencepiece",    "SentencePiece"),
        ("PIL",              "Pillow (images)"),
        ("pdfplumber",       "Extraction PDF"),
        ("peft",             "PEFT LoRA"),
    ]
    ok_count = 0
    for module, name in checks:
        try:
            mod = __import__(module)
            ver = getattr(mod, "__version__", "?")
            print(f"  ✅ {name:<30} v{ver}")
            ok_count += 1
        except ImportError:
            print(f"  ❌ {name:<30} manquant")

    print(f"\n  {ok_count}/{len(checks)} dépendances installées")
    if ok_count == len(checks):
        print("  ✅ Tout est prêt !")
    else:
        print("  → Relancez : python install_deps.py")


# ══════════════════════════════════════════════════════════════════════════════
#  GÉNÉRATION DE LICENCE
# ══════════════════════════════════════════════════════════════════════════════
def generate_license():
    """Génère une licence de test valable 1 an."""
    sys.path.insert(0, str(PROJECT_ROOT / ".c"))
    try:
        from keygen import create_license
        expiry    = (datetime.now() + timedelta(days=365)).strftime("%Y/%m/%d")
        key_path  = PROJECT_ROOT / ".c" / "license.key"
        key_path.parent.mkdir(exist_ok=True)
        create_license(expiry, str(key_path))
        print(f"\n  🔑 Licence créée — valable jusqu'au : {expiry}")
    except Exception as e:
        print(f"\n  ⚠️  Licence non générée : {e}")


# ══════════════════════════════════════════════════════════════════════════════
#  POINT D'ENTRÉE
# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    print_banner()

    parser = argparse.ArgumentParser(description="TUSSI - Installation")
    parser.add_argument("--minimal", action="store_true",
                        help="Installation minimale (sans IA)")
    parser.add_argument("--check",   action="store_true",
                        help="Vérifier l'installation")
    parser.add_argument("--license", action="store_true",
                        help="Générer une licence de test")
    args = parser.parse_args()

    check_python_version()
    check_venv_conflict()

    if args.check:
        check_installation()
    elif args.license:
        generate_license()
    else:
        install_all(minimal=args.minimal)
        generate_license()
