from django.core.mail import send_mail
from django.conf import settings

def send_status_change_notification(document, old_status, new_status, user_email):
    """Envoie un email à l'utilisateur concerné lors d'un changement de statut."""
    subject = f"Changement de statut du document '{document.title}'"
    message = f"""
Bonjour,

Le statut de votre document "{document.title}" (ID: {document.id}) est passé de "{old_status}" à "{new_status}".

Vous pouvez consulter le document sur la plateforme GED.

Cordialement,
L'équipe GED Archives
"""
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [user_email],
        fail_silently=False,
    )