# Lead Gen Pipeline — Web Agency Italia

Sistema professionale per la generazione di lead B2B nel mercato italiano, ottimizzato per agenzie web.

## Setup (3 comandi)
```bash
pip install -r requirements.txt
playwright install chromium
python run_test.py
```

## Utilizzo
```bash
python main.py
```

## Struttura Progetto
- `main.py`: Entry point e menu CLI
- `config.py`: Configurazioni settori, città e filtri
- `scraper/`: Moduli per l'estrazione dati (Apify + Playwright fallback)
- `enricher/`: Analisi siti web ed estrazione email
- `scoring/`: Calcolo opportunità (ALTA/MEDIA/BASSA)
- `messaging/`: Generatore di messaggi personalizzati in italiano
- `exporters/`: Esportazione professionale in Excel

## Output
I risultati vengono salvati in `output/leads-final.xlsx`.
I dati grezzi e i log sono disponibili nella cartella `output/`.

## Note
- Nessuna chiave API richiesta (modalità gratuita automatica).
- Se presente `.env` con `APIFY_API_TOKEN` o `HUNTER_API_KEY`, il sistema li utilizzerà fino ad esaurimento crediti.
- Funziona su MacOS, Windows e Linux.
- Gestione automatica di checkpoint e interruzioni.
