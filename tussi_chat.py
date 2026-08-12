"""
TUSSI - Point d'entrée principal
Architecture corrigée : tkinter dans le thread principal
Chat dans un thread secondaire
"""
    #   Le Cabinet de curiosites de guillermo del taro
import os
import sys
import json
import threading
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT))

# Licence
try:
    sys.path.insert(0, str(PROJECT_ROOT / ".c"))
    from keygen import is_license_valid, get_expiry_date
    if not is_license_valid():
        print("Licence invalide.")
        sys.exit(1)
except Exception as e:
    print("Verification licence : {}".format(e))
    sys.exit(1)

# Config
CONFIG_FILE = PROJECT_ROOT / "config.json"
def load_config():
    defaults = {
        "username": "Franck", "language": "fr",
        "temperature": 0.8, "max_tokens": 200,
        "ui_mode": "both", "monitor_interval": 30,
        "alert_cpu_threshold": 90, "alert_ram_threshold": 85,
        "alert_disk_threshold": 90, "auto_save_history": True,
    }
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, encoding="utf-8") as f:
            defaults.update(json.load(f))
    return defaults

CONFIG = load_config()

from modules.memory_manager import MemoryManager
from modules.system_monitor import SystemMonitor
from modules.web_search     import WebSearchModule
from modules.pc_controller  import PCController
from tussi_core             import load_active_model


class TUSSI:
    def __init__(self):
        self.config        = CONFIG
        self.username      = CONFIG.get("username", "Franck")
        self.memory        = MemoryManager(PROJECT_ROOT / "history")
        self.monitor       = SystemMonitor()
        self.web           = WebSearchModule()
        self.pc            = PCController(PROJECT_ROOT)
        self.infer         = None
        self.model_type    = None
        self.model_name    = None
        self.current_topic = "général"
        self.context       = []
        self.session_log   = []
        self._pending_delete = None
        self._gui_callback   = None   # callback pour envoyer alertes à la GUI

    def initialize(self):
        self.infer, self.model_type, self.model_name = load_active_model()
        self.monitor.start_background_monitoring(
            interval=self.config["monitor_interval"],
            alert_callback=self._on_alert
        )
        print("═" * 55)
        print("  🔵 TUSSI prêt — Modèle : {}".format(self.model_name))
        print("  Licence : {}".format(get_expiry_date()))
        print("  Bonjour {} ! Tapez 'aide' pour les commandes.".format(self.username))
        print("═" * 55 + "\n")

    def _on_alert(self, alert):
        icons = {"CRITICAL": "🚨", "WARNING": "⚠️", "INFO": "ℹ️"}
        msg = "{} [ALERTE] {}".format(icons.get(alert["level"], "ℹ️"), alert["message"])
        print("\n" + msg)
        # Envoyer à la GUI si disponible
        if self._gui_callback:
            try:
                self._gui_callback(msg)
            except Exception:
                pass

    def reply(self, user_input):
        t = user_input.strip().lower()

        # 1. Commandes spéciales
        cmd = self.handle_special_commands(user_input)
        if cmd is not None:
            return cmd

        # 2. Confirmation suppression
        if self._pending_delete and t in ["oui", "yes", "o", "confirme"]:
            result = self.pc.confirm_delete(self._pending_delete)
            self._pending_delete = None
            return result

        # 3. Contrôle PC
        pc_result = self.pc.handle(user_input)
        if pc_result:
            if "Voulez-vous vraiment supprimer" in pc_result:
                import re
                m = re.search(r"'([^']+)'", pc_result)
                if m:
                    self._pending_delete = m.group(1)
            return pc_result

        # 4. Recherche internet
        if any(k in t for k in ["cherche sur internet", "recherche en ligne"]):
            query = user_input
            for k in ["cherche sur internet", "recherche en ligne"]:
                query = query.replace(k, "").strip()
            return self.web.search(query)

        # 5. Modèle IA
        try:
            response = self.infer(
                user_input,
                max_tokens=self.config.get("max_tokens", 200),
                temperature=self.config.get("temperature", 0.8)
            )
            return response
        except Exception as e:
            return "Désolé, erreur : {}".format(e)

    def handle_special_commands(self, text):
        cmd = text.strip().lower()

        if cmd in ["aide", "help"]:
            return (
                "\n📋 Commandes TUSSI :\n"
                "  aide                 → Ce menu\n"
                "  statut               → CPU, RAM, disques\n"
                "  disque               → Analyse des disques\n"
                "  processus            → Processus actifs\n"
                "  pc                   → Infos ordinateur\n"
                "  nettoie              → Nettoyer fichiers temporaires\n"
                "  securite             → Vérifier processus suspects\n"
                "  bureau               → Lister le bureau\n"
                "  historique           → Dernières conversations\n"
                "  ferme la fenetre     → Fermer la fenêtre principale\n"
                "  ferme le widget      → Fermer le widget flottant\n"
                "  quitter              → Fermer TUSSI\n\n"
                "Exemples :\n"
                "  'Crée rapport.txt sur le bureau'\n"
                "  'Ouvre VS Code'\n"
                "  'Lance Chrome sur https://google.com'\n"
                "  'Copie rapport.txt vers D:\\Backup'\n"
                "  'Trouve les gros fichiers dans D:\\'\n"
                "  'Cherche sur internet Python'\n"
            )
        if cmd in ["statut", "status"]:
            return self.monitor.format_stats(self.monitor.get_stats())
        if cmd in ["disque", "disques", "disk"]:
            return self.pc._disk_info()
        if cmd in ["processus", "process", "tâches"]:
            return self.pc._system_info()
        if cmd in ["pc", "système", "infos"]:
            return self.pc._pc_info()
        if cmd in ["nettoie", "nettoyage", "temp"]:
            return self.pc._clean_temp()
        if cmd in ["securite", "sécurité", "malware", "virus"]:
            return self.pc._security_check()
        if cmd in ["bureau"]:
            return self.pc._list_dir("liste {}".format(self.pc.desktop))
        if cmd in ["historique", "history"]:
            return self.memory.get_recent_history_summary(limit=5)
        if cmd in ["quitter", "exit", "quit", "arrête", "arreter"]:
            self.memory.save_session(self.session_log, self.current_topic)
            print("\n👋 À bientôt, {} !".format(self.username))
            os._exit(0)
        if cmd in ["ferme la fenetre", "fermer la fenetre"]:
            if hasattr(self, "_close_fw_cb") and self._close_fw_cb:
                self._close_fw_cb()
            return "✅ Fenêtre fermée."
        if cmd in ["ferme le widget", "fermer le widget"]:
            if hasattr(self, "_close_w_cb") and self._close_w_cb:
                self._close_w_cb()
            return "✅ Widget fermé."
        return None

    def detect_and_route(self, text, context):
        return self.reply(text)

    def chat(self):
        """Boucle chat — tourne dans un thread secondaire."""
        while True:
            try:
                user_input = input("{} → ".format(self.username)).strip()
            except (KeyboardInterrupt, EOFError):
                self.memory.save_session(self.session_log, self.current_topic)
                print("\n👋 À bientôt, {} !".format(self.username))
                os._exit(0)
            if not user_input:
                continue

            print("\n🔵 TUSSI → ", end="", flush=True)
            response = self.reply(user_input)
            print(response + "\n")

            self.context.append({"role": "user",      "content": user_input})
            self.context.append({"role": "assistant", "content": response})
            if len(self.context) > 20:
                self.context = self.context[-20:]

            entry = {
                "timestamp": datetime.now().isoformat(),
                "topic":     self.current_topic,
                "user":      user_input,
                "tussi":     response,
            }
            self.session_log.append(entry)
            if self.config.get("auto_save_history"):
                self.memory.save_message(entry)


