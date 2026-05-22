from django.core.management.base import BaseCommand
from documents.search import create_index
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Crée l’index Elasticsearch pour les documents'

    def handle(self, *args, **options):
        self.stdout.write("Création de l'index Elasticsearch...")
        try:
            # Supprimer l'index s'il existe déjà pour éviter les conflits
            from elasticsearch import Elasticsearch
            from django.conf import settings
            es = Elasticsearch([settings.ELASTICSEARCH_DSL['default']['hosts']])
            if es.indices.exists(index='ged_documents'):
                self.stdout.write("Index existant, suppression...")
                es.indices.delete(index='ged_documents')
            create_index()
            self.stdout.write(self.style.SUCCESS("Index créé avec succès"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Erreur : {e}"))