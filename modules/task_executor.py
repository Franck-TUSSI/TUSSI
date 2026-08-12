"""
TUSSI - Exécuteur de tâches système
=====================================
Permet à TUSSI d'effectuer des tâches sur le système :
  - Créer, déplacer, copier, supprimer des fichiers/dossiers
  - Ouvrir des applications
  - Chercher des fichiers sur les disques
  - Afficher les caractéristiques du système
  - Gérer les variables d'environnement
  - Analyser des projets de programmation
  - Donner des rappels / alertes
"""

import os
import sys
import shutil
import platform
import subprocess
from pathlib import Path
from datetime import datetime


class TaskExecutor:
    """Exécute des tâches système à la demande de l'utilisateur."""

    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.os_name = platform.system()  # "Windows", "Linux", "Darwin"
        self.desktop = self._find_desktop()
        self.documents = self._find_documents()

    def _find_desktop(self) -> Path:
        """Trouve le bureau selon l'OS."""
        if self.os_name == "Windows":
            return Path(os.path.expandvars("%USERPROFILE%/Desktop"))
        elif self.os_name == "Darwin":
            return Path.home() / "Desktop"
        else:
            return Path.home() / "Bureau"  # Linux (FR)

    def _find_documents(self) -> Path:
        """Trouve le dossier Documents selon l'OS."""
        if self.os_name == "Windows":
            return Path(os.path.expandvars("%USERPROFILE%/Documents"))
        elif self.os_name == "Darwin":
            return Path.home() / "Documents"
        else:
            return Path.home() / "Documents"

    def execute(self, command: str) -> str:
        """
        Parse et exécute une commande système en langage naturel.

        Args:
            command : Commande en langage naturel
        Returns:
            Résultat de l'opération
        """
        cmd_lower = command.lower()

        # ── Création de fichier ──────────────────────────────────────────────
        if any(kw in cmd_lower for kw in ["crée un fichier", "create file", "créer un fichier"]):
            return self._create_file(command)

        # ── Déplacer un fichier ──────────────────────────────────────────────
        elif any(kw in cmd_lower for kw in ["déplace", "move", "deplace"]):
            return self._move_file(command)

        # ── Ouvrir une application ───────────────────────────────────────────
        elif any(kw in cmd_lower for kw in ["ouvre", "open", "lance", "démarre", "start"]):
            return self._open_app(command)

        # ── Chercher un fichier ──────────────────────────────────────────────
        elif any(kw in cmd_lower for kw in ["cherche", "trouve", "search", "find"]):
            return self._search_file(command)

        # ── Caractéristiques du système ──────────────────────────────────────
        elif any(kw in cmd_lower for kw in ["caractéristiques", "specs", "info système"]):
            return self._get_system_info()

        # ── Variables d'environnement ────────────────────────────────────────
        elif any(kw in cmd_lower for kw in ["variables d'environnement", "env vars", "environment"]):
            return self._get_env_vars()

        # ── Lister les fichiers ──────────────────────────────────────────────
        elif any(kw in cmd_lower for kw in ["liste les fichiers", "list files", "ls", "dir"]):
            return self._list_files(command)

        # ── Espace disque ────────────────────────────────────────────────────
        elif any(kw in cmd_lower for kw in ["espace disque", "disk space", "disque"]):
            return self._check_disk_space()

        # ── Analyser un projet ───────────────────────────────────────────────
        elif any(kw in cmd_lower for kw in ["analyse le projet", "analyze project"]):
            return self._analyze_project(command)

        else:
            return f"ℹ️  Je n'ai pas reconnu la tâche système. Pouvez-vous préciser ?"

    def _create_file(self, command: str) -> str:
        """Crée un fichier à l'emplacement demandé."""
        # Extraire le nom du fichier
        words = command.split()
        filename = None
        location = self.desktop

        # Chercher un nom de fichier dans la commande
        for word in words:
            if "." in word and not word.startswith("http"):
                filename = word
                break

        if not filename:
            filename = f"nouveau_fichier_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"

        # Chercher la destination
        if "bureau" in command.lower() or "desktop" in command.lower():
            location = self.desktop
        elif "documents" in command.lower():
            location = self.documents
        elif "téléchargements" in command.lower() or "downloads" in command.lower():
            location = Path.home() / "Downloads"

        target = location / filename
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.touch()
            return f"✅ Fichier créé : {target}"
        except Exception as e:
            return f"❌ Erreur lors de la création : {e}"

    def _move_file(self, command: str) -> str:
        """Déplace un fichier d'un emplacement à un autre."""
        # Chercher les mots-clés source/destination
        # Format attendu : "déplace <source> dans/vers <destination>"
        try:
            lower = command.lower()
            dest_keywords = ["dans", "vers", "to", "in"]
            dest_idx = None
            for kw in dest_keywords:
                if kw in lower.split():
                    dest_idx = lower.split().index(kw)
                    break

            words = command.split()
            if dest_idx and dest_idx > 2:
                src_name = words[2] if len(words) > 2 else None
                dest_name = " ".join(words[dest_idx + 1:]) if dest_idx else None

                if src_name and dest_name:
                    src = Path(src_name)
                    if not src.exists():
                        # Chercher sur le bureau
                        src = self.desktop / src_name
                    dest = Path(dest_name)
                    if not dest.exists():
                        dest = self.documents / dest_name
                    shutil.move(str(src), str(dest))
                    return f"✅ Déplacé : {src} → {dest}"

            return "⚠️  Format : 'déplace <fichier> dans <destination>'"
        except Exception as e:
            return f"❌ Erreur lors du déplacement : {e}"

    def _open_app(self, command: str) -> str:
        """Ouvre une application selon l'OS."""
        # Extraire le nom de l'app
        app_keywords = ["ouvre", "open", "lance", "démarre", "start"]
        words = command.split()
        app_name = None
        for i, word in enumerate(words):
            if word.lower() in app_keywords and i + 1 < len(words):
                app_name = " ".join(words[i + 1:]).strip()
                break

        if not app_name:
            return "⚠️  Précisez l'application à ouvrir."

        # Applications communes par OS
        app_map = {
            "windows": {
                "calculateur": "calc.exe",
                "calculator": "calc.exe",
                "notepad": "notepad.exe",
                "bloc-notes": "notepad.exe",
                "explorateur": "explorer.exe",
                "gestionnaire de tâches": "taskmgr.exe",
                "terminal": "cmd.exe",
                "powershell": "powershell.exe",
                "peinture": "mspaint.exe",
                "paint": "mspaint.exe",
            },
            "linux": {
                "calculateur": "gnome-calculator",
                "calculator": "gnome-calculator",
                "terminal": "gnome-terminal",
                "gestionnaire de fichiers": "nautilus",
                "éditeur": "gedit",
            },
            "darwin": {
                "calculateur": "Calculator",
                "terminal": "Terminal",
                "finder": "Finder",
                "éditeur": "TextEdit",
            }
        }

        os_key = self.os_name.lower()
        app_cmd = app_map.get(os_key, {}).get(app_name.lower(), app_name)

        try:
            if self.os_name == "Windows":
                subprocess.Popen([app_cmd], shell=True)
            elif self.os_name == "Darwin":
                subprocess.Popen(["open", "-a", app_cmd])
            else:
                subprocess.Popen([app_cmd])
            return f"✅ Application lancée : {app_name}"
        except Exception as e:
            return f"❌ Impossible d'ouvrir '{app_name}' : {e}"

    def _search_file(self, command: str) -> str:
        """Cherche un fichier ou dossier sur le disque."""
        words = command.split()
        # Extraire le terme de recherche
        search_term = None
        for i, word in enumerate(words):
            if word.lower() in ["cherche", "trouve", "find", "search"] and i + 1 < len(words):
                search_term = words[i + 1]
                break

        if not search_term:
            return "⚠️  Précisez ce que vous cherchez."

        # Chercher dans les emplacements courants
        search_locations = [Path.home(), self.desktop, self.documents]
        found = []
        for location in search_locations:
            try:
                for match in location.rglob(f"*{search_term}*"):
                    found.append(str(match))
                    if len(found) >= 10:
                        break
            except PermissionError:
                pass

        if found:
            result = f"🔍 Résultats pour '{search_term}' :\n"
            result += "\n".join(f"  • {f}" for f in found[:10])
            if len(found) == 10:
                result += "\n  (et d'autres résultats...)"
            return result
        return f"❌ Aucun fichier trouvé pour '{search_term}'"

    def _get_system_info(self) -> str:
        """Retourne les caractéristiques détaillées du système."""
        import platform
        info = platform.uname()
        lines = [
            "🖥️  Caractéristiques du système :",
            f"  Système    : {info.system} {info.release}",
            f"  Version    : {info.version[:60]}",
            f"  Machine    : {info.machine}",
            f"  Processeur : {info.processor or 'Inconnu'}",
            f"  Nom réseau : {info.node}",
            f"  Python     : {sys.version.split()[0]}",
        ]
        try:
            import psutil
            vm = psutil.virtual_memory()
            lines.append(f"  RAM totale : {round(vm.total / 1e9, 2)} Go")
            # Disques
            for part in psutil.disk_partitions(all=False):
                try:
                    usage = psutil.disk_usage(part.mountpoint)
                    lines.append(f"  Disque {part.device}: {round(usage.total / 1e9, 2)} Go")
                except Exception:
                    pass
        except ImportError:
            pass
        return "\n".join(lines)

    def _get_env_vars(self) -> str:
        """Retourne les variables d'environnement importantes."""
        important_vars = [
            "PATH", "HOME", "USERPROFILE", "USERNAME", "USER",
            "TEMP", "TMP", "APPDATA", "PROGRAMFILES", "JAVA_HOME",
            "PYTHON_HOME", "NODE_PATH", "COMPUTERNAME", "OS",
            "LANG", "LANGUAGE", "SHELL"
        ]
        lines = ["🔧 Variables d'environnement importantes :"]
        for var in important_vars:
            value = os.environ.get(var)
            if value:
                display = value[:80] + "..." if len(value) > 80 else value
                lines.append(f"  {var:20} = {display}")
        return "\n".join(lines)

    def _list_files(self, command: str) -> str:
        """Liste les fichiers d'un répertoire."""
        # Chercher le chemin dans la commande
        words = command.split()
        path = None
        for word in words:
            if os.path.exists(word):
                path = Path(word)
                break

        if not path:
            if "bureau" in command.lower():
                path = self.desktop
            elif "documents" in command.lower():
                path = self.documents
            else:
                path = Path.home()

        try:
            items = list(path.iterdir())
            dirs = [i for i in items if i.is_dir()]
            files = [i for i in items if i.is_file()]

            lines = [f"📂 Contenu de {path} ({len(dirs)} dossiers, {len(files)} fichiers) :"]
            for d in sorted(dirs)[:10]:
                lines.append(f"  📁 {d.name}/")
            for f in sorted(files)[:10]:
                size = f.stat().st_size
                lines.append(f"  📄 {f.name} ({size:,} octets)")
            if len(items) > 20:
                lines.append(f"  ... et {len(items) - 20} autres éléments")
            return "\n".join(lines)
        except Exception as e:
            return f"❌ Erreur : {e}"

    def _check_disk_space(self) -> str:
        """Vérifie l'espace disque disponible."""
        try:
            import psutil
            lines = ["💿 Espace disque :"]
            for part in psutil.disk_partitions(all=False):
                try:
                    usage = psutil.disk_usage(part.mountpoint)
                    pct = usage.percent
                    icon = "🚨" if pct > 90 else "⚠️" if pct > 80 else "✅"
                    lines.append(
                        f"  {icon} {part.device} ({part.mountpoint}): "
                        f"{round(usage.free / 1e9, 2)} Go libres / "
                        f"{round(usage.total / 1e9, 2)} Go total ({pct}% utilisé)"
                    )
                except Exception:
                    pass
            return "\n".join(lines)
        except ImportError:
            return "❌ psutil non disponible pour vérifier l'espace disque."

    def _analyze_project(self, command: str) -> str:
        """Analyse un projet de programmation."""
        # Chercher le chemin du projet dans la commande
        words = command.split()
        project_path = None
        for word in words:
            p = Path(word)
            if p.exists() and p.is_dir():
                project_path = p
                break

        if not project_path:
            return "⚠️  Précisez le chemin du projet à analyser."

        # Comptage des fichiers par type
        extensions = {}
        total_files = 0
        total_size = 0
        for f in project_path.rglob("*"):
            if f.is_file() and ".git" not in str(f):
                ext = f.suffix.lower() or ".sans_extension"
                extensions[ext] = extensions.get(ext, 0) + 1
                total_files += 1
                total_size += f.stat().st_size

        lines = [
            f"🔍 Analyse du projet : {project_path}",
            f"   Fichiers totaux : {total_files}",
            f"   Taille totale   : {round(total_size / 1e6, 2)} Mo",
            f"\n   Fichiers par type :",
        ]
        for ext, count in sorted(extensions.items(), key=lambda x: x[1], reverse=True)[:15]:
            lines.append(f"   {ext:20} : {count} fichier(s)")

        # Détecter le type de projet
        project_types = []
        if extensions.get(".py", 0) > 0:
            project_types.append("Python")
        if extensions.get(".js", 0) > 0 or extensions.get(".ts", 0) > 0:
            project_types.append("JavaScript/TypeScript")
        if extensions.get(".java", 0) > 0:
            project_types.append("Java")
        if extensions.get(".cs", 0) > 0:
            project_types.append("C#")
        if extensions.get(".php", 0) > 0:
            project_types.append("PHP")
        if extensions.get(".html", 0) > 0:
            project_types.append("Web (HTML/CSS)")
        if extensions.get(".cpp", 0) > 0 or extensions.get(".c", 0) > 0:
            project_types.append("C/C++")

        if project_types:
            lines.append(f"\n   Type de projet détecté : {', '.join(project_types)}")

        return "\n".join(lines)
