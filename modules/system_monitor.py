"""
TUSSI - Moniteur Système en temps réel
========================================
Surveille en permanence :
  - CPU (usage %, température si disponible)
  - RAM (utilisée / totale)
  - Disque (espace libre / total pour chaque partition)
  - Réseau (débit entrant/sortant)
  - Processus actifs (et ceux qui consomment le plus)
  - Alertes automatiques en cas de surcharge ou de manque d'espace
"""

import os
import sys
import time
import threading
from datetime import datetime

try:
    import psutil
except ImportError:
    print("⚠️  psutil non installé. Exécutez : pip install psutil")
    psutil = None


class SystemMonitor:
    """
    Moniteur système pour TUSSI.
    Surveille les ressources et émet des alertes si nécessaire.
    """

    # Seuils d'alerte
    THRESHOLDS = {
        "cpu_warning": 75,  # % CPU → Avertissement
        "cpu_critical": 90,  # % CPU → Critique
        "ram_warning": 80,  # % RAM → Avertissement
        "ram_critical": 95,  # % RAM → Critique
        "disk_warning": 85,  # % Disque → Avertissement
        "disk_critical": 95,  # % Disque → Critique
        "temp_warning": 75,  # °C CPU → Avertissement
        "temp_critical": 90,  # °C CPU → Critique
    }

    def __init__(self):
        self._monitoring = False
        self._monitor_thread = None
        self._alert_callback = None
        self._last_alerts = {}  # Éviter les alertes répétitives

    def get_stats(self) -> dict:
        """
        Collecte toutes les statistiques système en une fois.

        Returns:
            Dictionnaire avec CPU, RAM, Disque, Réseau, Processus
        """
        if psutil is None:
            return {"error": "psutil non disponible"}

        stats = {
            "timestamp": datetime.now().isoformat(),
            "cpu": self._get_cpu_stats(),
            "ram": self._get_ram_stats(),
            "disks": self._get_disk_stats(),
            "network": self._get_network_stats(),
            "top_processes": self._get_top_processes(n=5),
            "alerts": [],
        }
        stats["alerts"] = self._check_alerts(stats)
        return stats

    def _get_cpu_stats(self) -> dict:
        """Statistiques CPU."""
        cpu = {
            "usage_percent": psutil.cpu_percent(interval=0.5),
            "cores_logical": psutil.cpu_count(logical=True),
            "cores_physical": psutil.cpu_count(logical=False),
            "frequency_mhz": None,
            "temperature_c": None,
        }
        # Fréquence
        freq = psutil.cpu_freq()
        if freq:
            cpu["frequency_mhz"] = round(freq.current, 1)

        # Température (Linux/macOS avec psutil)
        try:
            temps = psutil.sensors_temperatures()
            if temps:
                for name, entries in temps.items():
                    if entries:
                        cpu["temperature_c"] = round(entries[0].current, 1)
                        break
        except Exception:
            pass  # Non disponible sur tous les OS

        return cpu

    def _get_ram_stats(self) -> dict:
        """Statistiques RAM."""
        vm = psutil.virtual_memory()
        swap = psutil.swap_memory()
        return {
            "total_gb": round(vm.total / 1e9, 2),
            "used_gb": round(vm.used / 1e9, 2),
            "available_gb": round(vm.available / 1e9, 2),
            "usage_percent": vm.percent,
            "swap_total_gb": round(swap.total / 1e9, 2),
            "swap_used_gb": round(swap.used / 1e9, 2),
        }

    def _get_disk_stats(self) -> list[dict]:
        """Statistiques de tous les disques montés."""
        disks = []
        for partition in psutil.disk_partitions(all=False):
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                disks.append({
                    "device": partition.device,
                    "mountpoint": partition.mountpoint,
                    "filesystem": partition.fstype,
                    "total_gb": round(usage.total / 1e9, 2),
                    "used_gb": round(usage.used / 1e9, 2),
                    "free_gb": round(usage.free / 1e9, 2),
                    "usage_percent": usage.percent,
                })
            except PermissionError:
                pass  # Certains disques système sont protégés
        return disks

    def _get_network_stats(self) -> dict:
        """Statistiques réseau (trafic depuis le démarrage)."""
        net = psutil.net_io_counters()
        return {
            "bytes_sent_mb": round(net.bytes_sent / 1e6, 2),
            "bytes_recv_mb": round(net.bytes_recv / 1e6, 2),
            "packets_sent": net.packets_sent,
            "packets_recv": net.packets_recv,
            "errors_in": net.errin,
            "errors_out": net.errout,
        }

    def _get_top_processes(self, n: int = 5) -> list[dict]:
        """Retourne les N processus qui consomment le plus de CPU."""
        processes = []
        for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
            try:
                processes.append({
                    "pid": proc.info["pid"],
                    "name": proc.info["name"],
                    "cpu": proc.info["cpu_percent"],
                    "ram": round(proc.info["memory_percent"], 2),
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

        # Trier par CPU décroissant
        return sorted(processes, key=lambda p: p["cpu"], reverse=True)[:n]

    def _check_alerts(self, stats: dict) -> list[dict]:
        """Vérifie si des seuils sont dépassés et génère des alertes."""
        alerts = []
        now = time.time()

        def add_alert(key, level, message):
            # Éviter les alertes répétitives (cooldown 60s)
            last = self._last_alerts.get(key, 0)
            if now - last > 60:
                alerts.append({"level": level, "key": key, "message": message})
                self._last_alerts[key] = now

        # ── CPU ─────────────────────────────────────────────────────────────
        cpu_pct = stats["cpu"]["usage_percent"]
        if cpu_pct >= self.THRESHOLDS["cpu_critical"]:
            add_alert("cpu", "CRITICAL", f"CPU critique : {cpu_pct}% utilisé !")
        elif cpu_pct >= self.THRESHOLDS["cpu_warning"]:
            add_alert("cpu", "WARNING", f"CPU élevé : {cpu_pct}% utilisé")

        # ── Température CPU ──────────────────────────────────────────────────
        temp = stats["cpu"].get("temperature_c")
        if temp:
            if temp >= self.THRESHOLDS["temp_critical"]:
                add_alert("temp", "CRITICAL", f"Température CPU critique : {temp}°C !")
            elif temp >= self.THRESHOLDS["temp_warning"]:
                add_alert("temp", "WARNING", f"Température CPU élevée : {temp}°C")

        # ── RAM ──────────────────────────────────────────────────────────────
        ram_pct = stats["ram"]["usage_percent"]
        if ram_pct >= self.THRESHOLDS["ram_critical"]:
            add_alert("ram", "CRITICAL", f"RAM critique : {ram_pct}% utilisée !")
        elif ram_pct >= self.THRESHOLDS["ram_warning"]:
            add_alert("ram", "WARNING", f"RAM élevée : {ram_pct}% utilisée")

        # ── Disques ──────────────────────────────────────────────────────────
        for disk in stats["disks"]:
            disk_pct = disk["usage_percent"]
            key = f"disk_{disk['device']}"
            if disk_pct >= self.THRESHOLDS["disk_critical"]:
                add_alert(key, "CRITICAL",
                          f"Disque {disk['device']} critique : {disk_pct}% plein "
                          f"({disk['free_gb']} Go libres)")
            elif disk_pct >= self.THRESHOLDS["disk_warning"]:
                add_alert(key, "WARNING",
                          f"Disque {disk['device']} presque plein : {disk_pct}% "
                          f"({disk['free_gb']} Go libres)")

        return alerts

    def format_stats(self, stats: dict) -> str:
        """Formate les statistiques pour l'affichage en console."""
        if "error" in stats:
            return f"❌ Erreur : {stats['error']}"

        cpu = stats["cpu"]
        ram = stats["ram"]
        disks = stats["disks"]
        net = stats["network"]
        procs = stats["top_processes"]

        # Barre de progression ASCII
        def bar(pct, width=20):
            filled = int(width * pct / 100)
            return "█" * filled + "░" * (width - filled) + f" {pct:.1f}%"

        lines = [
            f"\n{'═' * 55}",
            f"  🔵 TUSSI - Moniteur Système ({stats['timestamp'][:19]})",
            f"{'═' * 55}",
            f"\n  🖥️  CPU",
            f"     Usage   : {bar(cpu['usage_percent'])}",
            f"     Cœurs   : {cpu['cores_physical']} physiques / {cpu['cores_logical']} logiques",
        ]
        if cpu["frequency_mhz"]:
            lines.append(f"     Fréquence: {cpu['frequency_mhz']} MHz")
        if cpu["temperature_c"]:
            lines.append(f"     Temp.    : {cpu['temperature_c']}°C")

        lines += [
            f"\n  💾 RAM",
            f"     Usage   : {bar(ram['usage_percent'])}",
            f"     Utilisée: {ram['used_gb']} Go / {ram['total_gb']} Go",
            f"     Libre   : {ram['available_gb']} Go",
        ]
        if ram["swap_total_gb"] > 0:
            lines.append(f"     Swap    : {ram['swap_used_gb']} / {ram['swap_total_gb']} Go")

        lines.append(f"\n  💿 Disques")
        for disk in disks:
            lines.append(f"     {disk['device']} ({disk['mountpoint']})")
            lines.append(f"       {bar(disk['usage_percent'])}")
            lines.append(f"       {disk['used_gb']} Go utilisés / {disk['total_gb']} Go total "
                         f"({disk['free_gb']} Go libres)")

        lines += [
            f"\n  🌐 Réseau",
            f"     Envoyé   : {net['bytes_sent_mb']} Mo",
            f"     Reçu     : {net['bytes_recv_mb']} Mo",
        ]

        lines.append(f"\n  ⚡ Top Processus (CPU)")
        for proc in procs[:3]:
            lines.append(f"     [{proc['pid']}] {proc['name'][:25]:<25} "
                         f"CPU: {proc['cpu']:5.1f}%  RAM: {proc['ram']:4.1f}%")

        # Alertes
        if stats["alerts"]:
            lines.append(f"\n  🚨 ALERTES")
            for alert in stats["alerts"]:
                icon = "🚨" if alert["level"] == "CRITICAL" else "⚠️"
                lines.append(f"     {icon} {alert['message']}")

        lines.append(f"\n{'═' * 55}")
        return "\n".join(lines)

    def start_background_monitoring(self, interval: int = 10, alert_callback=None):
        """
        Lance la surveillance en arrière-plan.

        Args:
            interval       : Secondes entre chaque relevé
            alert_callback : Fonction appelée en cas d'alerte (level, message)
        """
        if psutil is None:
            return

        self._alert_callback = alert_callback
        self._monitoring = True

        def monitor_loop():
            while self._monitoring:
                stats = self.get_stats()
                for alert in stats.get("alerts", []):
                    if self._alert_callback:
                        self._alert_callback(alert)
                time.sleep(interval)

        self._monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
        self._monitor_thread.start()

    def stop(self):
        """Arrête la surveillance en arrière-plan."""
        self._monitoring = False


# ─── Point d'entrée autonome ─────────────────────────────────────────────────
if __name__ == "__main__":
    monitor = SystemMonitor()
    print("TUSSI - Moniteur Système (Ctrl+C pour quitter)\n")
    interval = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    try:
        while True:
            stats = monitor.get_stats()
            print(monitor.format_stats(stats))
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\n👋 Moniteur arrêté.")
