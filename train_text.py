"""
TUSSI - Entraînement du modèle sur texte
==========================================
Compatible avec tous les modèles légers de TUSSI :
  mT5-small, Phi-2, DistilGPT2, DialoGPT, TinyLlama

Détecte automatiquement le type de modèle actif
et adapte la méthode d'entraînement.

Utilisation :
  python train_text.py --interactive          # Saisie manuelle
  python train_text.py --data "Ton texte ici" # Texte direct
  python train_text.py --file donnees.txt     # Depuis un fichier
"""

import os
import sys
import json
import argparse
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).parent.resolve()
MODELS_DIR   = PROJECT_ROOT / "models"
TRAINED_DIR  = PROJECT_ROOT / "trained_model"
DATA_DIR     = PROJECT_ROOT / "data"
TRAINED_DIR.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)


def load_model_meta() -> dict:
    """Charge les infos du modèle actif."""
    meta_file = MODELS_DIR / "active_model.json"
    if not meta_file.exists():
        print("❌ Aucun modèle téléchargé. Lancez : python download_model.py")
        sys.exit(1)
    with open(meta_file, encoding="utf-8") as f:
        return json.load(f)


def prepare_dataset(texts: list[str], tokenizer, model_type: str, max_len: int = 256):
    """
    Prépare le dataset d'entraînement selon le type de modèle.

    Pour mT5 (seq2seq) : paires (entrée → sortie)
    Pour GPT-style     : séquences concaténées
    """
    from torch.utils.data import Dataset
    import torch

    class TUSSIDataset(Dataset):
        def __init__(self, encodings, labels=None):
            self.encodings = encodings
            self.labels    = labels

        def __len__(self):
            return self.encodings["input_ids"].shape[0]

        def __getitem__(self, idx):
            item = {k: v[idx] for k, v in self.encodings.items()}
            if self.labels is not None:
                item["labels"] = self.labels["input_ids"][idx]
            else:
                item["labels"] = item["input_ids"].clone()
            return item

    if model_type == "seq2seq":
        # mT5 : on split chaque texte en 2 → entrée/sortie
        inputs, targets = [], []
        for t in texts:
            words = t.split()
            mid   = max(1, len(words) // 2)
            inputs.append(" ".join(words[:mid]))
            targets.append(" ".join(words[mid:]))

        enc = tokenizer(inputs,  truncation=True, padding=True,
                        max_length=max_len, return_tensors="pt")
        lbl = tokenizer(targets, truncation=True, padding=True,
                        max_length=max_len, return_tensors="pt")
        return TUSSIDataset(enc, lbl)

    else:
        # GPT-style : séquences continues
        enc = tokenizer(texts, truncation=True, padding=True,
                        max_length=max_len, return_tensors="pt")
        return TUSSIDataset(enc)


def train(texts: list[str], epochs: int = 3, batch_size: int = 2,
          lr: float = 2e-5, output_name: str = None):
    """
    Lance le fine-tuning du modèle actif.

    Args:
        texts       : Textes d'entraînement
        epochs      : Nombre de passes sur les données
        batch_size  : Taille des lots (garder à 2 pour 6 Go RAM)
        lr          : Taux d'apprentissage
        output_name : Nom du dossier de sortie
    """
    import torch
    from transformers import AutoTokenizer, TrainingArguments, Trainer
    from transformers import DataCollatorForSeq2Seq, DataCollatorForLanguageModeling

    meta       = load_model_meta()
    model_path = meta["path"]
    model_type = meta.get("type", "causal")
    model_name = meta["model_name"]

    print(f"\n🔵 Entraînement de : {model_name}")
    print(f"   Type       : {model_type}")
    print(f"   Exemples   : {len(texts)}")
    print(f"   Epochs     : {epochs}")
    print(f"   Batch size : {batch_size}  (adapté pour 6 Go RAM)\n")

    # Charger tokenizer + modèle
    tokenizer = AutoTokenizer.from_pretrained(model_path)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    if model_type == "seq2seq":
        from transformers import AutoModelForSeq2SeqLM
        model = AutoModelForSeq2SeqLM.from_pretrained(model_path, torch_dtype=torch.float32)
        collator = DataCollatorForSeq2Seq(tokenizer, model=model, padding=True)
    else:
        from transformers import AutoModelForCausalLM
        model = AutoModelForCausalLM.from_pretrained(
            model_path, torch_dtype=torch.float32, trust_remote_code=True
        )
        collator = DataCollatorForLanguageModeling(tokenizer, mlm=False)

    dataset = prepare_dataset(texts, tokenizer, model_type)

    ts          = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_name = output_name or f"TUSSI_{model_name}_{ts}"
    output_dir  = TRAINED_DIR / output_name

    training_args = TrainingArguments(
        output_dir           = str(output_dir),
        num_train_epochs     = epochs,
        per_device_train_batch_size = batch_size,
        learning_rate        = lr,
        save_steps           = 200,
        save_total_limit     = 2,
        logging_steps        = 50,
        fp16                 = False,   # CPU uniquement — pas de fp16
        no_cuda              = True,    # Forcer CPU (i7 6ème gen sans GPU dédié)
        report_to            = "none",  # Pas de WandB
        dataloader_num_workers = 0,     # Windows : éviter les problèmes de multiprocessing
    )

    trainer = Trainer(
        model          = model,
        args           = training_args,
        train_dataset  = dataset,
        data_collator  = collator,
    )

    print("🚀 Entraînement en cours...\n")
    trainer.train()

    # Sauvegarder
    trainer.save_model(str(output_dir))
    tokenizer.save_pretrained(str(output_dir))

    # Mettre à jour le modèle actif vers la version fine-tunée
    meta_update = {
        "model_name": output_name,
        "hf_id":      meta["hf_id"],
        "path":       str(output_dir),
        "type":       model_type,
        "size_mb":    meta.get("size_mb", "?"),
        "ram_gb":     meta.get("ram_gb", "?"),
        "languages":  meta.get("languages", ""),
        "base_model": model_name,
        "trained_on": datetime.now().isoformat(),
        "examples":   len(texts),
    }
    with open(TRAINED_DIR / "active_trained_model.json", "w", encoding="utf-8") as f:
        json.dump(meta_update, f, indent=2, ensure_ascii=False)

    print(f"\n✅ Entraînement terminé !")
    print(f"   Modèle sauvegardé : {output_dir}")
    print(f"   Pour l'utiliser   : mettez à jour models/active_model.json\n")
    return str(output_dir)


def interactive_mode():
    """Mode interactif : l'utilisateur saisit les exemples un à un."""
    print("""
╔════════════════════════════════════════════════════╗
║  TUSSI — Entraînement interactif                   ║
║  Entrez vos textes, tapez FIN pour démarrer.       ║
╚════════════════════════════════════════════════════╝

Conseils :
  → Plus vos textes sont en français, mieux TUSSI parlera français
  → Entrez des phrases complètes et naturelles
  → Minimum 10 exemples recommandés pour un bon résultat

""")
    texts = []
    while True:
        try:
            line = input(f"  Texte #{len(texts)+1} (ou FIN) > ").strip()
        except (KeyboardInterrupt, EOFError):
            break
        if line.upper() == "FIN" or not line:
            break
        texts.append(line)
        print(f"  ✅ Ajouté ({len(texts)} texte(s))\n")

    if not texts:
        print("❌ Aucun texte fourni.")
        return

    # Sauvegarder les données
    ts        = datetime.now().strftime("%Y%m%d_%H%M%S")
    data_file = DATA_DIR / f"interactive_{ts}.json"
    with open(data_file, "w", encoding="utf-8") as f:
        json.dump({"texts": texts, "source": "interactive", "date": ts}, f,
                  indent=2, ensure_ascii=False)
    print(f"\n💾 Données sauvegardées : {data_file}\n")
    train(texts)


# ─── Point d'entrée ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="TUSSI - Entraînement sur texte")
    parser.add_argument("--interactive", action="store_true", help="Mode saisie interactive")
    parser.add_argument("--data",   type=str, help="Texte direct")
    parser.add_argument("--file",   type=str, help="Fichier .txt ou .json")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--batch",  type=int, default=2)
    parser.add_argument("--lr",     type=float, default=2e-5)
    parser.add_argument("--name",   type=str, help="Nom du modèle entraîné")
    args = parser.parse_args()

    if args.interactive:
        interactive_mode()
    elif args.data:
        train([args.data], epochs=args.epochs, batch_size=args.batch,
              lr=args.lr, output_name=args.name)
    elif args.file:
        p = Path(args.file)
        if not p.exists():
            print(f"❌ Fichier introuvable : {p}"); sys.exit(1)
        if p.suffix == ".json":
            with open(p, encoding="utf-8") as f:
                data = json.load(f)
            texts = data.get("texts", []) if isinstance(data, dict) else data
        else:
            with open(p, encoding="utf-8", errors="replace") as f:
                texts = [l.strip() for l in f if l.strip()]
        print(f"📂 {len(texts)} exemples chargés depuis {p.name}")
        train(texts, epochs=args.epochs, batch_size=args.batch,
              lr=args.lr, output_name=args.name)
    else:
        print("Usage :")
        print("  python train_text.py --interactive")
        print("  python train_text.py --file mon_fichier.txt")
        print("  python train_text.py --data 'Mon texte exemple'")
