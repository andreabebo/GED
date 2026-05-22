from celery import shared_task
from .models import Document
from .ocr import process_ocr
from .classifier import predict_document_type
from .extraction import extract_all_entities
from .search import index_document
import logging

logger = logging.getLogger(__name__)

@shared_task
def process_document_ocr(doc_id):
    try:
        doc = Document.objects.get(id=doc_id)
        doc.file.open('rb')
        file_data = doc.file.read()
        original_name = doc.file.name
        doc.file.seek(0)

        # 1. OCR
        extracted_text = process_ocr(file_data, original_name)
        doc.extracted_text = extracted_text

        # 2. Extraction d'entités complémentaires
        entities = extract_all_entities(extracted_text)
        doc.extracted_entities = entities

        # 3. Classification du type de document
        doc.document_type = predict_document_type(extracted_text)

        doc.save(update_fields=['extracted_text', 'extracted_entities', 'document_type'])

        # 4. Indexation Elasticsearch
        index_document(doc)

        logger.info(f"Traitement terminé pour doc {doc_id} -> type {doc.document_type}")
    except Exception as e:
        logger.error(f"Erreur traitement document {doc_id}: {e}")