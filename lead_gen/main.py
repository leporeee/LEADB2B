import asyncio
import os
import sys
import logging
import time
from datetime import datetime
from tqdm import tqdm
import socket
import subprocess

from config import (
    APIFY_API_TOKEN, HUNTER_API_KEY,
    PRIORITY_A, PRIORITY_B, PRIORITY_C,
    TIER_1, TIER_2, MILANO_MUNICIPALITIES, ROMA_MUNICIPALITIES,
    EXCLUDED_BRANDS, DEFAULT_TEST,
    FINAL_EXCEL, LOGS_DIR
)
from checkpoint_manager import CheckpointManager
from scraper.apify_scraper import ApifyScraper
from scraper.fallback_scraper import FallbackScraper
from enricher.analyzer import WebsiteAnalyzer
from enricher.hunter_verifier import HunterVerifier
from scoring.opportunity_scorer import OpportunityScorer
from messaging.generator import MessageGenerator
from exporters.excel_exporter import ExcelExporter

# Setup Logging
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
log_file = os.path.join(LOGS_DIR, f"run-{timestamp}.log")
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("main")
# Reduce noise from libraries
logging.getLogger("playwright").setLevel(logging.WARNING)
logging.getLogger("urllib3").setLevel(logging.WARNING)

class Pipeline:
    def __init__(self):
        self.checkpoint_mgr = CheckpointManager()
        self.apify_scraper = ApifyScraper(APIFY_API_TOKEN) if APIFY_API_TOKEN else None
        self.fallback_scraper = FallbackScraper(headed=True)
        self.analyzer = WebsiteAnalyzer()
        self.hunter = HunterVerifier(HUNTER_API_KEY)
        self.scorer = OpportunityScorer()
        self.msg_gen = MessageGenerator()
        self.exporter = ExcelExporter(FINAL_EXCEL)

        self.all_leads = []
        self.completed_pairs = []
        self.use_apify = bool(self.apify_scraper)

    async def run_health_check(self):
        print("\n🔍 Controllo sistema...")

        # Internet
        try:
            socket.create_connection(("8.8.8.8", 53), timeout=3)
            print("✅ Internet: Connesso")
        except:
            print("❌ Internet: Non connesso")

        # Apify
        if self.apify_scraper:
            status = self.apify_scraper.get_remaining_credits()
            if status == "Attivo":
                print("✅ Apify: Connesso")
            else:
                print("⚠️ Apify: Token presente ma errore connessione (userò Playwright)")
                self.use_apify = False
        else:
            print("⚠️ Apify: Token mancante (userò Playwright)")

        # Hunter
        if HUNTER_API_KEY:
            credits = self.hunter.check_credits()
            print(f"✅ Hunter: Connesso ({credits} verifiche rimanenti)")
        else:
            print("⚠️ Hunter: Chiave mancante (email non verificate)")

        # Node.js
        try:
            node_v = subprocess.check_output(["node", "-v"]).decode().strip()
            print(f"✅ Node.js: {node_v}")
        except:
            print("⚠️ Node.js: Non trovato (alcune funzioni avanzate disabilitate)")

    def show_menu(self):
        print("\n" + "╔══════════════════════════════════════╗")
        print("║   ITALIAN LEAD GEN PIPELINE 2026    ║")
        print("╠══════════════════════════════════════╣")
        print("║  1. Pipeline completa                ║")
        print("║     (tutte le città + settori)       ║")
        print("║  2. Solo Milano + Roma               ║")
        print("║  3. Scegli un settore specifico      ║")
        print("║  4. Scegli una città specifica       ║")
        print("║  5. Test veloce                      ║")
        print("║     (Milano, Dentisti, 20 lead)      ║")
        print("║  0. Esci                             ║")
        print("╚══════════════════════════════════════╝")
        return input("Scegli un'opzione: ")

    async def start(self):
        await self.run_health_check()

        cp = self.checkpoint_mgr.load_checkpoint()
        if cp:
            choice = input(f"\nRiprendere da checkpoint? (completati: {len(cp['completed_pairs'])}) (s/n): ").lower()
            if choice == 's':
                self.completed_pairs = cp['completed_pairs']
                self.all_leads = []
                import json
                print("🔄 Caricamento lead precedenti...")
                for pair in self.completed_pairs:
                    filename = f"{pair.replace(' ', '_')}.json"
                    filepath = os.path.join(self.checkpoint_mgr.raw_dir, filename)
                    if os.path.exists(filepath):
                        with open(filepath, 'r', encoding='utf-8') as f:
                            leads = json.load(f)
                            self.all_leads.extend(leads)
                print(f"✅ Ricaricati {len(self.all_leads)} lead.")
            else:
                self.checkpoint_mgr.backup_data()

        choice = self.show_menu()

        tasks = []
        if choice == '1':
            sectors = PRIORITY_A + PRIORITY_B + PRIORITY_C
            cities = TIER_1 + TIER_2
            # Add municipalities for Milano/Roma
            for s in sectors:
                for c in cities:
                    tasks.append((s, c))
                    if c == "Milano":
                        for m in MILANO_MUNICIPALITIES: tasks.append((s, f"{m} MI"))
                    elif c == "Roma":
                        for m in ROMA_MUNICIPALITIES: tasks.append((s, f"{m} RM"))

            print(f"⚠️ La pipeline completa include {len(tasks)} combinazioni. Tempo stimato: {len(tasks)//2} ore.")
            if input("Continuare? (s/n): ").lower() != 's': return

        elif choice == '2':
            sectors = PRIORITY_A + PRIORITY_B + PRIORITY_C
            for s in sectors:
                tasks.append((s, "Milano"))
                for m in MILANO_MUNICIPALITIES: tasks.append((s, f"{m} MI"))
                tasks.append((s, "Roma"))
                for m in ROMA_MUNICIPALITIES: tasks.append((s, f"{m} RM"))

        elif choice == '3':
            all_sectors = PRIORITY_A + PRIORITY_B + PRIORITY_C
            for i, s in enumerate(all_sectors, 1): print(f"{i}. {s}")
            idx = int(input("Scegli settore: ")) - 1
            city = input("Inserisci città (es: Milano): ")
            tasks = [(all_sectors[idx], city)]

        elif choice == '4':
            city = input("Inserisci città: ")
            all_sectors = PRIORITY_A + PRIORITY_B + PRIORITY_C
            for s in all_sectors: tasks.append((s, city))

        elif choice == '5':
            tasks = [(DEFAULT_TEST["sector"], DEFAULT_TEST["city"])]
            limit = 20

        if choice == '0': return

        # Execution
        start_time = time.time()
        # Default limit is 20, but choice 5 already sets its own context if needed.
        # Requirement says: 5. Test veloce (Milano, Dentisti, 20 lead)
        # and also DEFAULT_TEST has a limit.
        # Let's ensure limit is consistently 20 as requested for most options.
        limit = 20

        for sector, city in tasks:
            pair_name = f"{sector}-{city}"
            if pair_name in self.completed_pairs:
                continue

            print(f"\n🚀 Elaborazione: {sector} a {city}")
            leads = await self.process_pair(sector, city, limit)
            self.all_leads.extend(leads)
            self.completed_pairs.append(pair_name)

            self.checkpoint_mgr.save_raw_data(sector, city, leads)
            self.checkpoint_mgr.save_checkpoint(self.completed_pairs, pair_name, len(self.all_leads))

        # Final Export
        self.exporter.export(self.all_leads)

        duration = (time.time() - start_time) / 60
        alta_count = len([l for l in self.all_leads if l.get("OPPORTUNITA") == "ALTA"])
        email_count = len([l for l in self.all_leads if l.get("email") != "N/D"])

        print("\n═══════════════════════════════════")
        print("✅ PIPELINE COMPLETATA")
        print("═══════════════════════════════════")
        print(f"📊 Lead totali:        {len(self.all_leads)}")
        print(f"🎯 Alta opportunità:   {alta_count} ({alta_count/len(self.all_leads)*100:.0f}%)" if self.all_leads else "🎯 Alta opportunità: 0")
        print(f"📧 Email trovate:      {email_count} ({email_count/len(self.all_leads)*100:.0f}%)" if self.all_leads else "📧 Email trovate: 0")
        print(f"⏱️  Tempo:             {duration:.1f} minuti")
        print(f"💾 File Excel:         {FINAL_EXCEL}")
        print("═══════════════════════════════════")

    async def process_pair(self, sector, city, limit):
        raw_leads = []

        # Scrape
        if self.use_apify:
            try:
                raw_leads = await self.apify_scraper.scrape(sector, city, limit)
                if raw_leads is None: # Credit exhaustion signal
                    self.use_apify = False
                    raw_leads = await self.fallback_scraper.scrape(sector, city, limit)
            except Exception as e:
                logger.error(f"Apify failed, falling back: {e}")
                self.use_apify = False
                raw_leads = await self.fallback_scraper.scrape(sector, city, limit)
        else:
            raw_leads = await self.fallback_scraper.scrape(sector, city, limit)

        processed_leads = []

        pbar = tqdm(raw_leads, desc=f"{sector[:15]}... {city}", unit="lead")
        for lead in pbar:
            # Quality Filter
            if self._should_exclude(lead):
                continue

            # Enrichment
            if lead["sito_web"] != "ASSENTE":
                enrichment = await self.analyzer.analyze(lead["sito_web"], lead)
                lead.update(enrichment)

                # Verify Email
                if lead["email"] != "N/D":
                    lead["email_status"] = self.hunter.verify(lead["email"])
            else:
                # Fill missing keys for consistency
                lead.update(self.analyzer._empty_result())

            # Scoring
            score_data = self.scorer.calculate(lead)
            lead.update(score_data)

            # Messaging
            msg_data = self.msg_gen.generate(lead)
            lead.update(msg_data)

            processed_leads.append(lead)

            # Update pbar stats
            alta = len([l for l in processed_leads if l.get("OPPORTUNITA") == "ALTA"])
            pbar.set_postfix({"ALTA": alta})

        return processed_leads

    def _should_exclude(self, lead):
        # Remove lead if:
        # ✗ numero_recensioni == 0
        # ✗ stato_attivita == "Permanentemente chiusa"
        # ✗ nome_attivita contains any EXCLUDED_BRAND
        # ✗ telefono == "N/D" AND email == "N/D" (email not yet checked, so just phone for now)

        if lead.get("numero_recensioni", 0) == 0: return True
        if lead.get("stato_attivita") == "Permanentemente chiusa": return True

        nome = lead.get("nome_attivita", "").upper()
        if any(brand.upper() in nome for brand in EXCLUDED_BRANDS): return True

        if lead.get("telefono") == "N/D" and lead.get("email", "N/D") == "N/D" and lead.get("sito_web") == "ASSENTE":
            return True

        return False

if __name__ == "__main__":
    pipeline = Pipeline()
    try:
        asyncio.run(pipeline.start())
    except KeyboardInterrupt:
        print("\n🛑 Interrotto dall'utente. Salvataggio checkpoint...")
        # Checkpoint is saved after each pair, but we could add more frequent saves if needed
        sys.exit(0)
