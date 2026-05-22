from django.core.management.base import BaseCommand
from documents.classifier import train_model

class Command(BaseCommand):
    help = 'Entraîne le classifieur de types de documents'

    def add_arguments(self, parser):
        parser.add_argument('--force', action='store_true', help='Force le réentraînement')

    def handle(self, *args, **options):
        self.stdout.write("Entraînement du classifieur en cours...")
        train_model(force=options['force'])
        self.stdout.write(self.style.SUCCESS("Terminé"))