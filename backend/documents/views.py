from pydoc import doc

from rest_framework import viewsets, generics, status
from rest_framework.decorators import api_view, action, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.contrib.auth.models import User
from django.http import HttpResponse
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from django.db.models import Count, Avg, F, Q
from django.db.models.functions import TruncDate
from datetime import timedelta
from django.utils import timezone
import textwrap
import re
from .models import Document, AuditLog, Category, Notification
from .serializers import (
    DocumentSerializer, AuditLogSerializer, UserSerializer,
    UserCreateSerializer, UserUpdateSerializer, CategorySerializer,
    NotificationSerializer
)

from .timestamp import timestamp_document
from .search import search_documents
from .notifications import send_status_change_notification
from .permissions import IsAdminUser, IsAdminOrSelf, IsAuthenticatedOrReadOnly

# ================== CATEGORY VIEWSET ==================
class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all().order_by('name')
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        queryset = super().get_queryset()
        name = self.request.query_params.get('name', '')
        if name:
            queryset = queryset.filter(name__icontains=name)
        return queryset

# ================== DOCUMENT VIEWSET ==================
class DocumentViewSet(viewsets.ModelViewSet):
    queryset = Document.objects.all()
    serializer_class = DocumentSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def perform_create(self, serializer):
        if self.request.user and self.request.user.is_authenticated:
            doc = serializer.save(user=self.request.user)
        else:
            default_user = User.objects.first()
            if not default_user:
                default_user = User.objects.create_superuser(
                    username='admin', email='admin@example.com', password='admin123'
                )
            doc = serializer.save(user=default_user)
        # Notification de création
        Notification.objects.create(
            user=doc.user,
            title="Document créé",
            message=f"Votre document '{doc.title}' a été créé avec succès.",
            link=f"/documents/{doc.id}"
        )

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            queryset = Document.objects.all()
        else:
            queryset = Document.objects.filter(user=user)

        search = self.request.query_params.get('search', '')
        category_id = self.request.query_params.get('category', '')
        status_param = self.request.query_params.get('status', '')
        user_id = self.request.query_params.get('user', '')

        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) |
                Q(extracted_text__icontains=search) |
                Q(extracted_entities__icontains=search)
            )
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        if status_param:
            queryset = queryset.filter(status=status_param)
        if user_id and user.is_superuser:
            queryset = queryset.filter(user_id=user_id)
        return queryset

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        if not request.user.is_superuser and instance.user != request.user:
            return Response(
                {'error': 'Vous ne pouvez modifier que vos propres documents'},
                status=status.HTTP_403_FORBIDDEN
            )
        old_category = instance.category
        old_title = instance.title
        response = super().update(request, *args, **kwargs)
        new_category = instance.category
        new_title = instance.title
        if old_category != new_category:
            AuditLog.objects.create(
                user=request.user,
                document=instance,
                action='CHANGE_CATEGORY',
                old_status='',
                new_status='',
            )
            Notification.objects.create(
                user=instance.user,
                title="Catégorie modifiée",
                message=f"La catégorie du document '{instance.title}' a été modifiée.",
                link=f"/documents/{instance.id}"
            )
        if old_title != new_title:
            Notification.objects.create(
                user=instance.user,
                title="Titre modifié",
                message=f"Le titre du document a été changé en '{new_title}'.",
                link=f"/documents/{instance.id}"
            )
        return response

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if not request.user.is_superuser and instance.user != request.user:
            return Response(
                {'error': 'Vous ne pouvez supprimer que vos propres documents'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=['post'])
    def change_status(self, request, pk=None):
        doc = self.get_object()
        old_status = doc.status
        new_status = request.data.get('status')
        if new_status not in dict(Document.STATUS_CHOICES):
            return Response(
                {'error': 'Statut invalide'},
                status=status.HTTP_400_BAD_REQUEST
            )
        user = request.user
        if not user.is_authenticated:
            return Response(
                {'error': 'Authentification requise'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        if user.profile.role == 'ADMIN':
            pass
        elif new_status == 'APPROVED' and user.profile.role != 'VALIDATEUR':
            return Response(
                {'error': 'Seul un validateur peut approuver'},
                status=status.HTTP_403_FORBIDDEN
            )
        elif new_status == 'ARCHIVED' and user.profile.role != 'ARCHIVISTE':
            return Response(
                {'error': 'Seul un archiviste peut archiver'},
                status=status.HTTP_403_FORBIDDEN
            )
        doc.status = new_status
        if new_status == 'APPROVED':
            timestamp_document(doc)
        doc.save()
        AuditLog.objects.create(
            user=user,
            document=doc,
            action='CHANGE_STATUS',
            old_status=old_status,
            new_status=new_status
        )
        # Notification au propriétaire si différent de l'utilisateur actuel
        if doc.user != user:
            Notification.objects.create(
                user=doc.user,
                title="Statut modifié",
                message=f"Le statut de votre document '{doc.title}' est passé de {old_status} à {new_status}.",
                link=f"/documents/{doc.id}"
            )
        if doc.user.email:
            try:
                send_status_change_notification(doc, old_status, new_status, doc.user.email)
            except Exception as e:
                print(f"Erreur envoi email: {e}")
        return Response({'status': doc.status})

    @action(detail=True, methods=['get'])
    def export_pdf(self, request, pk=None):
        doc = self.get_object()
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="document_{doc.id}.pdf"'
        p = canvas.Canvas(response, pagesize=A4)
        width, height = A4
        y = height - 30
        p.drawString(30, y, f"Titre : {doc.title}")
        y -= 20
        p.drawString(30, y, f"ID : {doc.id}")
        y -= 20
        p.drawString(30, y, f"Statut : {doc.status}")
        y -= 20
        p.drawString(30, y, f"Hash SHA256 : {doc.hash_sha256[:32]}...")
        y -= 20
        p.drawString(30, y, f"Créé le : {doc.created_at.strftime('%d/%m/%Y %H:%M')}")
        y -= 30
        p.drawString(30, y, "Texte OCR complet :")
        y -= 15
        text = doc.extracted_text or ""
        wrapped_lines = []
        for line in text.split('\n'):
            wrapped_lines.extend(textwrap.wrap(line, width=80, break_long_words=True))
        for line in wrapped_lines:
            p.drawString(30, y, line)
            y -= 15
            if y < 50:
                p.showPage()
                y = height - 30
        p.save()
        return response

# ================== AUTRES VUES ==================
@api_view(['GET'])
def search_view(request):
    q = request.query_params.get('q', '')
    if not q:
        return Response({'error': 'Paramètre q manquant'}, status=400)
    results = search_documents(q)
    return Response(results)

class AuditLogListView(generics.ListAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return AuditLog.objects.all().order_by('-timestamp')
        return AuditLog.objects.filter(user=user).order_by('-timestamp')

@api_view(['GET'])
def dashboard_stats(request):
    total_docs = Document.objects.count()
    by_status = dict(Document.objects.values_list('status').annotate(count=Count('id')))
    last_7_days = timezone.now() - timedelta(days=7)
    docs_per_day = Document.objects.filter(created_at__gte=last_7_days) \
        .annotate(day=TruncDate('created_at')) \
        .values('day') \
        .annotate(count=Count('id')) \
        .order_by('day')
    from django.db.models import ExpressionWrapper, DurationField
    avg_time = AuditLog.objects.filter(action='CHANGE_STATUS', new_status='APPROVED') \
        .annotate(duration=ExpressionWrapper(F('timestamp') - F('document__created_at'), output_field=DurationField())) \
        .aggregate(avg_days=Avg('duration'))
    avg_days_value = 0
    if avg_time['avg_days']:
        avg_days_value = avg_time['avg_days'].total_seconds() / 86400.0
    return Response({
        'total_documents': total_docs,
        'by_status': by_status,
        'documents_per_day': list(docs_per_day),
        'average_validation_days': round(avg_days_value, 1),
    })

@api_view(['GET'])
def document_types(request):
    types = Document.objects.exclude(document_type='').values_list('document_type', flat=True).distinct()
    return Response(list(types))

@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    serializer = UserCreateSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdminOrSelf]

    def get_serializer_class(self):
        if self.action == 'create':
            return UserCreateSerializer
        if self.action in ['update', 'partial_update']:
            return UserUpdateSerializer
        return UserSerializer

    def get_permissions(self):
        if self.action == 'list':
            self.permission_classes = [IsAdminUser]
        elif self.action == 'destroy':
            self.permission_classes = [IsAdminUser]
        else:
            self.permission_classes = [IsAdminOrSelf]
        return super().get_permissions()

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            queryset = User.objects.all()
        else:
            queryset = User.objects.filter(id=user.id)
        email = self.request.query_params.get('email', '')
        contact = self.request.query_params.get('contact', '')
        if email:
            queryset = queryset.filter(email__icontains=email)
        if contact:
            queryset = queryset.filter(profile__contact__icontains=contact)
        return queryset

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def change_password(request):
    user = request.user
    old_password = request.data.get('old_password')
    new_password = request.data.get('new_password')
    confirm_password = request.data.get('confirm_password')
    if not old_password or not new_password or not confirm_password:
        return Response({'error': 'Tous les champs sont requis'}, status=400)
    if not user.check_password(old_password):
        return Response({'error': 'Ancien mot de passe incorrect'}, status=400)
    if new_password != confirm_password:
        return Response({'error': 'Les nouveaux mots de passe ne correspondent pas'}, status=400)
    if len(new_password) < 6:
        return Response({'error': 'Le mot de passe doit contenir au moins 6 caractères'}, status=400)
    user.set_password(new_password)
    user.save()
    return Response({'message': 'Mot de passe modifié avec succès'}, status=200)

@api_view(['GET'])
def keyword_suggestions(request):
    docs = Document.objects.all().order_by('-created_at')[:100]
    word_count = {}
    stopwords = {
        'le', 'la', 'les', 'des', 'de', 'du', 'et', 'à', 'dans', 'pour', 'par', 'sur', 'avec', 'sans', 'est', 'sont',
        'avoir', 'être', 'cette', 'cet', 'ces', 'peut', 'peuvent', 'fait', 'faire', 'plus', 'moins', 'très', 'bien',
        'comme', 'ou', 'si', 'car', 'donc', 'or', 'ni', 'mais', 'en', 'un', 'une', 'des', 'ce', 'cette', 'ces', 'il',
        'elle', 'on', 'nous', 'vous', 'ils', 'elles'
    }
    for doc in docs:
        text = (doc.title + ' ' + (doc.extracted_text or '')).lower()
        words = re.findall(r'\b[a-zéèêëàâçôûîù]{3,}\b', text)
        for w in words:
            if w not in stopwords:
                word_count[w] = word_count.get(w, 0) + 1
    sorted_words = sorted(word_count.items(), key=lambda x: x[1], reverse=True)[:20]
    return Response([{'word': w, 'count': c} for w, c in sorted_words])

@api_view(['GET'])
def document_summary(request, pk):
    try:
        doc = Document.objects.get(pk=pk)
        text = doc.extracted_text or ''
        summary = text[:300]
        if len(text) > 300:
            last_space = summary.rfind(' ')
            if last_space > 200:
                summary = summary[:last_space] + '...'
            else:
                summary = summary + '...'
        return Response({'summary': summary})
    except Document.DoesNotExist:
        return Response({'error': 'Document non trouvé'}, status=404)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def me(request):
    serializer = UserSerializer(request.user)
    return Response(serializer.data)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def unread_notifications_count(request):
    count = Notification.objects.filter(user=request.user, is_read=False).count()
    return Response({'count': count})

# ================== NOTIFICATION VIEWSET ==================
class NotificationViewSet(viewsets.ModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    queryset = Notification.objects.none()   # requis pour le DefaultRouter

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user).order_by('-created_at')

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        notif = self.get_object()
        notif.is_read = True
        notif.save()
        return Response({'status': 'read'})

    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        self.get_queryset().update(is_read=True)
        return Response({'status': 'all_read'})