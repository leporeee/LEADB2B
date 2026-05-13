import asyncio
import random
import logging
from playwright.async_api import async_playwright
from datetime import datetime

logger = logging.getLogger(__name__)

class FallbackScraper:
    def __init__(self, headed=True):
        self.headed = headed

    async def scrape(self, sector, city, limit=20, province=None):
        query = f"{sector} {city}"
        if province:
            query = f"{sector} {city} ({province})"

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=not self.headed)
            # Use a realistic user agent
            context = await browser.new_context(
                viewport={'width': 1280, 'height': 800},
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            page = await context.new_page()

            url = f"https://www.google.com/maps/search/{query.replace(' ', '+')}"
            await page.goto(url)

            # Handle cookie consent
            try:
                # Wait for consent button - Italian "Accetta tutto"
                consent_btn = page.locator('button:has-text("Accetta tutto"), button:has-text("Acconsento")')
                if await consent_btn.is_visible(timeout=5000):
                    await consent_btn.click()
            except:
                pass

            # Check for CAPTCHA
            if "google.com/sorry/index" in page.url:
                print("⚠️ CAPTCHA rilevato! Attesa 60 secondi...")
                await asyncio.sleep(60)
                await page.reload()
                if "google.com/sorry/index" in page.url:
                    logger.error(f"Captcha still present for query: {query}")
                    await browser.close()
                    return []

            leads = []

            # Scrolling to load more
            # The results are usually in a div with role="feed" or similar
            results_panel_selector = 'div[role="feed"]'

            try:
                await page.wait_for_selector(results_panel_selector, timeout=10000)

                count = 0
                while count < limit:
                    # Get current results
                    result_elements = page.locator('div[role="article"] a')
                    current_count = await result_elements.count()

                    if current_count >= limit or current_count == count:
                        # If we have enough or we didn't find new ones after scroll
                        break

                    # Scroll down
                    await page.mouse.wheel(0, 3000)
                    await asyncio.sleep(2)
                    count = current_count
            except:
                logger.warning("Could not find results panel or scrolling failed")

            result_elements = page.locator('div[role="article"] a')
            all_links = []
            for i in range(await result_elements.count()):
                link = await result_elements.nth(i).get_attribute("href")
                if link and "/maps/place/" in link:
                    all_links.append(link)

            # Remove duplicates
            all_links = list(dict.fromkeys(all_links))[:limit]

            for link in all_links:
                try:
                    await page.goto(link)
                    await asyncio.sleep(random.uniform(4, 8))

                    # Extract Data
                    lead = {
                        "nome_attivita": await self._get_text(page, 'h1'),
                        "categoria_principale": await self._get_text(page, 'button[data-item-id="address"] + div button'), # Rough selector
                        "citta": city,
                        "zona_quartiere": "N/D", # Hard to get reliably
                        "indirizzo_completo": await self._get_text(page, 'button[data-item-id="address"]'),
                        "telefono": await self._get_text(page, 'button[data-tooltip*="numero di telefono"]'),
                        "sito_web": await self._get_attr(page, 'a[data-item-id="authority"]', "href"),
                        "rating_google": await self._get_rating(page),
                        "numero_recensioni": await self._get_reviews_count(page),
                        "google_maps_url": page.url,
                        "stato_attivita": await self._get_status(page),
                        "DATA_ESTRAZIONE": datetime.now().strftime("%d/%m/%Y %H:%M")
                    }

                    # Fix website
                    if not lead["sito_web"] or "google.com/maps" in lead["sito_web"]:
                        lead["sito_web"] = "ASSENTE"

                    leads.append(lead)
                    await asyncio.sleep(random.uniform(3, 5))

                except Exception as e:
                    logger.error(f"Error extracting lead from {link}: {e}")
                    continue

            await browser.close()
            return leads

    async def _get_text(self, page, selector):
        try:
            element = page.locator(selector).first
            if await element.is_visible(timeout=2000):
                return (await element.inner_text()).strip()
        except:
            pass
        return "N/D"

    async def _get_attr(self, page, selector, attr):
        try:
            element = page.locator(selector).first
            if await element.is_visible(timeout=2000):
                return await element.get_attribute(attr)
        except:
            pass
        return None

    async def _get_rating(self, page):
        try:
            # Rating is often in a span with aria-label containing "stelle"
            element = page.locator('span[aria-label*="stelle"]').first
            label = await element.get_attribute("aria-label")
            if label:
                # Example: "4,5 stelle"
                parts = label.split()
                return float(parts[0].replace(',', '.'))
        except:
            pass
        return 0.0

    async def _get_reviews_count(self, page):
        try:
            element = page.locator('button[aria-label*="recensioni"]').first
            label = await element.get_attribute("aria-label")
            if label:
                # Example: "125 recensioni"
                parts = label.split()
                return int(parts[0].replace('.', '').replace(',', ''))
        except:
            pass
        return 0

    async def _get_status(self, page):
        try:
            text = await page.content()
            if "Permanentemente chiuso" in text:
                return "Permanentemente chiusa"
            if "Aperto" in text or "Chiude alle" in text:
                return "Aperta"
        except:
            pass
        return "N/D"
