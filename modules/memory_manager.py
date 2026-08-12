"""
TUSSI - Gestionnaire de mémoire et historique
==============================================
Gère la mémoire à long terme de TUSSI :
  - Sauvegarde les conversations par sujet
  - Mémorise les informations importantes sur l'utilisateur
  - Permet de retrouver le contexte d'une conversation précédente
  - Apprend les préférences de l'utilisateur
"""

import os
import json
from pathlib import Path
from datetime import datetime


class MemoryManager:
    """Gère la mémoire persistante de TUSSI."""

    def __init__(self, history_dir: Path):
        self.history_dir = Path(history_dir)
        self.chats_dir = self.history_dir / "chats"
        self.knowledge_dir = self.history_dir / "knowledge"
        self.chats_dir.mkdir(parents=True, exist_ok=True)
        self.knowledge_dir.mkdir(parents=True, exist_ok=True)
        self.user_profile_file = self.knowledge_dir / "user_profile.json"
        self.topics_index_file = self.knowledge_dir / "topics_index.json"
        self._load_profile()

    def _load_profile(self):
        """Charge le profil utilisateur."""
        if self.user_profile_file.exists():
            with open(self.user_profile_file, encoding="utf-8") as f:
                self.user_profile = json.load(f)
        else:
            self.user_profile = {
                "username": None,
                "preferred_language": "fr",
                "interests": [],
                "frequent_topics": {},
                "known_facts": [],
                "last_seen": None,
            }

    def save_profile(self):
        """Sauvegarde le profil utilisateur."""
        self.user_profile["last_seen"] = datetime.now().isoformat()
        with open(self.user_profile_file, "w", encoding="utf-8") as f:
            json.dump(self.user_profile, f, indent=2, ensure_ascii=False)

    def get_username(self) -> str | None:
        """Retourne le nom de l'utilisateur si mémorisé."""
        return self.user_profile.get("username")

    def set_username(self, name: str):
        """Mémorise le nom de l'utilisateur."""
        self.user_profile["username"] = name
        self.save_profile()

    def save_message(self, entry: dict):
        """
        Sauvegarde un message dans l'historique.

        Args:
            entry : {timestamp, topic, user, tussi}
        """
        topic = entry.get("topic", "général").replace("/", "_").replace("\\", "_")
        date_str = datetime.now().strftime("%Y-%m-%d")
        chat_file = self.chats_dir / f"{date_str}_{topic}.json"

        # Charger ou créer le fichier de chat du jour
        if chat_file.exists():
            with open(chat_file, encoding="utf-8") as f:
                chat_data = json.load(f)
        else:
            chat_data = {"topic": topic, "date": date_str, "messages": []}

        chat_data["messages"].append(entry)

        with open(chat_file, "w", encoding="utf-8") as f:
            json.dump(chat_data, f, indent=2, ensure_ascii=False)

        # Mettre à jour l'index des sujets
        self._update_topics_index(topic)

    def _update_topics_index(self, topic: str):
        """Met à jour l'index des sujets abordés."""
        if self.topics_index_file.exists():
            with open(self.topics_index_file, encoding="utf-8") as f:
                index = json.load(f)
        else:
            index = {}

        index[topic] = index.get(topic, 0) + 1

        with open(self.topics_index_file, "w", encoding="utf-8") as f:
            json.dump(index, f, indent=2, ensure_ascii=False)

    def save_session(self, session_log: list, topic: str):
        """Sauvegarde une session complète."""
        for entry in session_log:
            self.save_message(entry)
        self.save_profile()

    def get_recent_history_summary(self, limit: int = 5) -> str:
        """Retourne un résumé des dernières conversations."""
        chat_files = sorted(self.chats_dir.glob("*.json"), reverse=True)[:limit]
        if not chat_files:
            return "Aucune conversation mémorisée."

        lines = ["📚 Dernières conversations :"]
        for chat_file in chat_files:
            with open(chat_file, encoding="utf-8") as f:
                data = json.load(f)
            msgs = data.get("messages", [])
            count = len(msgs)
            topic = data.get("topic", "?")
            date = data.get("date", "?")
            first_msg = msgs[0]["user"][:60] + "..." if msgs else ""
            lines.append(f"\n  📂 {date} | Sujet: {topic} ({count} messages)")
            if first_msg:
                lines.append(f"     Début: \"{first_msg}\"")

        return "\n".join(lines)

    def get_topic_summary(self, topic: str) -> str:
        """
        Retourne un résumé du contexte mémorisé pour un sujet.
        Utile pour rappeler à TUSSI ce qui a été discuté avant.
        """
        topic_clean = topic.replace("/", "_").replace("\\", "_")
        topic_files = sorted(self.chats_dir.glob(f"*_{topic_clean}.json"), reverse=True)[:3]

        if not topic_files:
            return ""

        summaries = []
        for f_path in topic_files:
            with open(f_path, encoding="utf-8") as f:
                data = json.load(f)
            msgs = data.get("messages", [])
            # Prendre les 3 derniers échanges de chaque fichier
            for msg in msgs[-3:]:
                summaries.append(f"User: {msg['user'][:100]} | TUSSI: {msg['tussi'][:100]}")

        return " | ".join(summaries[-5:])  # Max 5 résumés

    def list_topics(self) -> list[str]:
        """Liste tous les sujets mémorisés triés par fréquence."""
        if not self.topics_index_file.exists():
            return []
        with open(self.topics_index_file, encoding="utf-8") as f:
            index = json.load(f)
        return sorted(index.keys(), key=lambda t: index[t], reverse=True)

    def learn_fact(self, fact: str, category: str = "général"):
        """
        Mémorise un fait important sur l'utilisateur ou le contexte.

        Args:
            fact     : Fait à mémoriser ("L'utilisateur préfère Python")
            category : Catégorie du fait
        """
        self.user_profile["known_facts"].append({
            "fact": fact,
            "category": category,
            "timestamp": datetime.now().isoformat()
        })
        # Garder les 100 derniers faits
        if len(self.user_profile["known_facts"]) > 100:
            self.user_profile["known_facts"] = self.user_profile["known_facts"][-100:]
        self.save_profile()

    def get_facts(self, category: str = None) -> list[dict]:
        """Retourne les faits mémorisés, optionnellement filtrés par catégorie."""
        facts = self.user_profile.get("known_facts", [])
        if category:
            facts = [f for f in facts if f.get("category") == category]
        return facts

    def search_history(self, query: str, limit: int = 5) -> list[dict]:
        """
        Recherche dans l'historique des conversations.

        Args:
            query : Texte à rechercher
            limit : Nombre maximum de résultats
        """
        results = []
        query_lower = query.lower()
        for chat_file in sorted(self.chats_dir.glob("*.json"), reverse=True):
            with open(chat_file, encoding="utf-8") as f:
                data = json.load(f)
            for msg in data.get("messages", []):
                if (query_lower in msg.get("user", "").lower() or
                        query_lower in msg.get("tussi", "").lower()):
                    results.append({
                        "date": data.get("date"),
                        "topic": data.get("topic"),
                        "user": msg.get("user"),
                        "tussi": msg.get("tussi"),
                    })
                    if len(results) >= limit:
                        return results
        return results