def find_icon():
    """Cherche l'icône dans assets/ ou asset/"""
    for folder in ["assets", "asset"]:
        for name in ["tussi_icon.png", "tussi_icon.jpg", "icon.png", "icon.jpg"]:
            p = PROJECT_ROOT / folder / name
            if p.exists():
                print("✅ Icône trouvée : {}".format(p))
                return str(p)
    return None


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-gui", action="store_true")
    args = parser.parse_args()

    tussi = TUSSI()
    tussi.initialize()

    ui_mode   = CONFIG.get("ui_mode", "both")
    icon_path = find_icon()

    if args.no_gui or ui_mode == "none":
        # Pas de GUI — chat direct
        tussi.chat()
    else:
        # ── ARCHITECTURE CORRECTE ──────────────────────────────────────
        # tkinter DOIT tourner dans le thread PRINCIPAL
        # Le chat terminal tourne dans un thread secondaire
        # ──────────────────────────────────────────────────────────────

        # Lancer le chat terminal en arrière-plan
        chat_thread = threading.Thread(target=tussi.chat, daemon=True)
        chat_thread.start()

        import tkinter as tk

        # Créer la racine tkinter DANS LE THREAD PRINCIPAL
        root = tk.Tk()
        root.withdraw()  # Cacher la racine invisible

        widget_win   = None
        fullwin      = None

        # ── Widget flottant ───────────────────────────────────────────
        if ui_mode in ("widget", "both"):
            try:
                from modules.gui_widget import TUSSIWidget
                widget_win = TUSSIWidget(tussi, master=root, icon_path=icon_path)
                tussi._close_w_cb = lambda: root.after(0, widget_win.close)
                print("✅ Widget flottant actif")
            except Exception as e:
                print("ℹ️  Widget : {}".format(e))

        # ── Fenêtre complète ──────────────────────────────────────────
        if ui_mode in ("fullscreen", "both"):
            try:
                from modules.gui_fullwindow import TUSSIFullWindow
                fullwin = TUSSIFullWindow(tussi, master=root, icon_path=icon_path)
                tussi._close_fw_cb = lambda: root.after(0, fullwin.close)
                def _safe_alert(msg, fw=fullwin):
                    if fw.root:
                        try:
                            # root.after(0, lambda m=msg: fw.show_alert_msg(m))
                            root.after(0,lambda m=msg: fullwin.show_alert_msg(m))
                        except Exception:
                            pass
                tussi._gui_callback = _safe_alert
                print("✅ Fenêtre complète active")
            except Exception as e:
                print("ℹ️  Fenêtre : {}".format(e))

        # ── Boucle tkinter principale (thread principal) ──────────────
        try:
            root.mainloop()
        except KeyboardInterrupt:
            pass
        os._exit(0)
