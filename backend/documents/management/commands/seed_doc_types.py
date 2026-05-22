from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from documents.models import Document
from django.core.files.base import ContentFile

EXAMPLES = [
    ("Facture EDF - mai 2025", "FACTURE", "facture_edf.pdf",
     "Montant total : 125,50€ TTC. Date d'émission : 12/05/2025. Période du 01/04/2025 au 30/04/2025. Numéro de facture : F-2025-042."),
    ("CV développeur fullstack", "CV", "cv_dev.pdf",
     "Expérience : 5 ans en Python, Django, React. Formation : Master en informatique. Compétences : Docker, PostgreSQL, REST API."),
    ("Contrat CDI - société X", "CONTRAT", "contrat_cdi.pdf",
     "Entre les soussignés, il a été convenu ce qui suit : Article 1 – Durée indéterminée. Salaire brut mensuel : 3000€. Prise d'effet au 01/06/2025."),
    ("Rapport d'activité 2024", "RAPPORT", "rapport_2024.pdf",
     "Rapport annuel de la société. Chiffre d'affaires : 1 200 000€, résultat net : 150 000€. Perspectives 2025."),
    ("Attestation de travail", "ATTESTATION", "attestation.pdf",
     "Je soussigné, atteste que M. Dupont travaille dans l'entreprise depuis le 01/01/2020."),
    ("Demande de congés", "DEMANDE", "demande_conges.pdf",
     "Je sollicite une autorisation d'absence du 15 au 30 juillet 2025.")
]

class Command(BaseCommand):
    help = 'Ajoute des documents d’exemple pour entraîner le classifieur'

    def handle(self, *args, **options):
        user = User.objects.first()
        if not user:
            user = User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
        created_count = 0
        for title, dtype, fname, text in EXAMPLES:
            doc, created = Document.objects.get_or_create(
                title=title,
                defaults={
                    'user': user,
                    'document_type': dtype,
                    'extracted_text': text,
                    'status': 'APPROVED'
                }
            )
            if created:
                doc.file.save(fname, ContentFile(b'fake pdf content'), save=True)
                created_count += 1
                self.stdout.write(f"Ajouté : {title} -> {dtype}")
        self.stdout.write(self.style.SUCCESS(f"Seeding terminé. {created_count} documents ajoutés."))