"""
TUSSI - Interface Graphique Complète (Fenêtre avec onglets)
============================================================
Fenêtre principale avec onglets :
  [💬 Chat]  [📊 Moniteur]  [🧠 Mémoire]  [⚙️ Paramètres]

Compatible Windows (tkinter natif, pas de dépendances externes).
"""

import threading
import tkinter as tk
from tkinter import scrolledtext, ttk, messagebox, filedialog
from datetime import datetime
from pathlib import Path
import json
import sys


class TUSSIFullWindow:
    """Interface graphique complète de TUSSI avec onglets."""

    # ─── Couleurs ──────────────────────────────────────────────────────────
    BG_MAIN     = "#0D1117"
    BG_PANEL    = "#161B22"
    BG_CARD     = "#21262D"
    BG_INPUT    = "#21262D"
    COLOR_TUSSI = "#58A6FF"
    COLOR_USER  = "#3FB950"
    COLOR_ALERT = "#F85149"
    COLOR_WARN  = "#E3B341"
    COLOR_TEXT  = "#C9D1D9"
    COLOR_SUB   = "#6E7681"
    COLOR_SEP   = "#30363D"
    FONT        = ("Consolas", 10)
    FONT_BOLD   = ("Consolas", 10, "bold")
    FONT_TITLE  = ("Consolas", 13, "bold")
    FONT_SMALL  = ("Consolas", 8)
    FONT_MONO   = ("Courier New", 9)

    def __init__(self, tussi_instance=None, master=None, icon_path=None):
        self.tussi      = tussi_instance
        self.master     = master
        self.icon_path  = icon_path
        self.root       = None
        self._stop_event        = threading.Event()
        self._monitor_after_id  = None
        self._input_history     = []
        self._hist_idx          = -1
        # Construire immédiatement si master fourni (thread principal)
        if master is not None:
            self._build_ui()

    # ══════════════════════════════════════════════════════════════════════
    #  Construction UI
    # ══════════════════════════════════════════════════════════════════════

    def _build_ui(self):
        # Utiliser Toplevel si un master tkinter existe déjà
        if self.master is not None:
            self.root = tk.Toplevel(self.master)
        else:
            self.root = tk.Tk()

        self.root.title("TUSSI — Assistant IA Personnel")
        self.root.configure(bg=self.BG_MAIN)
        self.root.minsize(800, 550)

        # Centrer la fenêtre
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x  = (sw - 1050) // 2
        y  = (sh - 720) // 2
        self.root.geometry("1050x720+{}+{}".format(x, y))
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # Icone
        if self.icon_path:
            try:
                from PIL import Image, ImageTk
                img   = Image.open(self.icon_path).resize((32, 32))
                photo = ImageTk.PhotoImage(img)
                self.root.iconphoto(True, photo)
                self._icon_ref = photo
            except Exception:
                try:
                    self.root.iconbitmap(self.icon_path)
                except Exception:
                    pass

        self._build_header()
        self._build_tabs()
        self._build_statusbar()

        # Démarrer le rafraîchissement des ressources
        self._schedule_monitor_update()

    # ─── En-tête ────────────────────────────────────────────────────────
    def _build_header(self):
        header = tk.Frame(self.root, bg=self.BG_MAIN, pady=8)
        header.pack(fill="x", padx=15)

        logo_canvas = self._make_logo(header, size=48)
        logo_canvas.pack(side="left", padx=(0, 12))

        title_col = tk.Frame(header, bg=self.BG_MAIN)
        title_col.pack(side="left", fill="x", expand=True)

        tk.Label(title_col, text="TUSSI", font=self.FONT_TITLE,
                 fg=self.COLOR_TUSSI, bg=self.BG_MAIN).pack(anchor="w")
        tk.Label(title_col,
                 text="Technologies Universelles pour les Systèmes Stratégiques et Intelligentes",
                 font=self.FONT_SMALL, fg=self.COLOR_SUB, bg=self.BG_MAIN).pack(anchor="w")

        # Indicateur de ressources dans le header (compact)
        right = tk.Frame(header, bg=self.BG_MAIN)
        right.pack(side="right")
        self.lbl_cpu  = tk.Label(right, text="CPU: --%", font=self.FONT_SMALL,
                                  fg=self.COLOR_SUB, bg=self.BG_MAIN)
        self.lbl_ram  = tk.Label(right, text="RAM: --%", font=self.FONT_SMALL,
                                  fg=self.COLOR_SUB, bg=self.BG_MAIN)
        self.lbl_disk = tk.Label(right, text="Disque: --%", font=self.FONT_SMALL,
                                  fg=self.COLOR_SUB, bg=self.BG_MAIN)
        self.lbl_cpu.pack(anchor="e")
        self.lbl_ram.pack(anchor="e")
        self.lbl_disk.pack(anchor="e")

        tk.Frame(self.root, height=1, bg=self.COLOR_SEP).pack(fill="x", padx=10)

    def _make_logo(self, parent, size=48) -> tk.Canvas:
        """Dessine le logo T bleu avec circuits."""
        c = tk.Canvas(parent, width=size, height=size,
                      bg=self.BG_MAIN, highlightthickness=0)
        s = size / 48  # facteur d'échelle
        # Barre horizontale du T
        c.create_rectangle(5*s, 5*s, 43*s, 14*s, fill=self.COLOR_TUSSI, outline="")
        # Barre verticale du T
        c.create_rectangle(20*s, 14*s, 28*s, 43*s, fill=self.COLOR_TUSSI, outline="")
        # Circuits — droite
        c.create_line(43*s, 9*s, 48*s, 9*s,   fill=self.COLOR_TUSSI, width=max(1, int(2*s)))
        c.create_line(48*s, 9*s, 48*s, 24*s,  fill=self.COLOR_TUSSI, width=max(1, int(2*s)))
        c.create_oval(46*s, 22*s, 50*s, 26*s, fill=self.COLOR_TUSSI, outline="")
        # Circuits — gauche
        c.create_line(5*s, 9*s, 0, 9*s,       fill=self.COLOR_TUSSI, width=max(1, int(2*s)))
        c.create_line(0,   9*s, 0, 30*s,       fill=self.COLOR_TUSSI, width=max(1, int(2*s)))
        c.create_oval(-2*s, 28*s, 2*s, 32*s,  fill=self.COLOR_TUSSI, outline="")
        # Circuit — bas
        c.create_line(24*s, 43*s, 24*s, 48*s, fill=self.COLOR_TUSSI, width=max(1, int(2*s)))
        c.create_oval(22*s, 46*s, 26*s, 50*s, fill=self.COLOR_TUSSI, outline="")
        return c

    # ─── Onglets ─────────────────────────────────────────────────────────
    def _build_tabs(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook",           background=self.BG_MAIN, borderwidth=0)
        style.configure("TNotebook.Tab",
                        background=self.BG_CARD, foreground=self.COLOR_SUB,
                        font=self.FONT, padding=[14, 6])
        style.map("TNotebook.Tab",
                  background=[("selected", self.BG_PANEL)],
                  foreground=[("selected", self.COLOR_TUSSI)])

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=6)

        self._tab_chat()
        self._tab_monitor()
        self._tab_memory()
        self._tab_settings()

    # ══════════════════════════════════════════════════════════════════════
    #  ONGLET 1 — CHAT
    # ══════════════════════════════════════════════════════════════════════
    def _tab_chat(self):
        frame = tk.Frame(self.notebook, bg=self.BG_PANEL)
        self.notebook.add(frame, text="  💬 Chat  ")

        # Zone chat
        chat_outer = tk.Frame(frame, bg=self.BG_PANEL)
        chat_outer.pack(fill="both", expand=True, padx=8, pady=(8, 4))

        self.chat_display = scrolledtext.ScrolledText(
            chat_outer, wrap=tk.WORD, font=self.FONT,
            bg=self.BG_MAIN, fg=self.COLOR_TEXT,
            insertbackground=self.COLOR_TUSSI,
            relief="flat", bd=0, padx=10, pady=10,
            state="disabled"
        )
        self.chat_display.pack(fill="both", expand=True)

        # Tags
        self.chat_display.tag_configure("tussi_name", foreground=self.COLOR_TUSSI, font=self.FONT_BOLD)
        self.chat_display.tag_configure("user_name",  foreground=self.COLOR_USER,  font=self.FONT_BOLD)
        self.chat_display.tag_configure("tussi_text", foreground=self.COLOR_TEXT)
        self.chat_display.tag_configure("user_text",  foreground=self.COLOR_TEXT)
        self.chat_display.tag_configure("system",     foreground=self.COLOR_SUB,   font=self.FONT_SMALL)
        self.chat_display.tag_configure("alert",      foreground=self.COLOR_ALERT)
        self.chat_display.tag_configure("time",       foreground=self.COLOR_SUB,   font=self.FONT_SMALL)

        tk.Frame(frame, height=1, bg=self.COLOR_SEP).pack(fill="x", padx=8)

        # Barre du sujet actuel
        topic_bar = tk.Frame(frame, bg=self.BG_CARD, pady=3)
        topic_bar.pack(fill="x", padx=8)
        tk.Label(topic_bar, text="Sujet :", font=self.FONT_SMALL,
                 fg=self.COLOR_SUB, bg=self.BG_CARD).pack(side="left", padx=6)
        self.lbl_topic = tk.Label(topic_bar, text="général", font=self.FONT_SMALL,
                                   fg=self.COLOR_TUSSI, bg=self.BG_CARD)
        self.lbl_topic.pack(side="left")

        # Zone de saisie
        input_bar = tk.Frame(frame, bg=self.BG_INPUT, pady=6)
        input_bar.pack(fill="x", padx=8, pady=(3, 8))

        self.input_var = tk.StringVar()
        self.input_field = tk.Entry(
            input_bar, textvariable=self.input_var,
            font=self.FONT, bg=self.BG_INPUT, fg=self.COLOR_TEXT,
            insertbackground=self.COLOR_TUSSI,
            relief="flat", bd=0
        )
        self.input_field.pack(side="left", fill="x", expand=True, padx=(10, 6))
        self.input_field.bind("<Return>", self._on_send)
        self.input_field.bind("<Up>",     self._hist_up)
        self.input_field.bind("<Down>",   self._hist_down)

        tk.Button(
            input_bar, text="Envoyer ➤", font=self.FONT_BOLD,
            fg=self.BG_MAIN, bg=self.COLOR_TUSSI, bd=0, cursor="hand2",
            padx=12, pady=4, relief="flat",
            command=self._on_send
        ).pack(side="right", padx=(0, 10))

        # Historique saisie
        self._input_history = []
        self._hist_idx = -1

        # Message de bienvenue
        self._append("TUSSI", "Bonjour ! Je suis TUSSI, votre assistant IA local.\n"
                     "Je tourne sur le modèle Falcon-7B-Instruct, optimisé pour le multilingue.\n"
                     "Tapez 'aide' pour voir toutes mes capacités.", "tussi")
        self._append("SYSTÈME", "Interface complète active — Widget flottant disponible via la barre système.", "system")

    def _append(self, sender: str, message: str, kind: str = "tussi"):
        """Ajoute un message dans le chat."""
        if not self.root:
            return
        try:
            if not self.root.winfo_exists():
                return
        except Exception:
            return
        self.chat_display.config(state="normal")
        t = datetime.now().strftime("%H:%M:%S")
        self.chat_display.insert("end", f" {t}  ", "time")
        if kind == "tussi":
            self.chat_display.insert("end", "TUSSI  ", "tussi_name")
            self.chat_display.insert("end", message + "\n\n", "tussi_text")
        elif kind == "user":
            self.chat_display.insert("end", f"{sender}  ", "user_name")
            self.chat_display.insert("end", message + "\n\n", "user_text")
        elif kind == "system":
            self.chat_display.insert("end", f"[{sender}]  {message}\n\n", "system")
        elif kind == "alert":
            self.chat_display.insert("end", f"🚨 ALERTE  {message}\n\n", "alert")
        self.chat_display.config(state="disabled")
        self.chat_display.see("end")

    def _on_send(self, event=None):
        text = self.input_var.get().strip()
        if not text:
            return
        username = self.tussi.username if self.tussi else "Vous"
        self._append(username, text, "user")
        self._input_history.insert(0, text)
        self._hist_idx = -1
        self.input_var.set("")

        # Mettre à jour le sujet dans la barre
        if self.tussi and hasattr(self.tussi, "current_topic"):
            self.lbl_topic.config(text=self.tussi.current_topic)

        def process():
            try:
                if self.tussi:
                    response = self.tussi.reply(text)
                else:
                    response = "[Mode demo] Vous avez dit : {}".format(text)
                if not response:
                    response = "..."
            except Exception as e:
                response = "Erreur : {}".format(e)
            if self.root:
                self.root.after(0, lambda r=response: self._append("TUSSI", r, "tussi"))

        threading.Thread(target=process, daemon=True).start()

    def _hist_up(self, event=None):
        if self._input_history:
            self._hist_idx = min(self._hist_idx + 1, len(self._input_history) - 1)
            self.input_var.set(self._input_history[self._hist_idx])

    def _hist_down(self, event=None):
        self._hist_idx = max(self._hist_idx - 1, -1)
        self.input_var.set("" if self._hist_idx == -1 else self._input_history[self._hist_idx])

    # ══════════════════════════════════════════════════════════════════════
    #  ONGLET 2 — MONITEUR SYSTÈME
    # ══════════════════════════════════════════════════════════════════════
    def _tab_monitor(self):
        frame = tk.Frame(self.notebook, bg=self.BG_PANEL)
        self.notebook.add(frame, text="  📊 Moniteur  ")

        tk.Label(frame, text="Ressources système en temps réel",
                 font=self.FONT_BOLD, fg=self.COLOR_TUSSI, bg=self.BG_PANEL
                 ).pack(pady=(10, 6))

        cards = tk.Frame(frame, bg=self.BG_PANEL)
        cards.pack(fill="x", padx=12, pady=4)
        cards.columnconfigure((0, 1, 2), weight=1)

        # ── Carte CPU ─────────────────────────────────────────────────────
        cpu_card = self._make_card(cards, "🖥️  CPU")
        cpu_card.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
        self.cpu_bar    = self._add_progressbar(cpu_card)
        self.cpu_lbl    = self._add_card_label(cpu_card, "Usage : -- %")
        self.cpu_freq   = self._add_card_label(cpu_card, "Fréquence : --")
        self.cpu_cores  = self._add_card_label(cpu_card, "Cœurs : --")
        self.cpu_temp   = self._add_card_label(cpu_card, "Temp. : --")

        # ── Carte RAM ─────────────────────────────────────────────────────
        ram_card = self._make_card(cards, "💾 RAM")
        ram_card.grid(row=0, column=1, padx=5, pady=5, sticky="nsew")
        self.ram_bar    = self._add_progressbar(ram_card)
        self.ram_lbl    = self._add_card_label(ram_card, "Usage : -- %")
        self.ram_used   = self._add_card_label(ram_card, "Utilisée : --")
        self.ram_free   = self._add_card_label(ram_card, "Libre : --")
        self.swap_lbl   = self._add_card_label(ram_card, "Swap : --")

        # ── Carte Disque ──────────────────────────────────────────────────
        disk_card = self._make_card(cards, "💿 Disque (C:)")
        disk_card.grid(row=0, column=2, padx=5, pady=5, sticky="nsew")
        self.disk_bar   = self._add_progressbar(disk_card)
        self.disk_lbl   = self._add_card_label(disk_card, "Usage : -- %")
        self.disk_used  = self._add_card_label(disk_card, "Utilisé : --")
        self.disk_free  = self._add_card_label(disk_card, "Libre : --")
        self.disk_total = self._add_card_label(disk_card, "Total : --")

        # ── Réseau + Processus ────────────────────────────────────────────
        bottom = tk.Frame(frame, bg=self.BG_PANEL)
        bottom.pack(fill="both", expand=True, padx=12, pady=4)
        bottom.columnconfigure(0, weight=1)
        bottom.columnconfigure(1, weight=2)

        net_card = self._make_card(bottom, "🌐 Réseau")
        net_card.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
        self.net_sent = self._add_card_label(net_card, "Envoyé : --")
        self.net_recv = self._add_card_label(net_card, "Reçu : --")
        self.net_err  = self._add_card_label(net_card, "Erreurs : --")

        proc_card = self._make_card(bottom, "⚡ Top Processus (CPU)")
        proc_card.grid(row=0, column=1, padx=5, pady=5, sticky="nsew")
        self.proc_text = tk.Text(
            proc_card, font=self.FONT_MONO, bg=self.BG_MAIN, fg=self.COLOR_TEXT,
            relief="flat", bd=0, height=6, state="disabled"
        )
        self.proc_text.pack(fill="both", expand=True, padx=6, pady=4)

        # Zone alertes
        alert_card = self._make_card(frame, "🚨 Alertes système")
        alert_card.pack(fill="x", padx=12, pady=(0, 8))
        self.alert_text = tk.Text(
            alert_card, font=self.FONT_SMALL, bg=self.BG_MAIN,
            fg=self.COLOR_ALERT, relief="flat", bd=0, height=3, state="disabled"
        )
        self.alert_text.pack(fill="x", padx=6, pady=4)

    def _make_card(self, parent, title: str) -> tk.Frame:
        card = tk.Frame(parent, bg=self.BG_CARD, bd=0, padx=8, pady=8)
        tk.Label(card, text=title, font=self.FONT_BOLD,
                 fg=self.COLOR_TUSSI, bg=self.BG_CARD).pack(anchor="w", pady=(0, 4))
        tk.Frame(card, height=1, bg=self.COLOR_SEP).pack(fill="x", pady=(0, 6))
        return card

    def _add_progressbar(self, parent) -> ttk.Progressbar:
        style = ttk.Style()
        style.configure("TUSSI.Horizontal.TProgressbar",
                        troughcolor=self.BG_MAIN,
                        background=self.COLOR_TUSSI,
                        borderwidth=0, thickness=12)
        bar = ttk.Progressbar(parent, style="TUSSI.Horizontal.TProgressbar",
                               orient="horizontal", length=180, mode="determinate")
        bar.pack(fill="x", pady=(0, 6))
        return bar

    def _add_card_label(self, parent, text: str) -> tk.Label:
        lbl = tk.Label(parent, text=text, font=self.FONT_SMALL,
                       fg=self.COLOR_TEXT, bg=self.BG_CARD, anchor="w")
        lbl.pack(fill="x")
        return lbl

    def _schedule_monitor_update(self):
        """Planifie la mise à jour des ressources toutes les 3 secondes."""
        self._update_monitor()
        if self.root and not self._stop_event.is_set():
            self._monitor_after_id = self.root.after(3000, self._schedule_monitor_update)

    def _update_monitor(self):
        """Met à jour toutes les métriques système."""
        try:
            import psutil

            # ── CPU ──────────────────────────────────────────────────────
            cpu_pct = psutil.cpu_percent(interval=None)
            cpu_color = self.COLOR_ALERT if cpu_pct > 90 else (
                        self.COLOR_WARN  if cpu_pct > 75 else self.COLOR_TUSSI)
            self.cpu_bar["value"] = cpu_pct
            self.cpu_lbl.config(text=f"Usage : {cpu_pct:.1f} %", fg=cpu_color)
            freq = psutil.cpu_freq()
            if freq:
                self.cpu_freq.config(text=f"Fréquence : {freq.current:.0f} MHz")
            cores_p = psutil.cpu_count(logical=False)
            cores_l = psutil.cpu_count(logical=True)
            self.cpu_cores.config(text=f"Cœurs : {cores_p} physiques / {cores_l} logiques")
            try:
                temps = psutil.sensors_temperatures()
                if temps:
                    t_val = list(temps.values())[0][0].current
                    self.cpu_temp.config(text=f"Temp. : {t_val:.1f}°C")
            except Exception:
                self.cpu_temp.config(text="Temp. : N/A")

            # ── RAM ───────────────────────────────────────────────────────
            vm = psutil.virtual_memory()
            ram_color = self.COLOR_ALERT if vm.percent > 90 else (
                        self.COLOR_WARN  if vm.percent > 80 else self.COLOR_TUSSI)
            self.ram_bar["value"] = vm.percent
            self.ram_lbl.config(text=f"Usage : {vm.percent:.1f} %", fg=ram_color)
            self.ram_used.config(text=f"Utilisée : {vm.used/1e9:.2f} Go")
            self.ram_free.config(text=f"Libre : {vm.available/1e9:.2f} Go")
            sw = psutil.swap_memory()
            self.swap_lbl.config(text=f"Swap : {sw.used/1e9:.2f} / {sw.total/1e9:.2f} Go")

            # ── Disque (C: sur Windows) ───────────────────────────────────
            disk_path = "C:\\" if sys.platform == "win32" else "/"
            try:
                du = psutil.disk_usage(disk_path)
                disk_color = self.COLOR_ALERT if du.percent > 95 else (
                             self.COLOR_WARN  if du.percent > 85 else self.COLOR_TUSSI)
                self.disk_bar["value"] = du.percent
                self.disk_lbl.config(text=f"Usage : {du.percent:.1f} %", fg=disk_color)
                self.disk_used.config(text=f"Utilisé : {du.used/1e9:.2f} Go")
                self.disk_free.config(text=f"Libre : {du.free/1e9:.2f} Go")
                self.disk_total.config(text=f"Total : {du.total/1e9:.2f} Go")
            except Exception:
                pass

            # ── Réseau ────────────────────────────────────────────────────
            net = psutil.net_io_counters()
            self.net_sent.config(text=f"Envoyé : {net.bytes_sent/1e6:.1f} Mo")
            self.net_recv.config(text=f"Reçu : {net.bytes_recv/1e6:.1f} Mo")
            self.net_err.config(text=f"Erreurs : {net.errin + net.errout}")

            # ── Top processus ─────────────────────────────────────────────
            procs = sorted(
                [p.info for p in psutil.process_iter(["name", "cpu_percent", "memory_percent"])
                 if p.info["cpu_percent"] is not None],
                key=lambda x: x["cpu_percent"], reverse=True
            )[:8]
            self.proc_text.config(state="normal")
            self.proc_text.delete("1.0", "end")
            header_line = f"{'NOM':<28} {'CPU':>6}  {'RAM':>6}\n"
            self.proc_text.insert("end", header_line)
            self.proc_text.insert("end", "─" * 44 + "\n")
            for p in procs:
                line = f"{p['name'][:27]:<28} {p['cpu_percent']:>5.1f}%  {p['memory_percent']:>5.1f}%\n"
                self.proc_text.insert("end", line)
            self.proc_text.config(state="disabled")

            # ── Header compact ────────────────────────────────────────────
            self.lbl_cpu.config(text=f"CPU: {cpu_pct:.0f}%",  fg=cpu_color)
            self.lbl_ram.config(text=f"RAM: {vm.percent:.0f}%", fg=ram_color)
            try:
                self.lbl_disk.config(text=f"Disque: {du.percent:.0f}%", fg=disk_color)
            except Exception:
                pass

            # ── Alertes ───────────────────────────────────────────────────
            alerts = []
            if cpu_pct > 90:  alerts.append(f"🚨 CPU critique : {cpu_pct:.0f}%")
            elif cpu_pct > 75: alerts.append(f"⚠️  CPU élevé : {cpu_pct:.0f}%")
            if vm.percent > 90: alerts.append(f"🚨 RAM critique : {vm.percent:.0f}%")
            elif vm.percent > 80: alerts.append(f"⚠️  RAM élevée : {vm.percent:.0f}%")
            try:
                if du.percent > 95: alerts.append(f"🚨 Disque C: critique : {du.percent:.0f}%")
                elif du.percent > 85: alerts.append(f"⚠️  Disque C: presque plein : {du.percent:.0f}%")
            except Exception:
                pass
            self.alert_text.config(state="normal")
            self.alert_text.delete("1.0", "end")
            if alerts:
                self.alert_text.insert("end", "\n".join(alerts))
            else:
                self.alert_text.insert("end", "✅  Aucune alerte — Toutes les ressources sont dans les limites normales.")
                self.alert_text.tag_add("ok", "1.0", "end")
                self.alert_text.tag_configure("ok", foreground=self.COLOR_USER)
            self.alert_text.config(state="disabled")

        except ImportError:
            pass
        except Exception:
            pass

    # ══════════════════════════════════════════════════════════════════════
    #  ONGLET 3 — MÉMOIRE
    # ══════════════════════════════════════════════════════════════════════
    def _tab_memory(self):
        frame = tk.Frame(self.notebook, bg=self.BG_PANEL)
        self.notebook.add(frame, text="  🧠 Mémoire  ")

        tk.Label(frame, text="Historique et mémoire de TUSSI",
                 font=self.FONT_BOLD, fg=self.COLOR_TUSSI, bg=self.BG_PANEL
                 ).pack(pady=(10, 6))

        panes = tk.PanedWindow(frame, orient="horizontal",
                               bg=self.BG_PANEL, sashwidth=4)
        panes.pack(fill="both", expand=True, padx=8, pady=4)

        # ── Panneau gauche : sujets ───────────────────────────────────────
        left = tk.Frame(panes, bg=self.BG_CARD, padx=6, pady=6)
        panes.add(left, minsize=200)
        tk.Label(left, text="📂 Sujets mémorisés", font=self.FONT_BOLD,
                 fg=self.COLOR_TUSSI, bg=self.BG_CARD).pack(anchor="w")
        tk.Frame(left, height=1, bg=self.COLOR_SEP).pack(fill="x", pady=4)

        self.topic_listbox = tk.Listbox(
            left, font=self.FONT, bg=self.BG_MAIN, fg=self.COLOR_TEXT,
            selectbackground=self.COLOR_TUSSI, selectforeground=self.BG_MAIN,
            relief="flat", bd=0, activestyle="none"
        )
        self.topic_listbox.pack(fill="both", expand=True)
        self.topic_listbox.bind("<<ListboxSelect>>", self._on_topic_select)

        tk.Button(left, text="↻ Rafraîchir", font=self.FONT_SMALL,
                  fg=self.COLOR_TUSSI, bg=self.BG_CARD, bd=0, cursor="hand2",
                  command=self._load_topics).pack(pady=4)

        # ── Panneau droit : contenu ────────────────────────────────────────
        right = tk.Frame(panes, bg=self.BG_PANEL, padx=6, pady=6)
        panes.add(right, minsize=400)
        tk.Label(right, text="📋 Contenu du sujet sélectionné", font=self.FONT_BOLD,
                 fg=self.COLOR_TUSSI, bg=self.BG_PANEL).pack(anchor="w")
        tk.Frame(right, height=1, bg=self.COLOR_SEP).pack(fill="x", pady=4)

        self.memory_display = scrolledtext.ScrolledText(
            right, font=self.FONT, bg=self.BG_MAIN, fg=self.COLOR_TEXT,
            relief="flat", bd=0, padx=8, pady=8, state="disabled"
        )
        self.memory_display.pack(fill="both", expand=True)

        self._load_topics()

    def _load_topics(self):
        """Charge la liste des sujets mémorisés."""
        self.topic_listbox.delete(0, "end")
        if self.tussi and hasattr(self.tussi, "memory"):
            topics = self.tussi.memory.list_topics()
            for t in topics:
                self.topic_listbox.insert("end", f"  {t}")
        else:
            self.topic_listbox.insert("end", "  (Aucun sujet mémorisé)")

    def _on_topic_select(self, event=None):
        """Affiche le résumé du sujet sélectionné."""
        sel = self.topic_listbox.curselection()
        if not sel:
            return
        topic = self.topic_listbox.get(sel[0]).strip()
        self.memory_display.config(state="normal")
        self.memory_display.delete("1.0", "end")
        if self.tussi and hasattr(self.tussi, "memory"):
            summary = self.tussi.memory.get_topic_summary(topic)
            recent  = self.tussi.memory.get_recent_history_summary(limit=10)
            self.memory_display.insert("end", f"Sujet : {topic}\n\n", )
            self.memory_display.insert("end", summary or "(Aucun résumé disponible)")
            self.memory_display.insert("end", f"\n\n{'─'*40}\n\n{recent}")
        self.memory_display.config(state="disabled")

    # ══════════════════════════════════════════════════════════════════════
    #  ONGLET 4 — PARAMÈTRES
    # ══════════════════════════════════════════════════════════════════════
    def _tab_settings(self):
        frame = tk.Frame(self.notebook, bg=self.BG_PANEL)
        self.notebook.add(frame, text="  ⚙️ Paramètres  ")

        tk.Label(frame, text="Configuration de TUSSI",
                 font=self.FONT_BOLD, fg=self.COLOR_TUSSI, bg=self.BG_PANEL
                 ).pack(pady=(10, 6))

        # Charger le config.json
        config_path = Path(__file__).parent.parent / "config.json"
        config_data = {}
        if config_path.exists():
            with open(config_path, encoding="utf-8") as f:
                config_data = json.load(f)

        canvas = tk.Canvas(frame, bg=self.BG_PANEL, highlightthickness=0)
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        inner = tk.Frame(canvas, bg=self.BG_PANEL)
        canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

        self._settings_vars = {}
        row = 0
        for key, value in config_data.items():
            tk.Label(inner, text=key, font=self.FONT_BOLD, fg=self.COLOR_TUSSI,
                     bg=self.BG_PANEL, width=28, anchor="w").grid(
                row=row, column=0, padx=15, pady=4, sticky="w")

            if isinstance(value, bool):
                var = tk.BooleanVar(value=value)
                tk.Checkbutton(inner, variable=var, bg=self.BG_PANEL,
                               fg=self.COLOR_TEXT, selectcolor=self.BG_CARD,
                               activebackground=self.BG_PANEL).grid(
                    row=row, column=1, padx=10, sticky="w")
            else:
                var = tk.StringVar(value=str(value))
                tk.Entry(inner, textvariable=var, font=self.FONT,
                         bg=self.BG_CARD, fg=self.COLOR_TEXT,
                         insertbackground=self.COLOR_TUSSI,
                         relief="flat", bd=0, width=40).grid(
                    row=row, column=1, padx=10, pady=4, sticky="w")

            self._settings_vars[key] = (var, type(value))
            row += 1

        # Bouton sauvegarder
        tk.Button(
            frame, text="💾  Sauvegarder la configuration",
            font=self.FONT_BOLD, fg=self.BG_MAIN, bg=self.COLOR_TUSSI,
            bd=0, cursor="hand2", padx=16, pady=6,
            command=self._save_settings
        ).pack(pady=12)

    def _save_settings(self):
        """Sauvegarde la configuration."""
        config_path = Path(__file__).parent.parent / "config.json"
        new_config = {}
        for key, (var, orig_type) in self._settings_vars.items():
            val = var.get()
            if orig_type == bool:
                new_config[key] = bool(val)
            elif orig_type == int:
                try:
                    new_config[key] = int(val)
                except ValueError:
                    new_config[key] = val
            elif orig_type == float:
                try:
                    new_config[key] = float(val)
                except ValueError:
                    new_config[key] = val
            else:
                new_config[key] = val
        try:
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(new_config, f, indent=2, ensure_ascii=False)
            messagebox.showinfo("TUSSI", "✅ Configuration sauvegardée !")
        except Exception as e:
            messagebox.showerror("TUSSI", f"❌ Erreur : {e}")

    # ─── Barre de statut ─────────────────────────────────────────────────
    def _build_statusbar(self):
        bar = tk.Frame(self.root, bg=self.BG_CARD, pady=3)
        bar.pack(fill="x", side="bottom")
        self.status_lbl = tk.Label(
            bar, text="🔵 TUSSI prêt  |  Modèle : mT5-small  |  Fenêtre + Widget actifs",
            font=self.FONT_SMALL, fg=self.COLOR_SUB, bg=self.BG_CARD, anchor="w"
        )
        self.status_lbl.pack(side="left", padx=10)

        try:
            import sys as _sys
            from pathlib import Path as _Path
            _sys.path.insert(0, str(_Path(__file__).parent.parent / ".c"))
            from keygen import get_expiry_date
            expiry = get_expiry_date()
            tk.Label(bar, text="Licence: {}".format(expiry), font=self.FONT_SMALL,
                     fg=self.COLOR_SUB, bg=self.BG_CARD).pack(side="right", padx=10)
        except Exception:
            pass

    # ─── Fermeture ───────────────────────────────────────────────────────
    def _on_close(self):
        self._stop_event.set()
        # Désactiver le callback d'alertes pour cette fenêtre
        if self.tussi and hasattr(self.tussi, "_gui_callback"):
            self.tussi._gui_callback = None
        if self._monitor_after_id and self.root:
            try:
                self.root.after_cancel(self._monitor_after_id)
            except Exception:
                pass
        if self.tussi and hasattr(self.tussi, "memory"):
            try:
                self.tussi.memory.save_profile()
            except Exception:
                pass
        if self.root:
            self.root.destroy()
            self.root = None

    def show_alert(self, message: str, level: str = "WARNING"):
        """Affiche une alerte dans le chat."""
        if self.root:
            kind = "alert" if level == "CRITICAL" else "system"
            icon = "🚨" if level == "CRITICAL" else "⚠️"
            self.root.after(0, lambda: self._append(f"{icon} ALERTE", message, kind))

    def close(self):
        """Ferme proprement la fenêtre."""
        self._stop_event.set()
        if self.root:
            try:
                self.root.destroy()
                self.root = None
            except Exception:
                pass

    def show_alert_msg(self, msg):
        """Affiche une alerte dans le chat. Ignore si la fenetre est fermee."""
        if self.root and self.root.winfo_exists():
            self._append("ALERTE", msg, "alert")

    def run(self):
        """Lance la fenêtre complète (mode sans master)."""
        self._build_ui()
        self.root.mainloop()


# ─── Test autonome ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    win = TUSSIFullWindow()
    win.run()
