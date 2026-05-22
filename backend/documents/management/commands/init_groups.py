from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from documents.models import Document

class Command(BaseCommand):
    help = 'Crée les groupes Deposant, Validateur, Archiviste et leurs permissions'

    def handle(self, *args, **options):
        ct = ContentType.objects.get_for_model(Document)

        # Permissions personnalisées
        can_validate, _ = Permission.objects.get_or_create(
            codename='can_validate',
            name='Peut valider un document',
            content_type=ct,
        )
        can_archive, _ = Permission.objects.get_or_create(
            codename='can_archive',
            name='Peut archiver un document',
            content_type=ct,
        )

        # Groupes
        deposant, _ = Group.objects.get_or_create(name='Déposant')
        validateur, _ = Group.objects.get_or_create(name='Validateur')
        archiviste, _ = Group.objects.get_or_create(name='Archiviste')

        # Ajout des permissions
        validateur.permissions.add(can_validate)
        archiviste.permissions.add(can_archive)

        self.stdout.write(self.style.SUCCESS('Groupes et permissions créés'))