from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from documents.models import UserProfile

class Command(BaseCommand):
    help = 'Create missing UserProfile for existing users'

    def handle(self, *args, **options):
        created = 0
        for user in User.objects.all():
            if not hasattr(user, 'profile'):
                UserProfile.objects.create(user=user)
                created += 1
                self.stdout.write(f"Profil créé pour {user.username}")
        self.stdout.write(self.style.SUCCESS(f"Terminé. {created} profil(s) créé(s)."))
        