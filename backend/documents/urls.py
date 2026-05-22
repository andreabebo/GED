from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'documents', views.DocumentViewSet)
router.register(r'users', views.UserViewSet)
router.register(r'categories', views.CategoryViewSet)
router.register(r'notifications', views.NotificationViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('search/', views.search_view, name='search'),
    path('audit/', views.AuditLogListView.as_view(), name='audit-log'),
    path('dashboard/', views.dashboard_stats, name='dashboard'),
    path('me/', views.me, name='me'),
    path('register/', views.register, name='register'),
    path('document-types/', views.document_types, name='document-types'),
    path('change-password/', views.change_password, name='change-password'),
    path('suggestions/', views.keyword_suggestions, name='suggestions'),
    path('documents/<int:pk>/summary/', views.document_summary, name='document-summary'),
    path('notifications/unread_count/', views.unread_notifications_count, name='unread-count'),
]