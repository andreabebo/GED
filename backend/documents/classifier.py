import os
import pickle
import logging
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.pipeline import Pipeline
from django.conf import settings
from .models import Document

logger = logging.getLogger(__name__)

MODEL_PATH = os.path.join(settings.BASE_DIR, 'documents', 'doc_type_model.pkl')
DOC_TYPES = ['FACTURE', 'CV', 'CONTRAT', 'RAPPORT', 'ATTESTATION', 'DEMANDE', 'AUTRE']

def get_training_data():
    docs = Document.objects.filter(document_type__in=DOC_TYPES).exclude(extracted_text='')
    texts, labels = [], []
    for d in docs:
        if d.extracted_text and len(d.extracted_text.strip()) > 50:
            texts.append(d.extracted_text[:5000])
            labels.append(d.document_type)
    return texts, labels

def train_model(force=False):
    if not force and os.path.exists(MODEL_PATH):
        logger.info("Modèle déjà existant. Utilisez force=True pour réentraîner.")
        return
    texts, labels = get_training_data()
    if len(set(labels)) < 2:
        logger.warning("Pas assez de données (au moins 2 classes) pour l'entraînement.")
        return
    pipeline = Pipeline([
        ('tfidf', TfidfVectorizer(max_features=5000, ngram_range=(1,2), stop_words=None)),
        ('clf', LinearSVC(C=1.0, class_weight='balanced', dual='auto'))
    ])
    pipeline.fit(texts, labels)
    with open(MODEL_PATH, 'wb') as f:
        pickle.dump(pipeline, f)
    logger.info(f"Modèle entraîné sur {len(texts)} documents.")

def predict_document_type(text):
    if not text or len(text.strip()) < 50:
        return 'AUTRE'
    if not os.path.exists(MODEL_PATH):
        logger.warning("Modèle non disponible. Utilisation fallback mots-clés.")
        from .extraction import extract_document_type
        return extract_document_type(text)
    with open(MODEL_PATH, 'rb') as f:
        pipeline = pickle.load(f)
    pred = pipeline.predict([text[:5000]])[0]
    return pred if pred in DOC_TYPES else 'AUTRE'