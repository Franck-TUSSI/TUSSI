"""
TUSSI - Entraînement et génération d'images
=============================================
Ce script entraîne TUSSI sur des paires image/texte pour lui permettre :
  1. De comprendre des images (vision)
  2. De générer des images (génération)

Approches utilisées :
  - Vision  : CLIP ou BLIP-2 pour la compréhension d'images
  - Génération : Stable Diffusion (via diffusers) pour créer des images

Utilisation :
  python train_images.py --mode vision --images ./data/images --captions ./data/captions.json
  python train_images.py --mode generate --prompt "Un coucher de soleil sur Paris"
  python train_images.py --mode finetune --dataset ./data/my_images/
"""

import os
import sys
import json
import argparse
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).parent.resolve()
MODELS_DIR = PROJECT_ROOT / "models"
TRAINED_DIR = PROJECT_ROOT / "trained_model"
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "data" / "generated_images"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ─── Module de génération d'images ────────────────────────────────────────────
def generate_image(prompt: str, negative_prompt: str = "", steps: int = 30,
                   guidance: float = 7.5, output_name: str = None):
    """
    Génère une image depuis un prompt texte avec Stable Diffusion.

    Args:
        prompt          : Description de l'image à générer
        negative_prompt : Ce qu'on ne veut PAS dans l'image
        steps           : Nombre d'étapes de débruitage (plus = meilleure qualité)
        guidance        : Force du guidage par le prompt (7-12 recommandé)
        output_name     : Nom du fichier de sortie
    """
    try:
        from diffusers import StableDiffusionPipeline, DPMSolverMultistepScheduler
        import torch
    except ImportError:
        print("❌ Installez diffusers : pip install diffusers accelerate")
        sys.exit(1)

    print(f"🎨 Génération d'image...")
    print(f"   Prompt   : {prompt}")
    print(f"   Étapes   : {steps}")

    # Choisir le device
    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.float16 if device == "cuda" else torch.float32

    # Charger le pipeline de génération
    sd_model_id = "runwayml/stable-diffusion-v1-5"
    pipe = StableDiffusionPipeline.from_pretrained(
        sd_model_id,
        torch_dtype=dtype,
        cache_dir=str(MODELS_DIR / "stable_diffusion"),
    )
    pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config)
    pipe = pipe.to(device)

    # Générer l'image
    image = pipe(
        prompt=prompt,
        negative_prompt=negative_prompt or "flou, basse qualité, déformé",
        num_inference_steps=steps,
        guidance_scale=guidance,
    ).images[0]

    # Sauvegarder
    if output_name is None:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_name = f"tussi_gen_{ts}.png"
    output_path = OUTPUT_DIR / output_name
    image.save(str(output_path))
    print(f"\n✅ Image générée : {output_path}")
    return output_path


# ─── Module de compréhension d'images (vision) ────────────────────────────────
def load_vision_model():
    """Charge le modèle BLIP-2 pour la compréhension d'images."""
    try:
        from transformers import Blip2Processor, Blip2ForConditionalGeneration
        import torch
    except ImportError:
        print("❌ Installez transformers : pip install transformers")
        sys.exit(1)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.float16 if device == "cuda" else torch.float32

    print("🔵 Chargement du modèle de vision BLIP-2...")
    model_id = "Salesforce/blip2-opt-2.7b"
    processor = Blip2Processor.from_pretrained(
        model_id,
        cache_dir=str(MODELS_DIR / "blip2")
    )
    model = Blip2ForConditionalGeneration.from_pretrained(
        model_id,
        torch_dtype=dtype,
        cache_dir=str(MODELS_DIR / "blip2")
    ).to(device)
    print("✅ Modèle de vision chargé !\n")
    return model, processor, device


def describe_image(image_path: str) -> str:
    """
    Génère une description textuelle d'une image.

    Args:
        image_path : Chemin vers l'image
    Returns:
        Description textuelle de l'image
    """
    try:
        from PIL import Image
        import torch
    except ImportError:
        print("❌ Installez Pillow : pip install Pillow")
        sys.exit(1)

    model, processor, device = load_vision_model()

    image = Image.open(image_path).convert("RGB")
    inputs = processor(images=image, return_tensors="pt").to(device)

    with torch.no_grad():
        generated_ids = model.generate(**inputs, max_new_tokens=100)
    description = processor.batch_decode(generated_ids, skip_special_tokens=True)[0].strip()
    return description


