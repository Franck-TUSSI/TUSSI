"""
TUSSI - Entraînement via fichier texte passé en argument
==========================================================
Ce script est optimisé pour entraîner TUSSI sur un fichier texte volumineux.
Il découpe automatiquement le texte en chunks, les prépare et lance l'entraînement.

Formats supportés :
  - .txt  : Texte brut (chaque paragraphe = 1 exemple)
  - .json : Liste de textes ou paires question/réponse
  - .csv  : Colonnes 'texte' ou 'question'/'reponse'
  - .pdf  : Extraction automatique du texte (nécessite PyPDF2)

Utilisation :
  python train_from_file.py mon_fichier.txt
  python train_from_file.py dataset.json --format qa   # Paires Q/R
  python train_from_file.py cours.pdf --epochs 5
"""

import os
import sys
import json
import argparse
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).parent.resolve()
DATA_DIR     = PROJECT_ROOT / "data"
TRAINED_DIR  = PROJECT_ROOT / "trained_model"
DATA_DIR.mkdir(exist_ok=True)
TRAINED_DIR.mkdir(exist_ok=True)


def extract_text_from_txt(file_path: Path) -> list[str]:
    """Extrait les textes d'un fichier .txt (un paragraphe = un exemple)."""
    with open(file_path, encoding="utf-8", errors="replace") as f:
        content = f.read()
    # Séparer par paragraphes (double saut de ligne)
    paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]
    # Si pas de paragraphes, séparer par ligne
    if len(paragraphs) <= 1:
        paragraphs = [l.strip() for l in content.split("\n") if l.strip()]
    print(f"📄 TXT : {len(paragraphs)} paragraphes extraits")
    return paragraphs


def extract_text_from_json(file_path: Path, fmt: str = "text") -> list[str]:
    """
    Extrait les textes d'un fichier .json.

    fmt="text" : Le JSON est une liste de textes
    fmt="qa"   : Le JSON est une liste de {"question": ..., "reponse": ...}
    """
    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)

    texts = []
    if fmt == "qa" and isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                q = item.get("question", item.get("q", item.get("input", "")))
                r = item.get("reponse", item.get("response", item.get("output", item.get("r", ""))))
                if q and r:
                    # Format dialogue pour l'entraînement
                    texts.append(f"Question: {q}\nRéponse: {r}")
    elif isinstance(data, list):
        for item in data:
            if isinstance(item, str):
                texts.append(item)
            elif isinstance(item, dict):
                texts.append(json.dumps(item, ensure_ascii=False))
    elif isinstance(data, dict) and "texts" in data:
        texts = data["texts"]

    print(f"📄 JSON ({fmt}) : {len(texts)} exemples extraits")
    return texts


def extract_text_from_csv(file_path: Path) -> list[str]:
    """Extrait les textes d'un fichier .csv."""
    import csv
    texts = []
    with open(file_path, encoding="utf-8", errors="replace") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Chercher les colonnes pertinentes
            keys = list(row.keys())
            text_keys = ["texte", "text", "contenu", "content", "data"]
            qa_q_keys = ["question", "q", "input", "prompt"]
            qa_r_keys = ["reponse", "response", "r", "output", "answer"]

            text_col = next((k for k in keys if k.lower() in text_keys), None)
            q_col = next((k for k in keys if k.lower() in qa_q_keys), None)
            r_col = next((k for k in keys if k.lower() in qa_r_keys), None)

            if text_col:
                texts.append(row[text_col])
            elif q_col and r_col:
                texts.append(f"Question: {row[q_col]}\nRéponse: {row[r_col]}")
            else:
                # Concatener toutes les colonnes
                texts.append(" | ".join(str(v) for v in row.values()))

    print(f"📄 CSV : {len(texts)} lignes extraites")
    return texts


