class OpportunityScorer:
    def calculate(self, lead):
        score = 0
        notes = []

        # sito_web == "ASSENTE"
        if lead.get("sito_web") == "ASSENTE":
            score += 3
            notes.append("Manca sito web (+3)")

        # tecnologia_sito contains "Facebook" or "Solo Facebook"
        tech = lead.get("tecnologia_sito", "")
        if "Facebook" in tech:
            score += 2
            notes.append("Usa solo Facebook (+2)")

        # tecnologia_sito in [Wix, Canva, Jimdo]
        if tech in ["Wix", "Canva", "Jimdo"]:
            score += 2
            notes.append(f"Usa tecnologia limitata: {tech} (+2)")

        # mobile_friendly == "No"
        if lead.get("mobile_friendly") == "No":
            score += 2
            notes.append("Non ottimizzato mobile (+2)")

        # anno_stima_creazione < 2018
        anno = lead.get("anno_stima_creazione", "N/D")
        try:
            if anno != "N/D" and int(anno) < 2018:
                score += 2
                notes.append(f"Sito datato: {anno} (+2)")
        except:
            pass

        # performance_score == "Lento" (Proxy for < 50)
        if lead.get("performance_score") == "Lento":
            score += 1
            notes.append("Sito lento (+1)")

        # ha_cta_chiara == "No"
        if lead.get("ha_cta_chiara") == "No":
            score += 1
            notes.append("Manca CTA chiara (+1)")

        # rating_google >= 4.0
        try:
            rating = float(lead.get("rating_google", 0) or 0)
            if rating >= 4.0:
                score += 1
                notes.append(f"Ottimo rating: {rating} (+1)")
        except:
            pass

        # numero_recensioni >= 30
        try:
            recensioni = int(lead.get("numero_recensioni", 0) or 0)
            if recensioni >= 30:
                score += 1
                notes.append(f"Molte recensioni: {recensioni} (+1)")
        except:
            pass

        # email == "N/D"
        if lead.get("email") == "N/D":
            score += 1
            notes.append("Email non trovata (+1)")

        # Final classification
        if score >= 8:
            opp = "ALTA"
        elif score >= 4:
            opp = "MEDIA"
        else:
            opp = "BASSA"

        # Cap score at 10
        score = min(score, 10)

        return {
            "OPPORTUNITA": opp,
            "SCORE_NUMERICO": score,
            "NOTE_SCORE": " | ".join(notes)
        }
