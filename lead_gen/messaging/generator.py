class MessageGenerator:
    def generate(self, lead):
        # Determine Greeting
        # In a real scenario, we might have a 'nome_titolare' field, but based on the schema,
        # we only have 'nome_attivita'. We'll assume for now we don't have the person's name
        # unless it was extracted during enrichment (which we didn't explicitly implement yet,
        # but the template expects it).

        name = lead.get("nome_titolare")
        if name and name != "N/D":
            greeting = f"Ciao {name}"
        else:
            greeting = "Gentile Titolare"

        attivita = lead.get("nome_attivita", "vostra attività")
        recensioni = lead.get("numero_recensioni", 0)

        # Template selection
        if lead.get("sito_web") == "ASSENTE":
            msg = f"{greeting}, ho cercato {attivita} online e ho visto che non avete ancora un sito web. Con {recensioni} recensioni su Google, meritate una presenza digitale all'altezza. Vi preparo un'anteprima gratuita?"

        elif "Facebook" in lead.get("tecnologia_sito", ""):
            msg = f"{greeting}, ho visto che usate Facebook come vetrina online per {attivita}. Un sito professionale vi darebbe molta più credibilità e vi farebbe trovare su Google. Vi faccio vedere come potrebbe venire?"

        elif self._is_old(lead.get("anno_stima_creazione")):
            msg = f"{greeting}, ho visitato il sito di {attivita} — ottima attività, ma il sito non rende giustizia a quello che fate. Un restyling moderno vi porterebbe molti più contatti. Posso mostrarvi un'anteprima?"

        elif lead.get("mobile_friendly") == "No":
            msg = f"{greeting}, ho analizzato il sito di {attivita}: non è ottimizzato per smartphone — il che significa clienti persi ogni giorno. Risolviamo insieme?"

        else:
            msg = f"{greeting}, complimenti per {attivita}! Ho alcune idee per potenziare la vostra visibilità online e attirare nuovi clienti. Ci sentiamo per una breve chiacchierata?"

        # Channel recommendation
        channel = self._recommend_channel(lead)

        return {
            "MESSAGGIO": msg,
            "CANALE_CONSIGLIATO": channel
        }

    def _is_old(self, anno):
        try:
            if anno and anno != "N/D" and int(anno) < 2018:
                return True
        except:
            pass
        return False

    def _recommend_channel(self, lead):
        # Channel recommendation logic:
        # Dentisti/Medici/Legali/Commercialisti/Studi tecnici → "Email"
        # Ristoranti/Estetici/Wedding → "Instagram DM" if instagram found else "Email"
        # Phone starts with "3" → "WhatsApp"
        # Default → "Email"

        categoria = lead.get("categoria_principale", "").lower()
        phone = lead.get("telefono", "")
        instagram = lead.get("profilo_instagram", "NON TROVATO")

        if any(x in categoria for x in ["dentista", "medico", "legale", "avvocato", "commercialista", "tecnico", "studio"]):
            return "Email"

        if any(x in categoria for x in ["ristorante", "estetica", "wedding", "matrimonio", "bellezza"]):
            if instagram != "NON TROVATO":
                return "Instagram DM"
            return "Email"

        if phone.replace(" ", "").replace("+39", "").startswith("3"):
            return "WhatsApp"

        return "Email"
