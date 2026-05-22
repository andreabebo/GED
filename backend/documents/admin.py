from django.contrib import admin
from .models import Document, AuditLog, UserProfile, Category, Notification

@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'user', 'status', 'hash_sha256', 'created_at')
    readonly_fields = ('hash_sha256', 'extracted_text', 'created_at', 'updated_at')
    fields = ('title', 'user', 'file', 'status', 'hash_sha256', 'extracted_text', 'created_at', 'updated_at')
    search_fields = ('title', 'extracted_text')

    def save_model(self, request, obj, form, change):
        old_status = None
        if change:
            original = Document.objects.get(pk=obj.pk)
            old_status = original.status
        super().save_model(request, obj, form, change)
        if change and old_status != obj.status:
            AuditLog.objects.create(
                user=request.user,
                document=obj,
                action='CHANGE_STATUS',
                old_status=old_status,
                new_status=obj.status
            )

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'document', 'action', 'old_status', 'new_status', 'timestamp')
    list_filter = ('action', 'timestamp')
    search_fields = ('user__username', 'document__title')

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'contact', 'is_active')
    list_filter = ('role', 'is_active')
    search_fields = ('user__username', 'contact')

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'description', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('name',)

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'title', 'is_read', 'created_at')
    list_filter = ('is_read', 'created_at')
    search_fields = ('user__username', 'title')