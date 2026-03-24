from django.contrib import admin
from django.urls import path, include
from django.shortcuts import redirect
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Backwards-compatible redirects
    path('admin_dashboard', lambda request: redirect('/admin/')),
    path('admin_dashboard/', lambda request: redirect('/admin/')),

    # Force login
    path('', lambda request: redirect('/login/')),

    path('admin/', admin.site.urls),

    # Authentication
    path('login/', include('accounts.urls')),
    path('dashboard/', include('dashboard.urls')),

   path('panel/', include('glaucoma_detection.admin_urls')),


    # Screening flow
    path('upload/', include('data_acquisition.urls')),
    path('detect/', include('glaucoma_detection.urls')),
    path('report/', include('reports.urls')),
    path('detect/', include('glaucoma_detection.urls')),
    path('detect/admin/', include('glaucoma_detection.admin_urls')),


]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
