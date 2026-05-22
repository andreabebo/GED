from django.core.management.base import BaseCommand
from django.conf import settings
import boto3
from botocore.client import Config
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Crée le bucket MinIO s\'il n\'existe pas'

    def handle(self, *args, **options):
        s3 = boto3.client(
            's3',
            endpoint_url=settings.AWS_S3_ENDPOINT_URL,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            config=Config(signature_version=settings.AWS_S3_SIGNATURE_VERSION),
            region_name=settings.AWS_S3_REGION_NAME,
            verify=False
        )
        bucket = settings.AWS_STORAGE_BUCKET_NAME
        try:
            s3.head_bucket(Bucket=bucket)
            self.stdout.write(self.style.SUCCESS(f'Bucket {bucket} existe déjà'))
        except Exception:
            self.stdout.write(f'Bucket {bucket} inexistant, création...')
            try:
                s3.create_bucket(Bucket=bucket)
                self.stdout.write(self.style.SUCCESS(f'Bucket {bucket} créé'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'Erreur création bucket: {e}'))