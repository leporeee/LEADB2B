import asyncio
from main import Pipeline
from config import DEFAULT_TEST

async def test():
    print("🧪 Avvio test rapido (3 lead)...")
    pipeline = Pipeline()

    # Force fallback scraper for test consistency and speed in this environment
    pipeline.use_apify = False

    sector = DEFAULT_TEST["sector"]
    city = DEFAULT_TEST["city"]
    limit = 3

    leads = await pipeline.process_pair(sector, city, limit)

    for i, lead in enumerate(leads, 1):
        print(f"\nLead #{i}:")
        print(f"  Nome:     {lead.get('nome_attivita')}")
        print(f"  Telefono: {lead.get('telefono')}")
        print(f"  Sito:     {lead.get('sito_web')}")
        print(f"  Score:    {lead.get('OPPORTUNITA')} ({lead.get('SCORE_NUMERICO')})")

    if len(leads) > 0:
        print(f"\n✅ Test completato! {len(leads)} lead trovati.")
        print("Sistema funzionante.")
        print("Esegui python main.py per il run completo.")
    else:
        print("\n❌ Test fallito. Nessun lead trovato.")
        print("Controlla la connessione internet e riprova.")

if __name__ == "__main__":
    asyncio.run(test())
