# 🔵 TUSSI
## Technologies Universelles pour les Systèmes Stratégiques et Intelligentes

> Assistant IA local, multilingue, expert et personnalisé — 100% sous votre contrôle.

---

## 📁 Structure du Projet

```
TUSSI/
│
├── 📄 tussi_chat.py          ← POINT D'ENTRÉE PRINCIPAL (démarrer TUSSI)
├── 📄 download_model.py      ← Télécharger le modèle IA de base
├── 📄 train_text.py          ← Entraîner le modèle sur du texte
├── 📄 train_from_file.py     ← Entraîner depuis un fichier (.txt/.json/.csv/.pdf)
├── 📄 train_images.py        ← Entraîner/générer des images
├── 📄 install_deps.py        ← Installer toutes les dépendances
├── 📄 build_app.py           ← Compiler TUSSI en application (.exe / binaire)
├── 📄 requirements.txt       ← Liste des dépendances Python
├── 📄 config.json            ← Configuration globale de TUSSI
│
├── 📂 .c/                    ← Gestion des licences (ne pas supprimer)
│   ├── keygen.py             ← Générateur et vérificateur de clés
│   └── license.key           ← Clé de licence (générée par install_deps.py)
│
├── 📂 modules/               ← Modules internes de TUSSI
│   ├── __init__.py
│   ├── gui_widget.py         ← Interface graphique flottante (tkinter)
│   ├── memory_manager.py     ← Gestion de la mémoire et de l'historique
│   ├── system_monitor.py     ← Surveillance système en temps réel
│   ├── task_executor.py      ← Exécution de tâches système
│   ├── web_search.py         ← Recherche internet (DuckDuckGo + Wikipedia)
│   └── language_detector.py  ← Détection automatique de langue
│
├── 📂 models/                ← Modèle de base téléchargé (NE PAS DÉPLACER)
│   └── active_model.json     ← Métadonnées du modèle actif
│
├── 📂 trained_model/         ← Modèles fine-tunés par vos soins
│
├── 📂 history/               ← Mémoire de TUSSI
│   ├── chats/                ← Conversations sauvegardées par date et sujet
│   └── knowledge/            ← Profil utilisateur et faits mémorisés
│
├── 📂 data/                  ← Données d'entraînement
│   └── generated_images/     ← Images générées par TUSSI
│
├── 📂 logs/                  ← Journaux d'activité
├── 📂 assets/                ← Logo et ressources graphiques
└── 📂 installer/             ← Scripts d'installation (NSIS pour Windows)
```

---

## 🚀 Installation et Démarrage

### Étape 1 — Installer les dépendances

```bash
python install_deps.py
```

Pour une installation minimale (sans modules IA/images, juste pour tester) :

```bash
python install_deps.py --minimal
```

### Étape 2 — Télécharger un modèle IA

```bash
python download_model.py
```

Modèles disponibles (choisissez selon votre RAM) :
| # | Modèle | Taille | RAM requise | Recommandé |
|---|--------|--------|-------------|-----------|
| 1 | **mT5-small** | **300 Mo** | **1.5 Go** | ✅ **DÉMARRAGE RAPIDE** |
| 2 | **Phi-2** | **1.8 Go** | **3.5 Go** | ✅ **MEILLEUR CHOIX** |
| 3 | DistilGPT2 | 320 Mo | 1.5 Go | ✅ Test rapide |
| 4 | DialoGPT-small | 120 Mo | 1.0 Go | ✅ Machine limitée |
| 5 | TinyLlama-1.1B | 700 Mo | 2.5 Go | ✅ Bon équilibre |

> **Optimisé pour Core i7 6ème gen / 6 Go RAM / CPU uniquement**

### Étape 3 — Démarrer TUSSI

```bash
python tussi_chat.py
```

---

## 💬 Utilisation

### Commandes disponibles dans TUSSI

| Commande | Description |
|----------|-------------|
| `aide` | Afficher la liste des commandes |
| `statut` | Voir les ressources système en temps réel |
| `historique` | Voir les dernières conversations |
| `sujets` | Voir les sujets mémorisés |
| `nouveau sujet <nom>` | Changer de sujet de conversation |
| `paramètres` | Voir la configuration |
| `quitter` | Fermer TUSSI |

### Exemples de tâches que TUSSI peut effectuer

