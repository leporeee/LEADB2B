import asyncio
import re
import time
import logging
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright
from urllib.parse import urljoin

logger = logging.getLogger(__name__)

class WebsiteAnalyzer:
    def __init__(self):
        self.email_regex = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
        # Basic phone regex for Italian numbers
        self.phone_regex = re.compile(r'(\+39|0039)?[\s-]?3\d{2}[\s-]?\d{3}[\s-]?\d{4}|\b0\d{1,4}[\s-]?\d{5,10}\b')

    async def analyze(self, url, lead_data):
        """
        lead_data contains what we already know (e.g. from Google Maps)
        """
        if not url or url == "ASSENTE" or not url.startswith("http"):
            result = self._empty_result()
            if url and "facebook.com" in url:
                result["tecnologia_sito"] = "Solo Facebook"
            return result

        start_time = time.time()
        result = self._empty_result()

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            page = await context.new_page()

            try:
                # Measure load time
                try:
                    await page.goto(url, timeout=30000, wait_until="domcontentloaded")
                    load_time = time.time() - start_time
                    result["performance_score"] = "Lento" if load_time > 5 else "Veloce"
                except Exception as e:
                    logger.warning(f"Timeout or error loading {url}: {e}")
                    result["performance_score"] = "ND"
                    result["mobile_friendly"] = "ND"
                    await browser.close()
                    return result

                content = await page.content()
                soup = BeautifulSoup(content, 'lxml')

                # Extract data from homepage
                homepage_data = self._extract_from_soup(soup, content, url)
                result.update(homepage_data)

                # If no email, try one more level (Contact/About pages)
                if result["email"] == "N/D":
                    contact_link = self._find_subpage_link(soup, url)
                    if contact_link:
                        try:
                            await page.goto(contact_link, timeout=15000, wait_until="domcontentloaded")
                            sub_content = await page.content()
                            sub_soup = BeautifulSoup(sub_content, 'lxml')
                            sub_data = self._extract_from_soup(sub_soup, sub_content, contact_link)

                            # Merge missing data
                            for key in ["email", "telefono", "profilo_facebook", "profilo_instagram", "profilo_linkedin"]:
                                if result[key] in ["N/D", "NON TROVATO"] and sub_data[key] not in ["N/D", "NON TROVATO"]:
                                    result[key] = sub_data[key]
                        except:
                            pass

            except Exception as e:
                logger.error(f"Error analyzing website {url}: {e}")

            await browser.close()

        # Special case for Facebook technology
        if "facebook.com" in url or "facebook.com" in result["profilo_facebook"] and result["ha_cta_chiara"] == "No":
             # This is a heuristic for "Facebook as main presence"
             if result["tecnologia_sito"] == "Custom/Altro":
                # Check if it looks like a very sparse site
                if len(result["email"]) < 5 and result["ha_form_contatto"] == "No":
                     result["tecnologia_sito"] = "Solo Facebook"

        return result

    def _extract_from_soup(self, soup, html, current_url):
        data = {}

        # Email
        emails = self.email_regex.findall(html)
        emails = [e for e in emails if not e.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.pdf'))]
        data["email"] = emails[0] if emails else "N/D"

        # Phone
        phones = self.phone_regex.findall(html)
        # phone_regex.findall returns tuples if groups are used, flatten or simplify
        # For simplicity, let's just find all matches without groups if possible or take the first full match
        all_phones = re.findall(r'(?:\+39|0039)?[\s-]?3\d{2}[\s-]?\d{3}[\s-]?\d{4}|\b0\d{1,4}[\s-]?\d{5,10}\b', html)
        data["telefono"] = all_phones[0] if all_phones else "N/D"

        # Social links
        data["profilo_facebook"] = self._find_social(soup, "facebook.com")
        data["profilo_instagram"] = self._find_social(soup, "instagram.com")
        data["profilo_linkedin"] = self._find_social(soup, "linkedin.com")

        # CMS Detection
        data["tecnologia_sito"] = self._detect_cms(html)

        # Mobile Friendly check
        viewport = soup.find("meta", attrs={"name": "viewport"})
        # Also check for common frameworks
        responsive = any(framework in html.lower() for framework in ["bootstrap", "tailwind", "wp-responsive", "media queries"])
        data["mobile_friendly"] = "Si" if viewport or responsive else "No"

        # CTA Presence
        cta_keywords = ["contattaci", "prenota", "scopri", "chiama", "acquista", "inizia", "richiedi", "preventivo"]
        data["ha_cta_chiara"] = "Si" if any(k in html.lower() for k in cta_keywords) else "No"

        # Contact Form
        data["ha_form_contatto"] = "Si" if soup.find("form") else "No"

        # Estimated Year
        years = re.findall(r'20\d{2}', html)
        if years:
            data["anno_stima_creazione"] = str(min(int(y) for y in years))
        else:
            data["anno_stima_creazione"] = "N/D"

        return data

    def _find_social(self, soup, domain):
        links = soup.find_all("a", href=True)
        for a in links:
            href = a["href"]
            if domain in href and not any(x in href for x in ["share", "sharer", "intent"]):
                return href
        return "NON TROVATO"

    def _detect_cms(self, html):
        html_l = html.lower()
        if "wp-content" in html_l or "wordpress" in html_l: return "WordPress"
        if "wix.com" in html_l: return "Wix"
        if "webflow.com" in html_l: return "Webflow"
        if "jimdo.com" in html_l: return "Jimdo"
        if "canva.com" in html_l: return "Canva"
        if "squarespace.com" in html_l: return "Squarespace"
        return "Custom/Altro"

    def _find_subpage_link(self, soup, base_url):
        keywords = ["contatti", "contatto", "contact", "chi-siamo", "about"]
        for a in soup.find_all("a", href=True):
            href = a["href"].lower()
            text = a.get_text().lower()
            if any(k in href for k in keywords) or any(k in text for k in keywords):
                return urljoin(base_url, a["href"])
        return None

    def _empty_result(self):
        return {
            "email": "N/D",
            "email_status": "non_verificata",
            "profilo_instagram": "NON TROVATO",
            "profilo_facebook": "NON TROVATO",
            "profilo_linkedin": "NON TROVATO",
            "tecnologia_sito": "N/D",
            "anno_stima_creazione": "N/D",
            "mobile_friendly": "ND",
            "ha_cta_chiara": "No",
            "ha_form_contatto": "No",
            "performance_score": "ND"
        }
