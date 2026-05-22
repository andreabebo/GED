from django.apps import AppConfig

class DocumentsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'documents'

    def ready(self):
        # L'index Elasticsearch sera créé via la commande `init_es`
        # pour éviter les problèmes de connexion au démarrage
        pass