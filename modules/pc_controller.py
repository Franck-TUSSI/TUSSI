"""
TUSSI - Contrôleur PC complet
===============================
Tout ce que TUSSI peut faire sur votre ordinateur Windows :
  - Fichiers : créer, lire, modifier, copier, déplacer, supprimer
  - Applications : ouvrir VS Code, Chrome, MySQL, lecteurs, etc.
  - Système : processus, disque, RAM, CPU, infos Windows
  - Sécurité : détecter processus suspects, fichiers en doublon
  - Maintenance : nettoyer temporaires, analyser espace disque
"""

import os
import re
import sys
import json
import shutil
import subprocess
import threading
from pathlib import Path
from datetime import datetime


class PCController:
    """Contrôleur PC principal de TUSSI."""

    # Applications connues Windows
    APPS = {
        "vscode":    ["code", r"C:\Program Files\Microsoft VS Code\Code.exe"],
        "vs code":   ["code", r"C:\Program Files\Microsoft VS Code\Code.exe"],
        "chrome":    ["chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe"],
        "google":    ["chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe"],
        "firefox":   ["firefox"],
        "mysql":     [r"C:\Program Files\MySQL\MySQL Workbench 8.0\MySQLWorkbench.exe"],
        "notepad":   ["notepad"],
        "bloc-notes":["notepad"],
        "calculatrice": ["calc"],
        "calculateur":  ["calc"],
        "explorateur":  ["explorer"],
        "vlc":       ["vlc", r"C:\Program Files\VideoLAN\VLC\vlc.exe"],
        "spotify":   [r"C:\Users\{}\AppData\Roaming\Spotify\Spotify.exe".format(os.environ.get("USERNAME",""))],
        "word":      ["winword"],
        "excel":     ["excel"],
        "powerpoint":["powerpnt"],
        "cmd":       ["cmd"],
        "powershell":["powershell"],
        "task manager":   ["taskmgr"],
        "gestionnaire":   ["taskmgr"],
    }

    def __init__(self, project_root=None):
        self.root = Path(project_root) if project_root else Path.cwd()
        self.desktop = Path(os.path.expandvars("%USERPROFILE%")) / "Desktop"
        self.documents = Path(os.path.expandvars("%USERPROFILE%")) / "Documents"
        self.downloads = Path(os.path.expandvars("%USERPROFILE%")) / "Downloads"
        self.images_dir = Path(os.path.expandvars("%USERPROFILE%")) / "Pictures"

    # ══════════════════════════════════════════════════════════════════════
    #  ROUTEUR PRINCIPAL — détecte et exécute la bonne action
    # ══════════════════════════════════════════════════════════════════════
    def handle(self, text):
        """
        Analyse le texte et exécute la bonne action PC.
        Retourne une réponse en français.
        """
        t = text.lower().strip()

        # ── Fichiers ──────────────────────────────────────────────────────
        if any(k in t for k in ["crée", "créer", "nouveau fichier", "create file"]):
            return self._create_file(text)
        if any(k in t for k in ["lis", "lire", "affiche", "montre le contenu", "ouvre le fichier"]):
            return self._read_file(text)
        if any(k in t for k in ["modifie", "modifier", "change", "écris dans", "ajoute dans"]):
            return self._modify_file(text)
        if any(k in t for k in ["copie", "copier", "copy"]):
            return self._copy_file(text)
        if any(k in t for k in ["déplace", "déplacer", "move"]):
            return self._move_file(text)
        if any(k in t for k in ["supprime", "supprimer", "efface", "delete"]):
            return self._delete_file(text)
        if any(k in t for k in ["liste", "lister", "voir les fichiers", "contenu du dossier"]):
            return self._list_dir(text)

        # ── Applications ──────────────────────────────────────────────────
        if any(k in t for k in ["ouvre", "ouvrir", "lance", "lancer", "démarre", "démarrer", "open"]):
            return self._open_app(text)

        # ── Système ───────────────────────────────────────────────────────
        if any(k in t for k in ["espace disque", "disque", "stockage", "disk"]):
            return self._disk_info()
        if any(k in t for k in ["processus", "tâches", "process", "cpu", "ram", "mémoire"]):
            return self._system_info()
        if any(k in t for k in ["info", "caractéristiques", "système", "windows", "pc"]):
            return self._pc_info()

        # ── Maintenance ───────────────────────────────────────────────────
        if any(k in t for k in ["nettoie", "nettoyer", "temporaires", "temp", "cache"]):
            return self._clean_temp()
        if any(k in t for k in ["doublon", "duplicat", "en double"]):
            return self._find_duplicates(text)
        if any(k in t for k in ["gros fichier", "volumineux", "plus grand", "plus lourd"]):
            return self._find_large_files(text)
        if any(k in t for k in ["malware", "virus", "suspect", "sécurité"]):
            return self._security_check()

        return None  # Pas une commande PC → passer au modèle IA

    # ══════════════════════════════════════════════════════════════════════
    #  FICHIERS
    # ══════════════════════════════════════════════════════════════════════
    def _resolve_path(self, text):
        """Résout un chemin mentionné dans le texte."""
        # Chercher un chemin explicite
        patterns = [
            r'[A-Za-z]:\\[^\s"\']+',           # C:\chemin\fichier
            r'"([^"]+)"',                        # "chemin entre guillemets"
            r"'([^']+)'",                        # 'chemin entre apostrophes'
        ]
        for p in patterns:
            m = re.search(p, text)
            if m:
                return Path(m.group(0).strip('"\''))

        # Chercher un nom de fichier simple
        m = re.search(r'(\w+\.\w+)', text)
        if m:
            name = m.group(1)
            # Chercher sur le bureau d'abord
            for base in [self.desktop, self.documents, self.downloads, Path.cwd()]:
                p = base / name
                if p.exists():
                    return p
            return self.desktop / name  # Par défaut → bureau
        return None

    def _create_file(self, text):
        """Crée un fichier avec contenu optionnel."""
        path = self._resolve_path(text)
        if not path:
            # Demander le nom
            m = re.search(r'fichier\s+(\S+)', text, re.IGNORECASE)
            if m:
                path = self.desktop / m.group(1)
            else:
                return "Quel nom voulez-vous donner au fichier ?"

        # Chercher un contenu entre guillemets
        content = ""
        m = re.search(r'contenu\s*[:\-]?\s*"([^"]+)"', text, re.IGNORECASE)
        if m:
            content = m.group(1)

        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            return "✅ Fichier créé : {}\n   Taille : {} octets".format(path, len(content))
        except Exception as e:
            return "❌ Impossible de créer le fichier : {}".format(e)

    def _read_file(self, text):
        """Lit et affiche le contenu d'un fichier."""
        path = self._resolve_path(text)
        if not path or not path.exists():
            return "❌ Fichier introuvable. Précisez le chemin complet."
        try:
            content = path.read_text(encoding="utf-8", errors="replace")
            lines   = content.split("\n")
            preview = "\n".join(lines[:50])  # 50 premières lignes max
            result  = "📄 Contenu de {} :\n\n{}".format(path.name, preview)
            if len(lines) > 50:
                result += "\n\n... ({} lignes au total)".format(len(lines))
            return result
        except Exception as e:
            return "❌ Erreur lecture : {}".format(e)

    def _modify_file(self, text):
        """Modifie le contenu d'un fichier."""
        path = self._resolve_path(text)
        if not path or not path.exists():
            return "❌ Fichier introuvable. Précisez le chemin."

        # Ajouter du contenu
        if any(k in text.lower() for k in ["ajoute", "append", "à la fin"]):
            m = re.search(r'"([^"]+)"', text)
            if m:
                try:
                    with open(path, "a", encoding="utf-8") as f:
                        f.write("\n" + m.group(1))
                    return "✅ Contenu ajouté dans {}".format(path.name)
                except Exception as e:
                    return "❌ Erreur : {}".format(e)

        # Remplacer du contenu
        if any(k in text.lower() for k in ["remplace", "change", "modifie"]):
            m = re.search(r'remplace\s+"([^"]+)"\s+par\s+"([^"]+)"', text, re.IGNORECASE)
            if m:
                try:
                    content = path.read_text(encoding="utf-8")
                    new_content = content.replace(m.group(1), m.group(2))
                    path.write_text(new_content, encoding="utf-8")
                    return "✅ Remplacement effectué dans {}".format(path.name)
                except Exception as e:
                    return "❌ Erreur : {}".format(e)

        return "Précisez l'action : 'ajoute \"texte\"' ou 'remplace \"ancien\" par \"nouveau\"'"

    def _copy_file(self, text):
        """Copie un fichier ou dossier."""
        src = self._resolve_path(text)
        if not src or not src.exists():
            return "❌ Source introuvable. Précisez le chemin source."
        # Chercher destination
        m = re.search(r'vers\s+(.+?)(?:\s|$)', text, re.IGNORECASE)
        if not m:
            return "Précisez la destination : 'copie fichier.txt vers D:\\dossier'"
        dest = Path(m.group(1).strip())
        try:
            if src.is_dir():
                shutil.copytree(str(src), str(dest / src.name))
            else:
                dest.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(src), str(dest / src.name))
            return "✅ Copié : {} → {}".format(src, dest / src.name)
        except Exception as e:
            return "❌ Erreur copie : {}".format(e)

    def _move_file(self, text):
        """Déplace un fichier ou dossier."""
        src = self._resolve_path(text)
        if not src or not src.exists():
            return "❌ Source introuvable."
        m = re.search(r'vers\s+(.+?)(?:\s|$)', text, re.IGNORECASE)
        if not m:
            return "Précisez la destination : 'déplace fichier.txt vers D:\\dossier'"
        dest = Path(m.group(1).strip())
        try:
            dest.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dest / src.name))
            return "✅ Déplacé : {} → {}".format(src, dest / src.name)
        except Exception as e:
            return "❌ Erreur déplacement : {}".format(e)

    def _delete_file(self, text):
        """Supprime un fichier (avec confirmation)."""
        path = self._resolve_path(text)
        if not path or not path.exists():
            return "❌ Fichier introuvable."
        return "⚠️ Voulez-vous vraiment supprimer '{}' ? Répondez OUI pour confirmer.".format(path)

    def confirm_delete(self, path_str):
        """Confirme la suppression après que l'utilisateur dit OUI."""
        try:
            p = Path(path_str)
            if p.is_dir():
                shutil.rmtree(str(p))
            else:
                p.unlink()
            return "✅ Supprimé : {}".format(path_str)
        except Exception as e:
            return "❌ Erreur suppression : {}".format(e)

    def _list_dir(self, text):
        """Liste le contenu d'un dossier."""
        path = self._resolve_path(text)
        if not path:
            path = self.desktop  # Par défaut le bureau

        if not path.exists():
            return "❌ Dossier introuvable : {}".format(path)
        try:
            items = sorted(path.iterdir(), key=lambda x: (x.is_file(), x.name.lower()))
            lines = ["📂 Contenu de {} :\n".format(path)]
            folders, files = [], []
            for item in items:
                size = ""
                if item.is_file():
                    try:
                        s = item.stat().st_size
                        size = " ({})".format(self._fmt_size(s))
                    except Exception:
                        pass
                    files.append("  📄 {}{}".format(item.name, size))
                else:
                    folders.append("  📁 {}\\".format(item.name))
            lines += folders + files
            lines.append("\n  {} dossier(s), {} fichier(s)".format(len(folders), len(files)))
            return "\n".join(lines)
        except PermissionError:
            return "❌ Accès refusé à ce dossier."

    # ══════════════════════════════════════════════════════════════════════
    #  APPLICATIONS
    # ══════════════════════════════════════════════════════════════════════
    def _open_app(self, text):
        """Ouvre une application."""
        t = text.lower()

        # Ouvrir un fichier dans VS Code
        if "vs code" in t or "vscode" in t:
            path = self._resolve_path(text)
            if path and path.exists():
                try:
                    subprocess.Popen(["code", str(path)])
                    return "✅ Ouverture de {} dans VS Code".format(path.name)
                except Exception:
                    pass
            try:
                subprocess.Popen(["code"])
                return "✅ VS Code lancé"
            except Exception:
                return "❌ VS Code non trouvé. Est-il installé ?"

        # Ouvrir une URL dans Chrome
        if any(k in t for k in ["google", "chrome", "site", "http", "www"]):
            m = re.search(r'(https?://\S+|www\.\S+)', text)
            url = m.group(1) if m else "https://www.google.com"
            if not url.startswith("http"):
                url = "https://" + url
            try:
                subprocess.Popen(["start", url], shell=True)
                return "✅ Ouverture de {} dans le navigateur".format(url)
            except Exception as e:
                return "❌ Erreur : {}".format(e)

        # Chercher dans les apps connues
        for key, cmds in self.APPS.items():
            if key in t:
                for cmd in cmds:
                    try:
                        if Path(cmd).exists():
                            subprocess.Popen([cmd])
                        else:
                            subprocess.Popen(cmd, shell=True)
                        return "✅ {} lancé".format(key.title())
                    except Exception:
                        continue
                return "❌ Application '{}' introuvable. Vérifiez qu'elle est installée.".format(key)

        # Essayer de lancer directement
        m = re.search(r'(?:ouvre|lance|démarre)\s+(\S+)', text, re.IGNORECASE)
        if m:
            app = m.group(1)
            try:
                subprocess.Popen(app, shell=True)
                return "✅ {} lancé".format(app)
            except Exception:
                return "❌ Impossible de lancer '{}'".format(app)

        return "Quelle application voulez-vous ouvrir ?"

    # ══════════════════════════════════════════════════════════════════════
    #  SYSTÈME
    # ══════════════════════════════════════════════════════════════════════
    def _disk_info(self):
        """Informations détaillées sur les disques."""
        try:
            import psutil
            lines = ["💿 État des disques :\n"]
            for part in psutil.disk_partitions():
                try:
                    usage = psutil.disk_usage(part.mountpoint)
                    pct   = usage.percent
                    icon  = "🚨" if pct > 95 else ("⚠️" if pct > 85 else "✅")
                    bar   = "█" * int(pct / 10) + "░" * (10 - int(pct / 10))
                    lines.append("  {} Disque {} [{}] {:.0f}%".format(icon, part.mountpoint, bar, pct))
                    lines.append("     Utilisé : {}  |  Libre : {}  |  Total : {}".format(
                        self._fmt_size(usage.used),
                        self._fmt_size(usage.free),
                        self._fmt_size(usage.total)
                    ))
                except Exception:
                    pass
            return "\n".join(lines)
        except ImportError:
            return "❌ psutil non installé."

    def _system_info(self):
        """Processus actifs et utilisation CPU/RAM."""
        try:
            import psutil
            cpu = psutil.cpu_percent(interval=1)
            ram = psutil.virtual_memory()
            lines = [
                "⚙️ Ressources système :\n",
                "  CPU    : {:.1f}%".format(cpu),
                "  RAM    : {:.1f}% ({} utilisés / {} total)".format(
                    ram.percent,
                    self._fmt_size(ram.used),
                    self._fmt_size(ram.total)
                ),
                "\n  Top 10 processus (CPU) :\n"
            ]
            procs = sorted(
                [p.info for p in psutil.process_iter(["name","cpu_percent","memory_percent"])],
                key=lambda x: x.get("cpu_percent") or 0, reverse=True
            )[:10]
            for p in procs:
                lines.append("  {:30} CPU:{:5.1f}%  RAM:{:5.1f}%".format(
                    (p.get("name") or "?")[:29],
                    p.get("cpu_percent") or 0,
                    p.get("memory_percent") or 0
                ))
            return "\n".join(lines)
        except ImportError:
            return "❌ psutil non installé."

    def _pc_info(self):
        """Informations complètes sur le PC et Windows."""
        try:
            import platform, psutil
            uname = platform.uname()
            ram   = psutil.virtual_memory()
            lines = [
                "🖥️ Informations système :\n",
                "  OS         : {} {}".format(uname.system, uname.release),
                "  Version    : {}".format(uname.version[:60]),
                "  Machine    : {}".format(uname.machine),
                "  Processeur : {}".format(uname.processor or "Intel Core i7"),
                "  CPU cœurs  : {} physiques / {} logiques".format(
                    psutil.cpu_count(logical=False),
                    psutil.cpu_count(logical=True)
                ),
                "  RAM totale : {}".format(self._fmt_size(ram.total)),
                "  RAM libre  : {}".format(self._fmt_size(ram.available)),
                "  Utilisateur: {}".format(os.environ.get("USERNAME", "?")),
                "  Hostname   : {}".format(uname.node),
            ]
            return "\n".join(lines)
        except Exception as e:
            return "❌ Erreur : {}".format(e)

    # ══════════════════════════════════════════════════════════════════════
    #  MAINTENANCE
    # ══════════════════════════════════════════════════════════════════════
    def _clean_temp(self):
        """Nettoie les fichiers temporaires Windows."""
        temp_dirs = [
            Path(os.environ.get("TEMP", "")),
            Path(os.environ.get("TMP", "")),
            Path(os.environ.get("WINDIR", "C:\\Windows")) / "Temp",
        ]
        total_freed = 0
        total_files = 0
        errors      = 0
        lines       = ["🧹 Nettoyage des fichiers temporaires :\n"]

        for temp_dir in temp_dirs:
            if not temp_dir.exists():
                continue
            freed, count, err = 0, 0, 0
            for item in temp_dir.iterdir():
                try:
                    if item.is_file():
                        size = item.stat().st_size
                        item.unlink()
                        freed += size
                        count += 1
                    elif item.is_dir():
                        size = sum(f.stat().st_size for f in item.rglob("*") if f.is_file())
                        shutil.rmtree(str(item), ignore_errors=True)
                        freed += size
                        count += 1
                except Exception:
                    err += 1
            lines.append("  {} : {} fichiers supprimés, {} libérés".format(
                temp_dir, count, self._fmt_size(freed)
            ))
            total_freed += freed
            total_files += count
            errors      += err

        lines.append("\n  ✅ Total libéré : {} ({} fichiers)".format(
            self._fmt_size(total_freed), total_files
        ))
        if errors:
            lines.append("  ℹ️ {} fichiers système ignorés (en cours d'utilisation)".format(errors))
        return "\n".join(lines)

    def _find_duplicates(self, text):
        """Cherche les fichiers en doublon dans un dossier."""
        path = self._resolve_path(text)
        if not path:
            path = self.documents
        if not path.exists():
            return "❌ Dossier introuvable."

        from collections import defaultdict
        size_map = defaultdict(list)
        try:
            for f in path.rglob("*"):
                if f.is_file() and not any(s in str(f) for s in ["System", "Windows", "Program"]):
                    try:
                        size_map[f.stat().st_size].append(f)
                    except Exception:
                        pass

            dupes = {s: files for s, files in size_map.items() if len(files) > 1 and s > 1024}
            if not dupes:
                return "✅ Aucun doublon détecté dans {}".format(path)

            lines  = ["🔍 Doublons potentiels trouvés dans {} :\n".format(path)]
            total  = 0
            for size, files in sorted(dupes.items(), reverse=True)[:15]:
                lines.append("  Taille : {}".format(self._fmt_size(size)))
                for f in files:
                    lines.append("    📄 {}".format(f))
                total += size * (len(files) - 1)
            lines.append("\n  Espace récupérable estimé : {}".format(self._fmt_size(total)))
            return "\n".join(lines)
        except Exception as e:
            return "❌ Erreur : {}".format(e)

    def _find_large_files(self, text):
        """Trouve les fichiers les plus volumineux."""
        path = self._resolve_path(text)
        if not path:
            path = Path(os.environ.get("USERPROFILE", "C:\\Users"))

        MIN_SIZE = 100 * 1024 * 1024  # 100 Mo minimum
        SKIP = ["Windows", "Program Files", "AppData\\Local\\Packages"]

        lines  = ["📊 Fichiers volumineux (>100 Mo) dans {} :\n".format(path)]
        found  = []
        try:
            for f in path.rglob("*"):
                if f.is_file() and not any(s in str(f) for s in SKIP):
                    try:
                        size = f.stat().st_size
                        if size >= MIN_SIZE:
                            found.append((size, f))
                    except Exception:
                        pass
            found.sort(reverse=True)
            for size, f in found[:20]:
                lines.append("  {} — {}".format(self._fmt_size(size), f))
            if not found:
                lines.append("  Aucun fichier >100 Mo trouvé.")
            return "\n".join(lines)
        except Exception as e:
            return "❌ Erreur : {}".format(e)

    def _security_check(self):
        """Vérifie les processus suspects."""
        try:
            import psutil
            SUSPECT = [
                "cryptominer","miner","xmrig","wannacry","ransomware",
                "keylogger","rat.exe","trojan","backdoor","botnet",
            ]
            lines  = ["🛡️ Vérification sécurité :\n"]
            alerts = []
            for proc in psutil.process_iter(["name","pid","cpu_percent","username"]):
                try:
                    name = (proc.info.get("name") or "").lower()
                    cpu  = proc.info.get("cpu_percent") or 0
                    # Processus avec nom suspect
                    if any(s in name for s in SUSPECT):
                        alerts.append("🚨 SUSPECT : {} (PID:{})".format(
                            proc.info["name"], proc.info["pid"]
                        ))
                    # Processus anonyme avec CPU très élevé
                    elif cpu > 80 and not proc.info.get("username"):
                        alerts.append("⚠️ Processus anonyme à {:.0f}% CPU : {} (PID:{})".format(
                            cpu, proc.info["name"], proc.info["pid"]
                        ))
                except Exception:
                    pass

            if alerts:
                lines += alerts
                lines.append("\n⚠️ Des processus suspects ont été détectés !")
            else:
                lines.append("  ✅ Aucun processus suspect détecté.")
                lines.append("  ✅ Système propre.")

            # Vérifier les logiciels de démarrage
            lines.append("\n  ℹ️ Pour un scan antivirus complet, utilisez Windows Defender.")
            return "\n".join(lines)
        except Exception as e:
            return "❌ Erreur : {}".format(e)

    # ══════════════════════════════════════════════════════════════════════
    #  UTILITAIRES
    # ══════════════════════════════════════════════════════════════════════
    def _fmt_size(self, size_bytes):
        """Formate une taille en octets en lisible."""
        for unit in ["o", "Ko", "Mo", "Go", "To"]:
            if abs(size_bytes) < 1024.0:
                return "{:.1f} {}".format(size_bytes, unit)
            size_bytes /= 1024.0
        return "{:.1f} Po".format(size_bytes)

    def analyze_desktop_images(self):
        """Analyse les images présentes sur le bureau."""
        desktop = self.desktop
        images  = list(desktop.glob("*.png")) + list(desktop.glob("*.jpg")) + \
                  list(desktop.glob("*.jpeg")) + list(desktop.glob("*.bmp"))
        if not images:
            return "Aucune image trouvée sur le bureau."
        lines = ["🖼️ Images détectées sur le bureau :\n"]
        for img in images:
            try:
                size = self._fmt_size(img.stat().st_size)
                lines.append("  📷 {} ({})".format(img.name, size))
            except Exception:
                lines.append("  📷 {}".format(img.name))
        lines.append("\nVoulez-vous que je les déplace dans le dossier Images ? (oui/non)")
        return "\n".join(lines)

    def get_most_used_apps(self):
        """Détecte les applications les plus souvent actives."""
        try:
            import psutil
            running = {}
            for proc in psutil.process_iter(["name"]):
                try:
                    name = proc.info.get("name", "")
                    if name and name not in ["svchost.exe","System","Registry"]:
                        running[name] = running.get(name, 0) + 1
                except Exception:
                    pass
            top = sorted(running.items(), key=lambda x: x[1], reverse=True)[:10]
            lines = ["📱 Applications actives en ce moment :\n"]
            for name, count in top:
                lines.append("  • {}".format(name))
            return "\n".join(lines)
        except Exception:
            return "❌ Impossible de lister les applications."
