import requests
import hashlib
import logging

logger = logging.getLogger(__name__)

TIMESTAMP_URL = "http://freetsa.org/tsq"

def timestamp_document(document):
    if not document.hash_sha256:
        logger.warning(f"Document {document.id} sans hash")
        return None
    hash_bytes = bytes.fromhex(document.hash_sha256)
    try:
        response = requests.post(
            TIMESTAMP_URL,
            data=hash_bytes,
            headers={'Content-Type': 'application/timestamp-query'},
            timeout=30
        )
        if response.status_code == 200:
            document.timestamp_token = response.content
            from django.utils import timezone
            document.timestamp_date = timezone.now()
            document.save(update_fields=['timestamp_token', 'timestamp_date'])
            logger.info(f"Document {document.id} horodaté")
            return response.content
        else:
            logger.error(f"Erreur horodatage {document.id}: {response.status_code}")
    except Exception as e:
        logger.error(f"Exception horodatage {document.id}: {e}")
    return None