# ─── Fine-tuning sur dataset images/légendes ──────────────────────────────────
def finetune_on_images(images_dir: str, captions_file: str = None,
                       epochs: int = 3, batch_size: int = 2):
    """
    Fine-tune le modèle de vision sur un dataset personnalisé.

    Args:
        images_dir   : Dossier contenant les images (.jpg, .png)
        captions_file: Fichier JSON {nom_image: légende} (optionnel)
        epochs       : Nombre d'epochs
        batch_size   : Taille du lot
    """
    from torch.utils.data import Dataset, DataLoader
    from PIL import Image
    import torch

    images_path = Path(images_dir)
    image_files = list(images_path.glob("*.jpg")) + list(images_path.glob("*.png"))

    if not image_files:
        print(f"❌ Aucune image trouvée dans : {images_dir}")
        sys.exit(1)

    print(f"📸 {len(image_files)} images trouvées")

    # Charger les légendes si disponibles
    captions = {}
    if captions_file and Path(captions_file).exists():
        with open(captions_file, encoding="utf-8") as f:
            captions = json.load(f)
    elif captions_file is None:
        # Générer automatiquement les légendes avec BLIP-2
        print("🤖 Génération automatique des légendes...")
        model, processor, device = load_vision_model()
        for img_file in image_files:
            cap = describe_image(str(img_file))
            captions[img_file.name] = cap
            print(f"  {img_file.name}: {cap[:60]}...")

    # Classe Dataset personnalisée
    class ImageCaptionDataset(Dataset):
        def __init__(self, image_files, captions, processor):
            self.image_files = image_files
            self.captions = captions
            self.processor = processor

        def __len__(self):
            return len(self.image_files)

        def __getitem__(self, idx):
            img_file = self.image_files[idx]
            image = Image.open(img_file).convert("RGB")
            caption = self.captions.get(img_file.name, "")
            inputs = self.processor(
                images=image,
                text=caption,
                return_tensors="pt",
                padding=True,
                truncation=True
            )
            return {k: v.squeeze(0) for k, v in inputs.items()}

    model, processor, device = load_vision_model()
    dataset = ImageCaptionDataset(image_files, captions, processor)
    dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=True)

    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-5)

    print(f"\n🚀 Début du fine-tuning ({epochs} epochs)...\n")
    model.train()
    for epoch in range(epochs):
        total_loss = 0
        for batch_idx, batch in enumerate(dataloader):
            batch = {k: v.to(device) for k, v in batch.items()}
            outputs = model(**batch, labels=batch.get("input_ids"))
            loss = outputs.loss
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total_loss += loss.item()

        avg_loss = total_loss / len(dataloader)
        print(f"  Epoch {epoch + 1}/{epochs} → Loss: {avg_loss:.4f}")

    # Sauvegarder
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = TRAINED_DIR / f"TUSSI_vision_{ts}"
    model.save_pretrained(str(output_dir))
    processor.save_pretrained(str(output_dir))
    print(f"\n✅ Modèle vision fine-tuné sauvegardé : {output_dir}")


# ─── Point d'entrée ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="TUSSI - Entraînement et génération d'images")
    parser.add_argument("--mode", type=str, required=True,
                        choices=["generate", "describe", "finetune"],
                        help="Mode : generate/describe/finetune")
    # Mode génération
    parser.add_argument("--prompt", type=str, help="Prompt pour la génération d'image")
    parser.add_argument("--negative", type=str, default="", help="Prompt négatif")
    parser.add_argument("--steps", type=int, default=30, help="Étapes de génération")
    parser.add_argument("--output", type=str, help="Nom du fichier de sortie")
    # Mode description
    parser.add_argument("--image", type=str, help="Chemin de l'image à décrire")
    # Mode fine-tuning
    parser.add_argument("--images", type=str, help="Dossier d'images pour le fine-tuning")
    parser.add_argument("--captions", type=str, help="Fichier JSON de légendes")
    parser.add_argument("--epochs", type=int, default=3, help="Nombre d'epochs")
    parser.add_argument("--batch", type=int, default=2, help="Taille du batch")
    args = parser.parse_args()

    if args.mode == "generate":
        if not args.prompt:
            print("❌ --prompt requis pour la génération")
            sys.exit(1)
        generate_image(args.prompt, args.negative, args.steps, output_name=args.output)

    elif args.mode == "describe":
        if not args.image:
            print("❌ --image requis pour la description")
            sys.exit(1)
        desc = describe_image(args.image)
        print(f"\n🖼️  Description : {desc}")

    elif args.mode == "finetune":
        if not args.images:
            print("❌ --images requis pour le fine-tuning")
            sys.exit(1)
        finetune_on_images(args.images, args.captions, args.epochs, args.batch)
