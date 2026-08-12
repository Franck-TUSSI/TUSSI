"""
TUSSI - Interface Graphique (Widget flottant)
==============================================
Petit widget rectangulaire affiché en haut à droite de l'écran.
  - Logo T bleu avec circuits
  - Affichage des messages de TUSSI
  - Zone de saisie multilingue
  - Moniteur de ressources intégré
  - Toujours au premier plan (always on top)

Nécessite : pip install tkinter (inclus avec Python)
"""

import threading
import tkinter as tk
from tkinter import scrolledtext, ttk
from datetime import datetime


class TUSSIWidget:
    """Interface graphique flottante de TUSSI."""

    # ─── Couleurs et style ─────────────────────────────────────────────────
    BG_MAIN       = "#0D1117"   # Fond sombre
    BG_CHAT       = "#161B22"   # Fond zone de chat
    BG_INPUT      = "#21262D"   # Fond zone de saisie
    COLOR_TUSSI   = "#58A6FF"   # Bleu TUSSI
    COLOR_USER    = "#3FB950"   # Vert utilisateur
    COLOR_ALERT   = "#F85149"   # Rouge alerte
    COLOR_TEXT    = "#C9D1D9"   # Texte principal
    COLOR_SUBTEXT = "#6E7681"   # Texte secondaire
    FONT_MAIN     = ("Consolas", 10)
    FONT_TITLE    = ("Consolas", 12, "bold")
    FONT_SMALL    = ("Consolas", 8)

    def __init__(self, tussi_instance=None, master=None, icon_path=None):
        self.tussi      = tussi_instance
        self.master     = master
        self.icon_path  = icon_path
        self.root       = None
        self._stop_event = threading.Event()
        # Construire immédiatement si master fourni
        if master is not None:
            self._build_ui()

    def _create_logo_canvas(self, parent) -> tk.Canvas:
        """Crée le logo T avec circuits en bleu."""
        canvas = tk.Canvas(
            parent, width=40, height=40,
            bg=self.BG_MAIN, highlightthickness=0
        )
        # Lettre T
        canvas.create_rectangle(5, 5, 35, 13, fill=self.COLOR_TUSSI, outline="")
        canvas.create_rectangle(16, 13, 24, 35, fill=self.COLOR_TUSSI, outline="")
        # Circuits (petites lignes)
        canvas.create_line(35, 9, 40, 9, fill=self.COLOR_TUSSI, width=2)
        canvas.create_line(40, 9, 40, 20, fill=self.COLOR_TUSSI, width=2)
        canvas.create_oval(38, 18, 42, 22, fill=self.COLOR_TUSSI, outline="")
        canvas.create_line(5, 9, 0, 9, fill=self.COLOR_TUSSI, width=2)
        canvas.create_line(0, 9, 0, 25, fill=self.COLOR_TUSSI, width=2)
        canvas.create_oval(-2, 23, 2, 27, fill=self.COLOR_TUSSI, outline="")
        canvas.create_line(20, 35, 20, 40, fill=self.COLOR_TUSSI, width=2)
        canvas.create_oval(18, 38, 22, 42, fill=self.COLOR_TUSSI, outline="")
        return canvas

    def _build_ui(self):
        """Construit l'interface graphique."""
        if self.master is not None:
            self.root = tk.Toplevel(self.master)
        else:
            self.root = tk.Tk()
        self.root.title("TUSSI")
        self.root.configure(bg=self.BG_MAIN)

        # Icone
        if self.icon_path:
            print(f"💞💞💞💞icon    ",{self.icon_path})
            try:
                from PIL import Image, ImageTk
                img   = Image.open(self.icon_path).resize((32, 32))
                photo = ImageTk.PhotoImage(img)
                self.root.iconphoto(True, photo)
                self._icon_ref = photo
            except Exception:
                print(f"❌❌❌❌❌❌❌ERREUR sur l'icon de TUSSI")
                pass
        self.root.attributes("-topmost", True)          # Toujours au premier plan
        self.root.attributes("-alpha", 0.9)            # Légère transparence
        self.root.resizable(True, True)

        # Positionnement : haut droite de l'écran
        screen_w = self.root.winfo_screenwidth()
        win_w, win_h = 400, 500
        x = screen_w - win_w - 10
        y = 10
        self.root.geometry(f"{win_w}x{win_h}+{x}+{y}")

        # ── En-tête ─────────────────────────────────────────────────────────
        header = tk.Frame(self.root, bg=self.BG_MAIN, pady=5)
        header.pack(fill="x", padx=10)

        logo = self._create_logo_canvas(header)
        logo.pack(side="left", padx=(0, 8))

        title_frame = tk.Frame(header, bg=self.BG_MAIN)
        title_frame.pack(side="left", fill="x", expand=True)

        tk.Label(
            title_frame, text="TUSSI",
            font=self.FONT_TITLE, fg=self.COLOR_TUSSI, bg=self.BG_MAIN
        ).pack(anchor="w")
        tk.Label(
            title_frame,
            text="Technologies · IA Locale",
            font=self.FONT_SMALL, fg=self.COLOR_SUBTEXT, bg=self.BG_MAIN
        ).pack(anchor="w")

        # Bouton fermer
        close_btn = tk.Button(
            header, text="✕", font=self.FONT_SMALL,
            fg=self.COLOR_SUBTEXT, bg=self.BG_MAIN, bd=0, cursor="hand2",
            command=self._on_close
        )
        close_btn.pack(side="right")

        # ── Barre de ressources ──────────────────────────────────────────────
        self.resource_bar = tk.Label(
            self.root,
            text="CPU: -- % | RAM: -- % | Disque: -- %",
            font=self.FONT_SMALL, fg=self.COLOR_SUBTEXT, bg=self.BG_MAIN
        )
        self.resource_bar.pack(fill="x", padx=10)

        # Séparateur
        tk.Frame(self.root, height=1, bg="#30363D").pack(fill="x", padx=5, pady=3)

        # ── Zone de chat ─────────────────────────────────────────────────────
        chat_frame = tk.Frame(self.root, bg=self.BG_CHAT)
        chat_frame.pack(fill="both", expand=True, padx=5, pady=3)

        self.chat_display = scrolledtext.ScrolledText(
            chat_frame,
            wrap=tk.WORD,
            font=self.FONT_MAIN,
            bg=self.BG_CHAT, fg=self.COLOR_TEXT,
            insertbackground=self.COLOR_TUSSI,
            relief="flat", bd=0, padx=8, pady=8,
            state="disabled"
        )
        self.chat_display.pack(fill="both", expand=True)

        # Tags de couleur pour le chat
        self.chat_display.tag_configure("tussi", foreground=self.COLOR_TUSSI)
        self.chat_display.tag_configure("user", foreground=self.COLOR_USER)
        self.chat_display.tag_configure("system", foreground=self.COLOR_SUBTEXT)
        self.chat_display.tag_configure("alert", foreground=self.COLOR_ALERT)
        self.chat_display.tag_configure("time", foreground=self.COLOR_SUBTEXT)

        # ── Zone de saisie ───────────────────────────────────────────────────
        input_frame = tk.Frame(self.root, bg=self.BG_INPUT, pady=6)
        input_frame.pack(fill="x", padx=5, pady=(3, 5))

        self.input_var = tk.StringVar()
        self.input_field = tk.Entry(
            input_frame,
            textvariable=self.input_var,
            font=self.FONT_MAIN,
            bg=self.BG_INPUT, fg=self.COLOR_TEXT,
            insertbackground=self.COLOR_TUSSI,
            relief="flat", bd=0,
        )
        self.input_field.pack(side="left", fill="x", expand=True, padx=(8, 4))
        self.input_field.bind("<Return>", self._on_send)
        self.input_field.bind("<Up>", self._history_up)
        self.input_field.bind("<Down>", self._history_down)

        send_btn = tk.Button(
            input_frame, text="➤",
            font=("Consolas", 12),
            fg=self.COLOR_TUSSI, bg=self.BG_INPUT, bd=0, cursor="hand2",
            command=self._on_send
        )
        send_btn.pack(side="right", padx=(4, 8))

        # Message de bienvenue
        self._append_message("TUSSI", "Bonjour ! Je suis TUSSI, votre assistant IA local. Comment puis-je vous aider ?", "tussi")
        self._append_message("SYSTÈME", "Tapez 'aide' pour voir les commandes disponibles.", "system")

        # Démarrer la mise à jour des ressources
        self._start_resource_monitor()

        # Historique de saisie
        self._input_history = []
        self._history_idx = -1

    def _append_message(self, sender: str, message: str, tag: str = "tussi"):
        """Ajoute un message dans la zone de chat."""
        self.chat_display.config(state="normal")
        time_str = datetime.now().strftime("%H:%M")
        self.chat_display.insert("end", f"[{time_str}] ", "time")
        self.chat_display.insert("end", f"{sender}: ", tag)
        self.chat_display.insert("end", f"{message}\n\n", "text")
        self.chat_display.config(state="disabled")
        self.chat_display.see("end")

    def _on_send(self, event=None):
        """Envoie le message de l'utilisateur."""
        user_text = self.input_var.get().strip()
        if not user_text:
            return

        self._append_message("Vous", user_text, "user")
        self._input_history.insert(0, user_text)
        self._history_idx = -1
        self.input_var.set("")

        # Envoyer à TUSSI dans un thread séparé (pour ne pas bloquer l'UI)
        def process():
            if self.tussi:
                response = self.tussi.reply(user_text)
                if not response:
                    response = "..."
            else:
                response = f"[Mode démo] Vous avez dit : {user_text}"

            self.root.after(0, lambda: self._append_message("TUSSI", response, "tussi"))

        threading.Thread(target=process, daemon=True).start()

    def _history_up(self, event=None):
        """Navigate dans l'historique de saisie (haut)."""
        if self._input_history:
            self._history_idx = min(self._history_idx + 1, len(self._input_history) - 1)
            self.input_var.set(self._input_history[self._history_idx])

    def _history_down(self, event=None):
        """Navigate dans l'historique de saisie (bas)."""
        self._history_idx = max(self._history_idx - 1, -1)
        if self._history_idx == -1:
            self.input_var.set("")
        else:
            self.input_var.set(self._input_history[self._history_idx])

    def _start_resource_monitor(self):
        """Démarre la mise à jour périodique des ressources dans l'UI."""
        def update():
            if self._stop_event.is_set():
                return
            try:
                import psutil
                cpu = psutil.cpu_percent(interval=None)
                ram = psutil.virtual_memory().percent
                disk = psutil.disk_usage("/").percent if hasattr(psutil, "disk_usage") else 0

                # Couleur selon le niveau
                color = self.COLOR_SUBTEXT
                if cpu > 90 or ram > 90 or disk > 90:
                    color = self.COLOR_ALERT
                elif cpu > 75 or ram > 75 or disk > 80:
                    color = "#E3B341"  # Orange

                text = f"🖥 CPU: {cpu:.0f}%  💾 RAM: {ram:.0f}%  💿 Disque: {disk:.0f}%"
                self.resource_bar.config(text=text, fg=color)
            except Exception:
                pass
            if self.root:
                self.root.after(5000, update)  # Mise à jour toutes les 5s

        self.root.after(1000, update)

    def show_alert(self, message: str, level: str = "WARNING"):
        """Affiche une alerte dans le widget."""
        if self.root:
            tag = "alert" if level == "CRITICAL" else "system"
            icon = "🚨" if level == "CRITICAL" else "⚠️"
            self.root.after(0, lambda: self._append_message(f"{icon} ALERTE", message, tag))

    def _on_close(self):
        """Ferme le widget."""
        self._stop_event.set()
        if self.root:
            self.root.destroy()
            self.root = None

    def close(self):
        """Ferme proprement le widget."""
        self._stop_event.set()
        if self.root:
            try:
                self.root.destroy()
                self.root = None
            except Exception:
                pass

    def run_thread(self):
        """Lance le widget dans un thread daemon (mode sans master)."""
        import threading
        t = threading.Thread(target=self.run, daemon=True)
        t.start()

    def run(self):
        """Lance l'interface graphique (bloque jusqu'a fermeture)."""
        self._build_ui()
        self.root.mainloop()


# ─── Test autonome ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    widget = TUSSIWidget()
    widget.run()
