"""
TUSSI - Module de recherche Internet
======================================
Effectue des recherches sur internet et retourne des résultats
filtrés, cohérents et précis.

Utilise :
  - DuckDuckGo (pas de clé API requise)
  - Wikipedia (résumés précis)
  - En option : Google Custom Search (avec clé API)
"""

import json
import urllib.parse
import urllib.request


class WebSearchModule:
    """Module de recherche internet pour TUSSI."""

    def __init__(self, max_results: int = 5):
        self.max_results = max_results

    def search(self, query: str) -> str:
        """
        Effectue une recherche et retourne les résultats formatés.

        Args:
            query : Termes de recherche
        Returns:
            Résultats formatés en texte
        """
        if not query.strip():
            return "⚠️  Veuillez préciser votre recherche."

        print(f"🔍 Recherche : {query}")

        # Essayer Wikipedia en premier pour les questions factuelles
        wiki_result = self._search_wikipedia(query)
        if wiki_result:
            return wiki_result

        # Sinon DuckDuckGo
        return self._search_duckduckgo(query)

    def _search_wikipedia(self, query: str) -> str | None:
        """Cherche sur Wikipedia et retourne un résumé."""
        try:
            # API Wikipedia (gratuite, pas de clé)
            encoded_query = urllib.parse.quote(query)
            url = (
                f"https://fr.wikipedia.org/api/rest_v1/page/summary/"
                f"{encoded_query}"
            )
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "TUSSI-AI/1.0"}
            )
            with urllib.request.urlopen(req, timeout=5) as response:
                data = json.loads(response.read().decode("utf-8"))

            if data.get("type") == "standard" and data.get("extract"):
                title = data.get("title", "")
                extract = data.get("extract", "")[:800]
                page_url = data.get("content_urls", {}).get("desktop", {}).get("page", "")
                return (
                    f"📖 Wikipedia — {title}\n\n"
                    f"{extract}\n\n"
                    f"🔗 Source : {page_url}"
                )
        except Exception:
            pass
        return None

    def _search_duckduckgo(self, query: str) -> str:
        """Recherche via l'API DuckDuckGo Instant Answer."""
        try:
            encoded_query = urllib.parse.quote(query)
            url = f"https://api.duckduckgo.com/?q={encoded_query}&format=json&no_html=1&skip_disambig=1"
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "TUSSI-IA/1.0"}
            )
            with urllib.request.urlopen(req, timeout=10) as response:
                data = json.loads(response.read().decode("utf-8"))

            results = []

            # Réponse directe
            abstract = data.get("AbstractText", "")
            if abstract:
                source = data.get("AbstractSource", "")
                abstract_url = data.get("AbstractURL", "")
                results.append(f"📌 {abstract}\n   Source : {source} ({abstract_url})")

            # Réponse instantanée
            answer = data.get("Answer", "")
            if answer:
                results.append(f"⚡ Réponse directe : {answer}")

            # Topics liés
            related = data.get("RelatedTopics", [])[:3]
            for topic in related:
                if isinstance(topic, dict) and topic.get("Text"):
                    results.append(f"• {topic['Text'][:200]}")

            if results:
                return (
                        f"🌐 Résultats pour '{query}' :\n\n"
                        + "\n\n".join(results)
                )
            else:
                return (
                    f"🌐 Aucun résultat direct trouvé pour '{query}'.\n"
                    f"   Essayez de reformuler votre recherche."
                )
        except Exception as e:
            return f"❌ Erreur lors de la recherche : {e}"
