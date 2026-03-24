from django.contrib import admin
from .models import DetectionResult

@admin.register(DetectionResult)
class DetectionResultAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'prediction',
        'confidence',
        'probability',
        'created_at',
    )
    list_filter = ('prediction', 'created_at')
    search_fields = ('user__username',)
