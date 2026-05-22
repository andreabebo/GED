from elasticsearch import Elasticsearch
from django.conf import settings

es = Elasticsearch([settings.ELASTICSEARCH_DSL['default']['hosts']])

def create_index():
    index_name = 'ged_documents'
    if not es.indices.exists(index=index_name):
        es.indices.create(
            index=index_name,
            body={
                "mappings": {
                    "properties": {
                        "title": {"type": "text", "analyzer": "french"},
                        "extracted_text": {"type": "text", "analyzer": "french"},
                        "status": {"type": "keyword"},
                        "created_at": {"type": "date"},
                        "user_id": {"type": "integer"},
                        "file_hash": {"type": "keyword"},
                        "document_type": {"type": "keyword"}
                    }
                }
            }
        )

def index_document(doc):
    body = {
        'title': doc.title,
        'extracted_text': doc.extracted_text,
        'status': doc.status,
        'created_at': doc.created_at.isoformat(),
        'user_id': doc.user.id,
        'file_hash': doc.hash_sha256,
        'document_type': doc.document_type
    }
    es.index(index='ged_documents', id=doc.id, body=body)

def search_documents(query):
    body = {
        'query': {
            'multi_match': {
                'query': query,
                'fields': ['title^2', 'extracted_text', 'document_type'],
                'fuzziness': 'AUTO'
            }
        }
    }
    res = es.search(index='ged_documents', body=body)
    return [hit['_source'] for hit in res['hits']['hits']]