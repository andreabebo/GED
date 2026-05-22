import re

def extract_document_type(text):
    """Détecte le type de document à partir du contenu texte."""
    text_lower = text.lower()
    if any(word in text_lower for word in ['facture', 'invoice', 'factur']):
        return 'FACTURE'
    if any(word in text_lower for word in ['contrat', 'contract', 'engagement']):
        return 'CONTRAT'
    if any(word in text_lower for word in ['cv', 'curriculum vitae', 'résumé']):
        return 'CV'
    if any(word in text_lower for word in ['rapport', 'report']):
        return 'RAPPORT'
    if any(word in text_lower for word in ['attestation', 'certificat']):
        return 'ATTESTATION'
    if any(word in text_lower for word in ['demande', 'requête']):
        return 'DEMANDE'
    return 'AUTRE'

def extract_amount(text):
    """Extrait un montant (ex: 1234,56 €)"""
    patterns = [
        r'(\d+[\s]?[\.,]?\d*)\s?€',
        r'(\d+[\s]?[\.,]?\d*)\s?euros?',
        r'total\s*:\s*(\d+[\s]?[\.,]?\d*)',
        r'montant\s*:\s*(\d+[\s]?[\.,]?\d*)'
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            amount_str = match.group(1).replace(' ', '').replace(',', '.')
            try:
                return float(amount_str)
            except:
                return None
    return None

def extract_date(text):
    """Extrait une date au format DD/MM/YYYY ou YYYY-MM-DD"""
    patterns = [
        r'(\d{2}/\d{2}/\d{4})',
        r'(\d{4}-\d{2}-\d{2})',
        r'(\d{2}/\d{2}/\d{2})'
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(1)
    return None

def extract_client_name(text):
    """Cherche des mots-clés de client/fournisseur ou une personne référencée."""
    lines = text.split('\n')
    for i, line in enumerate(lines):
        if 'client' in line.lower() or 'fournisseur' in line.lower() or 'name' in line.lower():
            parts = line.split(':')
            if len(parts) > 1:
                return parts[1].strip()
    # Fallback : prendre le premier nom après "à l'attention de" ou "pour"
    for line in lines:
        if 'attention' in line.lower() or 'pour' in line.lower():
            words = line.split()
            if len(words) > 2:
                return ' '.join(words[-3:])
    return 'Non spécifié'

def extract_all_entities(text):
    """Retourne un dictionnaire avec les entités extraites"""
    return {
        'document_type': extract_document_type(text),
        'amount': extract_amount(text),
        'date': extract_date(text),
        'client_name': extract_client_name(text),
    }