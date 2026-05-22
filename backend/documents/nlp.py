import spacy
import re

# Charger le modèle français (une seule fois)
nlp = spacy.load("fr_core_news_sm")

def extract_entities(text):
    """Extrait les entités nommées : dates, montants, organisations, personnes."""
    doc = nlp(text)
    entities = {
        "dates": [],
        "amounts": [],
        "orgs": [],
        "persons": []
    }
    for ent in doc.ents:
        if ent.label_ == "DATE":
            entities["dates"].append(ent.text)
        elif ent.label_ == "MONEY":
            entities["amounts"].append(ent.text)
        elif ent.label_ == "ORG":
            entities["orgs"].append(ent.text)
        elif ent.label_ == "PER":
            entities["persons"].append(ent.text)
    # Complément avec regex pour les montants non capturés
    amounts_regex = re.findall(r'\d+[\s]*[€$£]', text)
    entities["amounts"].extend(amounts_regex)
    return entities

def classify_document_type(text):
    """Classification basique du type de document à partir du texte extrait."""
    text_lower = text.lower()
    if "facture" in text_lower or "invoice" in text_lower:
        return "Facture"
    elif "contrat" in text_lower or "contract" in text_lower:
        return "Contrat"
    elif "cv" in text_lower or "curriculum" in text_lower:
        return "CV"
    elif "rapport" in text_lower:
        return "Rapport"
    else:
        return "Autre"