def extract_text_from_pdf(file_path: Path) -> list[str]:
    """Extrait le texte d'un PDF (nécessite PyPDF2 ou pdfplumber)."""
    try:
        import pdfplumber
        texts = []
        with pdfplumber.open(str(file_path)) as pdf:
            for i, page in enumerate(pdf.pages):
                text = page.extract_text()
                if text and text.strip():
                    # Découper en paragraphes
                    paras = [p.strip() for p in text.split("\n\n") if len(p.strip()) > 20]
                    texts.extend(paras)
        print(f"📄 PDF ({len(texts)} pages traitées)")
        return texts
    except ImportError:
        try:
            import PyPDF2
            texts = []
            with open(file_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    text = page.extract_text()
                    if text:
                        paras = [p.strip() for p in text.split("\n\n") if len(p.strip()) > 20]
                        texts.extend(paras)
            return texts
        except ImportError:
            print("❌ Installez pdfplumber ou PyPDF2 : pip install pdfplumber")
            sys.exit(1)


def chunk_texts(texts: list[str], min_length: int = 20, max_length: int = 1000) -> list[str]:
    """
    Filtre et découpe les textes pour l'entraînement.
    - Supprime les textes trop courts
    - Découpe les textes trop longs en sous-chunks
    """
    chunked = []
    for text in texts:
        if len(text) < min_length:
            continue
        if len(text) <= max_length:
            chunked.append(text)
        else:
            # Découper en chunks de max_length caractères
            words = text.split()
            current_chunk = []
            current_len = 0
            for word in words:
                current_chunk.append(word)
                current_len += len(word) + 1
                if current_len >= max_length:
                    chunked.append(" ".join(current_chunk))
                    current_chunk = []
                    current_len = 0
            if current_chunk:
                chunked.append(" ".join(current_chunk))
    return chunked


def preview_data(texts: list[str], n: int = 3):
    """Affiche un aperçu des données extraites."""
    print(f"\n📋 Aperçu ({min(n, len(texts))} exemples sur {len(texts)}) :")
    for i, text in enumerate(texts[:n]):
        preview = text[:150] + "..." if len(text) > 150 else text
        print(f"\n  [{i+1}] {preview}")
    print()


def main():
    parser = argparse.ArgumentParser(description="TUSSI - Entraînement depuis fichier")
    parser.add_argument("file", type=str, help="Chemin du fichier d'entraînement")
    parser.add_argument("--format", type=str, default="auto",
                        choices=["auto", "text", "qa"],
                        help="Format du fichier JSON (auto/text/qa)")
    parser.add_argument("--epochs", type=int, default=3, help="Nombre d'epochs")
    parser.add_argument("--batch", type=int, default=2, help="Taille du batch")
    parser.add_argument("--lr", type=float, default=2e-5, help="Taux d'apprentissage")
    parser.add_argument("--name", type=str, help="Nom du modèle de sortie")
    parser.add_argument("--preview", action="store_true", help="Afficher un aperçu et quitter")
    parser.add_argument("--min-length", type=int, default=20, help="Longueur minimale des textes")
    parser.add_argument("--max-length", type=int, default=1000, help="Longueur maximale des textes")
    args = parser.parse_args()

    # ── Vérifier le fichier ─────────────────────────────────────────────────
    file_path = Path(args.file)
    if not file_path.exists():
        print(f"❌ Fichier introuvable : {file_path}")
        sys.exit(1)

    print(f"\n🔵 TUSSI - Entraînement depuis fichier")
    print(f"   Fichier : {file_path} ({file_path.stat().st_size / 1024:.1f} Ko)\n")

    # ── Extraction selon le format ───────────────────────────────────────────
    ext = file_path.suffix.lower()
    if ext == ".txt":
        texts = extract_text_from_txt(file_path)
    elif ext == ".json":
        fmt = args.format if args.format != "auto" else "text"
        texts = extract_text_from_json(file_path, fmt)
    elif ext == ".csv":
        texts = extract_text_from_csv(file_path)
    elif ext == ".pdf":
        texts = extract_text_from_pdf(file_path)
    else:
        print(f"❌ Format non supporté : {ext}")
        print("   Formats acceptés : .txt .json .csv .pdf")
        sys.exit(1)

    # ── Nettoyage et découpage ───────────────────────────────────────────────
    texts = chunk_texts(texts, min_length=args.min_length, max_length=args.max_length)
    print(f"✅ {len(texts)} exemples après nettoyage\n")

    if args.preview:
        preview_data(texts)
        return

    preview_data(texts)

    # ── Sauvegarder les données préparées ────────────────────────────────────
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    prep_file = DATA_DIR / f"prepared_{ts}.json"
    with open(prep_file, "w", encoding="utf-8") as f:
        json.dump({"texts": texts, "source": str(file_path), "count": len(texts)}, f,
                  indent=2, ensure_ascii=False)
    print(f"💾 Données préparées sauvegardées : {prep_file}\n")

    # ── Lancer l'entraînement ────────────────────────────────────────────────
    # Importer le module d'entraînement
    sys.path.insert(0, str(PROJECT_ROOT))
    from train_text import train
    train(
        texts=texts,
        epochs=args.epochs,
        batch_size=args.batch,
        learning_rate=args.lr,
        output_name=args.name or f"TUSSI_{file_path.stem}_{ts}",
    )


if __name__ == "__main__":
    main()
