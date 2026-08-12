"""
TUSSI - Entraînement ultra-minimal
=====================================
Adapté pour i7 6ème gen / 16 Go RAM / CPU uniquement
Utilise LoRA (Low-Rank Adaptation) pour entraîner
seulement ~0.1% des paramètres → rapide et léger

Phases disponibles :
  1 - Personnalité et salutations (fr)
  2 - Reconnaissance de commandes
  3 - Compréhension des demandes
  all - Toutes les phases

Usage :
  python train_tussi.py --phase 1
  python train_tussi.py --phase 2
  python train_tussi.py --phase all
"""

import os
import sys
import json
import argparse
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.resolve()
TRAINING_DIR = PROJECT_ROOT / "training"
DATA_DIR     = TRAINING_DIR / "data"                            # Données d'entraînement (JSON)
ADAPTER_DIR  = TRAINING_DIR / "adapters"                        # Adaptateurs LoRA entraînés, il sert de dossier de sauvegarde pour les nouveaux adaptateurs comme "lora_phase1", "lora_phase2", etc.
MODEL_DIR    = PROJECT_ROOT / "models" / "DialoGPT" / "final"   # Modèle de base DialoGPT (téléchargé avec download_model.py)

PHASES = {
    "1": ("phase1_personnalite.json",  "Phase 1 — Personnalité"),
    "2": ("phase2_commandes.json",     "Phase 2 — Commandes"),
    "3": ("phase3_comprehension.json", "Phase 3 — Compréhension"),
}


def check_resources():
    """Vérifie que la machine peut faire l'entraînement."""
    import psutil
    ram = psutil.virtual_memory()
    ram_dispo = ram.available / 1e9
    cpu = psutil.cpu_percent(interval=1)

    print("\n📊 Ressources disponibles :")
    print("   RAM disponible : {:.1f} Go".format(ram_dispo))
    print("   CPU actuel     : {:.0f}%".format(cpu))

    if ram_dispo < 3.0:
        print("\n⚠️  Attention : moins de 3 Go de RAM disponible.")
        print("   Fermez d'autres applications avant de continuer.")
        rep = input("   Continuer quand même ? (oui/non) : ").strip().lower()
        if rep.lower() not in ["oui", "o", "yes",  "y"]:
            sys.exit(0)

    if cpu > 85:
        print("\n⚠️  CPU déjà très chargé ({:.0f}%).".format(cpu))
        print("   L'entraînement va chauffer votre machine.")
        print("   Conseil : fermez les autres programmes d'abord.")
        rep = input("   Continuer ? (oui/non) : ").strip().lower()
        if rep.lower() not in ["oui", "o", "yes", "y"]:
            sys.exit(0)


def load_data(phase_key):
    """Charge les données d'entraînement d'une phase."""
    if phase_key == "all":
        all_data = []
        for key in ["1", "2", "3"]:
            fname, _ = PHASES[key]
            fpath = DATA_DIR / fname
            if fpath.exists():
                data = json.loads(fpath.read_text(encoding="utf-8"))
                all_data.extend(data)
                print("   ✅ {} exemples depuis {}".format(len(data), fname))
        return all_data
    else:
        fname, label = PHASES[phase_key]
        fpath = DATA_DIR / fname
        if not fpath.exists():
            print("❌ Fichier introuvable : {}".format(fpath))
            sys.exit(1)
        data = json.loads(fpath.read_text(encoding="utf-8"))
        print("   ✅ {} exemples chargés".format(len(data)))
        return data


def prepare_texts(data):
    """Convertit les données en textes formatés pour DialoGPT."""
    texts = []
    for item in data:
        inp  = item.get("input", "").strip()
        out  = item.get("output", "").strip()
        # Format DialoGPT : entrée EOS sortie EOS
        text = "{}<|endoftext|>{}<|endoftext|>".format(inp, out)
        texts.append(text)
    return texts


