"""
TUSSI - Téléchargement du modèle IA
=====================================
Modèles optimisés pour machines légères (6 Go RAM, CPU uniquement).

Modèles recommandés pour TUSSI :
  [1] mT5-small    → 300 Mo  | 1.5 Go RAM | Multilingue 101 langues | DÉMARRAGE RAPIDE
  [2] Phi-2        → 1.8 Go  | 3.5 Go RAM | Excellent en français   | MEILLEUR CHOIX
  [3] DistilGPT2   → 320 Mo  | 1.5 Go RAM | Très léger              | TEST RAPIDE
  [4] DialoGPT     → 120 Mo  | 1.0 Go RAM | Ultra léger             | MACHINE FAIBLE
  [5] TinyLlama    → 700 Mo  | 2.5 Go RAM | Bon multilingue         | BON ÉQUILIBRE
"""

import os
import sys
import json
import argparse
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.resolve()
MODELS_DIR   = PROJECT_ROOT / "models"
MODELS_DIR.mkdir(exist_ok=True)

AVAILABLE_MODELS = {
    "1": {
        "name":        "mT5-small",
        "hf_id":       "google/mt5-small",
        "size_mb":     300,
        "ram_gb":      1.5,
        "languages":   "101 langues dont Français, Anglais, Arabe...",
        "description": "RECOMMANDÉ POUR DÉBUTER — Très léger, multilingue, entraînable facilement",
        "type":        "seq2seq",
        "safe":        True,
    },
    "2": {
        "name":        "Phi-2",
        "hf_id":       "microsoft/phi-2",
        "size_mb":     1800,
        "ram_gb":      3.5,
        "languages":   "Français, Anglais, multilingue",
        "description": "MEILLEUR CHOIX — Microsoft, excellent raisonnement, 1.8 Go seulement",
        "type":        "causal",
        "safe":        True,
    },
    "3": {
        "name":        "DistilGPT2",
        "hf_id":       "distilgpt2",
        "size_mb":     320,
        "ram_gb":      1.5,
        "languages":   "Anglais principalement",
        "description": "Ultra léger (320 Mo) — Bon pour tester rapidement",
        "type":        "causal",
        "safe":        True,
    },
    "4": {
        "name":        "DialoGPT-small",
        "hf_id":       "microsoft/DialoGPT-small",
        "size_mb":     120,
        "ram_gb":      1.0,
        "languages":   "Anglais",
        "description": "Le plus léger (120 Mo) — Pour les machines très limitées",
        "type":        "causal",
        "safe":        True,
    },
    "5": {
        "name":        "TinyLlama-1.1B",
        "hf_id":       "TinyLlama/TinyLlama-1.1B-Chat-v1.0",
        "size_mb":     700,
        "ram_gb":      2.5,
        "languages":   "Multilingue (bon en français)",
        "description": "Bon équilibre — 700 Mo, conversations naturelles",
        "type":        "causal",
        "safe":        True,
    },
}


def print_banner():
    print("""
╔══════════════════════════════════════════════════════════════╗
║   TUSSI — Téléchargement du Modèle IA                        ║
║   Optimisé pour : Core i7 6ème gen / 6 Go RAM / CPU only    ║
╚══════════════════════════════════════════════════════════════╝
""")


def list_models():
    print("📦 Modèles disponibles :\n")
    for key, m in AVAILABLE_MODELS.items():
        print(f"  [{key}] {m['name']}")
        print(f"       Taille    : {m['size_mb']} Mo  |  RAM requise : {m['ram_gb']} Go")
        print(f"       Langues   : {m['languages']}")
        print(f"       Info      : {m['description']}")
        print(f"       Sécurité  : Modèle open-source vérifié sur HuggingFace")
        print()


def check_ram(model_info: dict):
    """Vérifie que la RAM est suffisante et avertit sinon."""
    try:
        import psutil
        ram_dispo = psutil.virtual_memory().available / 1e9
        ram_total = psutil.virtual_memory().total / 1e9
        ram_need  = model_info["ram_gb"]
        print(f"   RAM totale     : {ram_total:.1f} Go")
        print(f"   RAM disponible : {ram_dispo:.1f} Go")
        print(f"   RAM requise    : {ram_need} Go")
        if ram_dispo < ram_need:
            print(f"\n⚠️  RAM disponible insuffisante ({ram_dispo:.1f} Go < {ram_need} Go).")
            print("   Fermez quelques applications et réessayez.")
            rep = input("   Continuer quand même ? (o/n) : ").strip().lower()
            if rep != "o":
                print("Annulé.")
                sys.exit(0)
        else:
            print("   ✅ RAM suffisante\n")
    except ImportError:
        print(f"   ℹ️  Assurez-vous d'avoir au moins {model_info['ram_gb']} Go de RAM libres\n")