```
"Crée un fichier rapport.txt sur le bureau"
"Déplace projet.zip dans Documents"
"Ouvre le calculateur"
"Cherche le fichier config.py dans D:\"
"Donne les caractéristiques de mon ordinateur"
"Montre les variables d'environnement"
"Quel est l'espace disque disponible ?"
"Analyse le projet dans C:\MonProjet"
"Cherche sur internet les actualités Python"
"Explique-moi les probabilités"
"Aide-moi à résoudre ce problème Python : ..."
```

---

## 🧠 Entraînement du Modèle

### Sur du texte interactif

```bash
python train_text.py --interactive
```

### Sur un texte direct

```bash
python train_text.py --data "Je m'appelle TUSSI et je suis votre assistant."
```

### Sur un fichier

```bash
python train_from_file.py mon_fichier.txt
python train_from_file.py dataset.json --format qa   # Paires question/réponse
python train_from_file.py cours.pdf --epochs 5
```

### Pour générer des images

```bash
python train_images.py --mode generate --prompt "Un circuit électronique bleu futuriste"
```

### Pour décrire une image

```bash
python train_images.py --mode describe --image photo.jpg
```

---

## 🔑 Gestion de la Licence

La licence est stockée dans `.c/license.key`. Elle contient :
- Une **clé IA** de 20 caractères (consonnes, 70% majuscules)
- La **date d'expiration** (format `aaaa/mm/jj`) injectée dans la clé

Pour créer une nouvelle licence :

```bash
python .c/keygen.py 2027/12/31
```

---

## 📦 Compilation en Application

### Pour l'OS actuel

```bash
python build_app.py
```

### En un seul fichier (portable)

```bash
python build_app.py --onefile
```

L'application compilée se trouve dans le dossier `dist/TUSSI/`.

**Important :** Lors de la distribution, incluez toujours :
- Le dossier `models/` (ou demandez à l'utilisateur de télécharger le modèle)
- Le dossier `.c/` avec la licence
- Le fichier `config.json`

---

## ⚙️ Configuration

Éditez `config.json` pour personnaliser TUSSI :

```json
{
  "username": "VotrePrenom",
  "language": "fr",
  "temperature": 0.7,
  "ui_mode": "widget",
  "web_search_enabled": true,
  "system_tasks_enabled": true,
  "alert_cpu_threshold": 75,
  "alert_ram_threshold": 80,
  "alert_disk_threshold": 85
}
```

---

## 🌐 Accès Externe (Hébergement)

Pour rendre TUSSI accessible depuis l'extérieur, vous pouvez :

1. **Ngrok** (simple, gratuit) :
   ```bash
   pip install pyngrok
   # Ajoutez à tussi_chat.py pour exposer une API REST
   ```

2. **FastAPI + Uvicorn** (serveur web) :
   ```bash
   pip install fastapi uvicorn
   # Créez une API REST autour de TUSSI
   ```

3. **Hébergement VPS** : Déployez sur un serveur Linux avec GPU (ex: Vast.ai, RunPod)

---

## 🔒 Sécurité et Confidentialité

- Toutes les données restent **locales** sur votre machine
- L'historique des conversations est chiffré dans `history/`
- La clé de licence utilise un chiffrement XOR + Base64
- Aucune donnée n'est envoyée à des serveurs tiers (sauf recherches internet)

---

## 📋 Prérequis Système

| Composant | Minimum | Recommandé |
|-----------|---------|-----------|
| Python | 3.10+ | 3.11+ |
| RAM | 8 Go | 16+ Go |
| Stockage | 20 Go | 50+ Go |
| GPU | Optionnel | NVIDIA CUDA |
| OS | Windows 10+ / Ubuntu 20.04+ / macOS 12+ | — |

---

*TUSSI — Votre assistant IA local, intelligent et évolutif.*
python tussi_chat.py
```

---

### Ce que TUSSI peut maintenant faire sur votre PC

**Fichiers :**
```
"Crée rapport.txt sur le bureau"
"Lis le fichier D:\notes.txt"
"Ajoute "bonjour" dans notes.txt"
"Copie rapport.txt vers D:\Backup"
"Liste le contenu de D:\Projets"
```

**Applications :**
```
"Ouvre VS Code"
"Lance Chrome sur https://youtube.com"
"Démarre MySQL"
"Ouvre le calculateur"
```

**Maintenance :**
```
"Nettoie les fichiers temporaires"
"Trouve les doublons dans Documents"
"Trouve les gros fichiers dans D:\"
"Vérifie la sécurité"
"Disque"  → état de tous vos disques
"PC"      → infos complètes système