def train(phase_key):
    """Lance l'entraînement pour une phase donnée."""
    label = "Toutes les phases" if phase_key == "all" else PHASES[phase_key][1]
    print("\n" + "═" * 55)
    print("  🧠 Entraînement TUSSI — {}".format(label))
    print("═" * 55)

    check_resources()

    print("\n📂 Chargement des données...")
    data = load_data(phase_key)
    if not data:
        print("❌ Aucune donnée trouvée.")
        sys.exit(1)
    print("   Total : {} exemples".format(len(data)))

    print("\n🔧 Chargement du modèle de base...")
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM

    tokenizer = AutoTokenizer.from_pretrained(str(MODEL_DIR))
    tokenizer.add_special_tokens({"pad_token": "[PAD]"})

    model = AutoModelForCausalLM.from_pretrained(
        str(MODEL_DIR),
        low_cpu_mem_usage=True,
    )
    model.resize_token_embeddings(len(tokenizer))

    # ── LoRA — entraîne seulement les couches d'attention ─────────────
    print("🔩 Application de LoRA (entraînement léger)...")
    try:
        from peft import LoraConfig, get_peft_model, TaskType

        lora_config = LoraConfig(
            task_type=TaskType.CAUSAL_LM,
            r=4,              # rang très bas = très léger
            lora_alpha=8,
            lora_dropout=0.05,
            target_modules=["c_attn"],   # seulement les couches attention
            bias="none",
        )
        model = get_peft_model(model, lora_config)
        trainable, total = model.get_nb_trainable_parameters()
        print("   Paramètres entraînables : {:,} / {:,} ({:.3f}%)".format(
            trainable, total, 100 * trainable / total
        ))
        use_lora = True
    except ImportError:
        print("   ⚠️  peft non installé — entraînement complet (plus lent)")
        print("   Installez avec : pip install peft")
        use_lora = False
    except Exception as e:
        print("   ⚠️  LoRA non disponible : {} — entraînement standard".format(e))
        use_lora = False

    # ── Préparer les données ───────────────────────────────────────────
    print("\n📝 Préparation des données...")
    texts   = prepare_texts(data)
    encodings = tokenizer(
        texts,
        truncation=True,
        max_length=128,
        padding="max_length",
        return_tensors="pt",
    )
    input_ids      = encodings["input_ids"]
    attention_mask = encodings["attention_mask"]
    labels         = input_ids.clone()
    # Ignorer le padding dans la loss
    labels[labels == tokenizer.pad_token_id] = -100

    # ── Paramètres d'entraînement ultra-minimal ───────────────────────
    EPOCHS     = 3      # 3 passes sur les données
    BATCH_SIZE = 1      # 1 exemple à la fois (économise la RAM)
    LR         = 5e-5   # taux d'apprentissage

    optimizer = torch.optim.AdamW(
        filter(lambda p: p.requires_grad, model.parameters()),
        lr=LR
    )

    # ── Boucle d'entraînement ──────────────────────────────────────────
    print("\n🚀 Démarrage de l'entraînement...")
    print("   Epochs    : {}".format(EPOCHS))
    print("   Batch     : {}".format(BATCH_SIZE))
    print("   Exemples  : {}".format(len(texts)))
    print("   Durée est.: ~{} minutes\n".format(
        max(1, len(texts) * EPOCHS // 10)
    ))

    model.train()
    total_steps = len(texts) * EPOCHS
    step        = 0
    start_time  = time.time()

    for epoch in range(EPOCHS):
        epoch_loss = 0.0
        for i in range(0, len(input_ids), BATCH_SIZE):
            batch_input  = input_ids[i:i+BATCH_SIZE]
            batch_mask   = attention_mask[i:i+BATCH_SIZE]
            batch_labels = labels[i:i+BATCH_SIZE]

            optimizer.zero_grad()
            outputs = model(
                input_ids=batch_input,
                attention_mask=batch_mask,
                labels=batch_labels,
            )
            loss = outputs.loss
            loss.backward()
            optimizer.step()

            epoch_loss += loss.item()
            step       += 1

            # Afficher la progression toutes les 5 étapes
            if step % 5 == 0 or step == total_steps:
                elapsed  = time.time() - start_time
                progress = step / total_steps
                remaining = (elapsed / progress - elapsed) if progress > 0 else 0
                bar = "█" * int(progress * 20) + "░" * (20 - int(progress * 20))
                print("  [{}] {}/{} | Loss: {:.4f} | {:.0f}s restant   ".format(
                    bar, step, total_steps,
                    loss.item(), remaining
                ), end="\r", flush=True)

        avg_loss = epoch_loss / len(input_ids)
        print("\n  ✅ Epoch {}/{} terminée — Loss moyenne: {:.4f}".format(
            epoch+1, EPOCHS, avg_loss
        ))

    total_time = time.time() - start_time
    print("\n✅ Entraînement terminé en {:.0f} secondes !".format(total_time))

    # ── Sauvegarder l'adaptateur ───────────────────────────────────────
    print("\n💾 Sauvegarde...")
    ADAPTER_DIR.mkdir(parents=True, exist_ok=True)

    if use_lora:
        adapter_name = "lora_phase{}".format(phase_key)
        save_path    = ADAPTER_DIR / adapter_name
        model.save_pretrained(str(save_path))
        tokenizer.save_pretrained(str(save_path))
        print("   Adaptateur LoRA sauvegardé : {}".format(save_path))
    else:
        save_path = PROJECT_ROOT / "trained_model" / "tussi_phase{}".format(phase_key)
        save_path.mkdir(parents=True, exist_ok=True)
        model.save_pretrained(str(save_path))
        tokenizer.save_pretrained(str(save_path))
        print("   Modèle sauvegardé : {}".format(save_path))

    # Mettre à jour le registre d'entraînement
    registry_path = TRAINING_DIR / "training_log.json"                  # Journal de tous les entraînements (date, phase, perte, durée, etc.)
    registry = {}
    if registry_path.exists():
        registry = json.loads(registry_path.read_text(encoding="utf-8"))

    registry["phase_{}".format(phase_key)] = {
        "date":       time.strftime("%Y-%m-%d %H:%M"),
        "examples":   len(data),
        "epochs":     EPOCHS,
        "final_loss": avg_loss,
        "duration_s": int(total_time),
        "adapter":    str(save_path),
        "lora":       use_lora,
    }
    registry_path.write_text(
        json.dumps(registry, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print("\n🎉 TUSSI a été entraîné avec succès !")
    print("   Pour utiliser cet entraînement") #, relancez : python tussi_chat.py")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Entraîner TUSSI")
    parser.add_argument(
        "--phase",
        choices=["1", "2", "3", "all"],
        default="1",
        help="Phase d'entraînement (1=personnalité, 2=commandes, 3=compréhension, all=tout)"
    )
    args = parser.parse_args()

    if not MODEL_DIR.exists():
        print("❌ Modèle DialoGPT introuvable dans : {}".format(MODEL_DIR))
        print("   Lancez d'abord : python download_model.py")
        sys.exit(1)
    print(f"Modele trouver ",format(MODEL_DIR))

    train(args.phase)
