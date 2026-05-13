import logging
from apify_client import ApifyClient
try:
    from .fallback_scraper import FallbackScraper
except ImportError:
    from scraper.fallback_scraper import FallbackScraper

logger = logging.getLogger(__name__)

class ApifyScraper:
    def __init__(self, api_token):
        self.client = ApifyClient(api_token)
        self.actor_id = "compass/google-maps-extractor"

    def get_remaining_credits(self):
        try:
            # Apify doesn't have a direct "remaining credits" call in the standard client easily visible without user info
            # We will use this to verify the token is valid
            me = self.client.user().get()
            # This is a bit of a placeholder since Apify credit usage is complex
            # But we can at least check if the token works
            return "Attivo"
        except Exception:
            return "Errore"

    async def scrape(self, sector, city, limit=20):
        query = f"{sector} {city}"
        run_input = {
            "searchQueries": [query],
            "maxResults": limit,
            "language": "it",
            "countryCode": "it",
        }

        try:
            # Note: The Apify client is synchronous, but we are in an async environment
            # In a real production app we might use run_in_executor
            run = self.client.actor(self.actor_id).call(run_input=run_input)

            leads = []
            for item in self.client.dataset(run["defaultDatasetId"]).iterate_items():
                # Map Apify data to our schema
                lead = {
                    "nome_attivita": item.get("title", "N/D"),
                    "categoria_principale": item.get("categoryName", "N/D"),
                    "citta": city,
                    "zona_quartiere": item.get("neighborhood", "N/D"),
                    "indirizzo_completo": item.get("address", "N/D"),
                    "telefono": item.get("phone", "N/D"),
                    "sito_web": item.get("website", "ASSENTE"),
                    "rating_google": item.get("totalScore"),
                    "numero_recensioni": item.get("reviewsCount", 0),
                    "google_maps_url": item.get("url", "N/D"),
                    "stato_attivita": "Aperta" if not item.get("isClosed") else "Permanentemente chiusa"
                }
                leads.append(lead)
            return leads

        except Exception as e:
            logger.warning(f"Apify error: {e}")
            if "credit" in str(e).lower() or "quota" in str(e).lower() or "429" in str(e):
                print(f"⚠️ Crediti Apify esauriti o errore limite. Switching a Playwright...")
                return None # Signal to switch to fallback
            raise e
