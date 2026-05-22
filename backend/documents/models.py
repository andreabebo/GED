import hashlib
from PIL import Image, ImageFilter, ImageEnhance
import pytesseract
import io
from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from .extraction import extract_all_entities

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = "Categories"

class Document(models.Model):
    STATUS_CHOICES = [
        ('DRAFT', 'Brouillon'),
        ('SUBMITTED', 'Soumis'),
        ('IN_REVIEW', 'En validation'),
        ('APPROVED', 'Validé'),
        ('REJECTED', 'Rejeté'),
        ('ARCHIVED', 'Archivé'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to='documents/')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='IN_REVIEW')
    hash_sha256 = models.CharField(max_length=64, blank=True, editable=False)
    extracted_text = models.TextField(blank=True)
    extracted_entities = models.JSONField(default=dict, blank=True)
    document_type = models.CharField(max_length=50, blank=True, default='')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    timestamp_token = models.BinaryField(null=True, blank=True)  # stocke la réponse TSQ
    timestamp_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        # Calcul du hash immédiat
        if self.file:
            self.file.open('rb')
            file_data = self.file.read()
            self.hash_sha256 = hashlib.sha256(file_data).hexdigest()
            self.file.seek(0)
        super().save(*args, **kwargs)
        # Déclencher l'OCR asynchrone (seulement si le fichier existe)
        if self.file:
            from .tasks import process_document_ocr
            process_document_ocr.delay(self.id)
    def __str__(self):
        return self.title

class AuditLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    document = models.ForeignKey(Document, on_delete=models.CASCADE)
    action = models.CharField(max_length=50)
    old_status = models.CharField(max_length=20, blank=True)
    new_status = models.CharField(max_length=20, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} - {self.action} - {self.document.title} - {self.timestamp}"

class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('DEPOSANT', 'Déposant'),
        ('VALIDATEUR', 'Validateur'),
        ('ARCHIVISTE', 'Archiviste'),
        ('ADMIN', 'Administrateur'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    photo = models.ImageField(upload_to='profiles/', blank=True, null=True)
    contact = models.CharField(max_length=20, blank=True)
    address = models.CharField(max_length=255, blank=True)
    company = models.CharField(max_length=100, blank=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='DEPOSANT')
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.user.username} - {self.role}"

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    instance.profile.save()

class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=255)
    message = models.TextField()
    link = models.CharField(max_length=255, blank=True, null=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.title}"