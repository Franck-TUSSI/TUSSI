"""
TUSSI - Moteur IA principal
DialoGPT + chargement automatique des adaptateurs LoRA entraînés
"""

import sys
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.resolve()
MODELS_DIR   = PROJECT_ROOT / "models"
ADAPTER_DIR  = PROJECT_ROOT / "training" / "adapters"


def find_model_files(base_path):
    base = Path(base_path)
    if (base / "config.json").exists():
        try:
            cfg = json.loads((base / "config.json").read_text(encoding="utf-8"))
            if "model_type" in cfg:
                return str(base)
        except Exception:
            pass
    for config_file in base.rglob("config.json"):
        try:
            cfg = json.loads(config_file.read_text(encoding="utf-8"))
            if "model_type" in cfg:
                return str(config_file.parent)
        except Exception:
            continue
    return None


def find_best_adapter():
    """Cherche le meilleur adaptateur entraîné disponible."""
    if not ADAPTER_DIR.exists():
        return None
    # Priorité : all > 3 > 2 > 1
    for name in ["lora_phaseall", "lora_phase3", "lora_phase2", "lora_phase1"]:
        path = ADAPTER_DIR / name
        if path.exists() and (path / "adapter_config.json").exists():
            return str(path)
    return None


def load_active_model():
    meta_file = MODELS_DIR / "active_model.json"
    if not meta_file.exists():
        print("Aucun modele. Lancez : python download_model.py")
        sys.exit(1)

    with open(meta_file, encoding="utf-8") as f:
        meta = json.load(f)

    model_name = meta["model_name"]
    model_type = meta.get("type", "causal")
    size_mb    = meta.get("size_mb", "?")
    base_path  = meta.get("path", str(MODELS_DIR / model_name))

    print("\n🔵 Chargement de : {}".format(model_name))
    print("   Taille  : ~{} Mo".format(size_mb))

    model_path = find_model_files(base_path)
    if model_path is None:
        print("❌ Fichiers introuvables. Relancez : python download_model.py")
        sys.exit(1)

    print("   Chemin  : {}".format(model_path))
    meta["path"] = model_path
    with open(meta_file, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)

    try:
        import torch
        from transformers import AutoTokenizer, AutoModelForCausalLM

        print("   Chargement tokenizer...")
        tokenizer = AutoTokenizer.from_pretrained(model_path)
        tokenizer.add_special_tokens({"pad_token": "[PAD]"})

        print("   Chargement modele...")
        model = AutoModelForCausalLM.from_pretrained(
            model_path,
            low_cpu_mem_usage=True,
        )
        model.resize_token_embeddings(len(tokenizer))

        # ── Charger l'adaptateur LoRA si disponible ────────────────────
        adapter_path = find_best_adapter()
        if adapter_path:
            try:
                from peft import PeftModel
                print("   Chargement adaptateur : {}".format(
                    Path(adapter_path).name
                ))
                model = PeftModel.from_pretrained(model, adapter_path)
                print("   ✅ Adaptateur chargé !")
            except ImportError:
                print("   ℹ️  peft non installé — modèle de base utilisé")
            except Exception as e:
                print("   ⚠️  Adaptateur ignoré : {}".format(e))
        else:
            print("   ℹ️  Aucun adaptateur — modèle de base")

        model.eval()
        print("✅ {} chargé !\n".format(model_name))

        conversation_ids = []

        def infer(prompt, max_tokens=200, temperature=0.8):
            new_input = tokenizer(
                prompt + tokenizer.eos_token,
                return_tensors="pt",
                padding=True,
                return_attention_mask=True,
            )
            input_ids      = new_input["input_ids"]
            attention_mask = new_input["attention_mask"]

            if conversation_ids:
                history = conversation_ids[-4:]
                bot_input_ids      = torch.cat(history + [input_ids], dim=-1)
                bot_attention_mask = torch.ones_like(bot_input_ids)
            else:
                bot_input_ids      = input_ids
                bot_attention_mask = attention_mask

            with torch.no_grad():
                output = model.generate(
                    bot_input_ids,
                    attention_mask=bot_attention_mask,
                    max_new_tokens=max_tokens,
                    temperature=temperature,
                    do_sample=True,
                    top_p=0.9,
                    top_k=50,
                    pad_token_id=tokenizer.pad_token_id,
                    eos_token_id=tokenizer.eos_token_id,
                    repetition_penalty=1.3,
                )

            conversation_ids.append(output)

            response = tokenizer.decode(
                output[:, bot_input_ids.shape[-1]:][0],
                skip_special_tokens=True
            ).strip()

            return response if response else "Je vous écoute, continuez..."

        return infer, model_type, model_name

    except Exception as e:
        print("❌ Erreur : {}".format(e))
        sys.exit(1)


def build_prompt(model_type, model_name, system_prompt, history, user_input):
    return user_input