def download_model(model_key: str):
    if model_key not in AVAILABLE_MODELS:
        print(f"❌ Modèle '{model_key}' inconnu.")
        sys.exit(1)

    m = AVAILABLE_MODELS[model_key]
    model_path = MODELS_DIR / m["name"]

    print(f"\n🚀 Téléchargement : {m['name']}")
    print(f"   Source  : {m['hf_id']} (HuggingFace — 100% sûr)")
    print(f"   Taille  : ~{m['size_mb']} Mo")
    print(f"   Dossier : {model_path}\n")

    print("⚙️  Vérification des ressources...")
    check_ram(m)

    # Déjà téléchargé ?
    if model_path.exists() and any(model_path.iterdir()):
        print(f"ℹ️  {m['name']} est déjà présent.")
        rep = input("   Re-télécharger ? (o/n) : ").strip().lower()
        if rep != "o":
            _set_active(m, model_path)
            print("✅ Modèle actif mis à jour.")
            return

    try:
        from transformers import AutoTokenizer
    except ImportError:
        print("❌ Lancez d'abord : python install_deps.py")
        sys.exit(1)

    model_path.mkdir(parents=True, exist_ok=True)

    # Tokenizer
    print("📥 Téléchargement du tokenizer...")
    try:
        tok = AutoTokenizer.from_pretrained(m["hf_id"], cache_dir=str(model_path))
        tok.save_pretrained(str(model_path))
        print("✅ Tokenizer OK")
    except Exception as e:
        print(f"❌ Erreur tokenizer : {e}"); sys.exit(1)

    # Modèle
    print(f"\n📥 Téléchargement du modèle (~{m['size_mb']} Mo)...\n")
    try:
        if m["type"] == "seq2seq":
            from transformers import AutoModelForSeq2SeqLM
            model = AutoModelForSeq2SeqLM.from_pretrained(
                m["hf_id"], cache_dir=str(model_path)
            )
        else:
            from transformers import AutoModelForCausalLM
            model = AutoModelForCausalLM.from_pretrained(
                m["hf_id"],
                cache_dir=str(model_path),
                trust_remote_code=True,
                low_cpu_mem_usage=True,
            )
        model.save_pretrained(str(model_path))
        print(f"\n✅ Modèle sauvegardé dans : {model_path}")
    except Exception as e:
        print(f"❌ Erreur : {e}"); sys.exit(1)

    _set_active(m, model_path)

    print("\n╔════════════════════════════════════════════════╗")
    print(f"║  ✅ {m['name']} téléchargé !                   ")
    print(f"║  Taille : ~{m['size_mb']} Mo — RAM utilisée : ~{m['ram_gb']} Go")
    print("╚════════════════════════════════════════════════╝")
    print("\n  → Démarrer TUSSI  : python tussi_chat.py")
    print("  → L'entraîner     : python train_text.py --interactive\n")


def _set_active(m: dict, model_path: Path):
    """Enregistre le modèle actif."""
    meta = {
        "model_name": m["name"],
        "hf_id":      m["hf_id"],
        "path":       str(model_path),
        "type":       m["type"],
        "size_mb":    m["size_mb"],
        "ram_gb":     m["ram_gb"],
        "languages":  m["languages"],
    }
    with open(MODELS_DIR / "active_model.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    print_banner()
    parser = argparse.ArgumentParser(description="TUSSI - Téléchargement du modèle")
    parser.add_argument("--list",  action="store_true", help="Lister les modèles")
    parser.add_argument("--model", type=str, help="Numéro du modèle à télécharger")
    args = parser.parse_args()

    if args.list:
        list_models(); sys.exit(0)

    if args.model:
        download_model(args.model)
    else:
        list_models()
        print("─" * 60)
        print("  Recommandation pour Core i7 6ème gen / 6 Go RAM :")
        print("  → [1] mT5-small  : 300 Mo  — pour démarrer tout de suite")
        print("  → [2] Phi-2      : 1.8 Go  — pour de meilleures réponses")
        print()
        choice = input("Votre choix [défaut: 1 — mT5-small] : ").strip()
        if not choice:
            choice = "1"
        download_model(choice)
