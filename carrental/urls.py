"""URL configuration for the carrental project.

Each path maps a web address to a view. The rentals app owns the tourist pages
and the office pages (/office/).
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('office/', include('rentals.office_urls')),
    path('', include('rentals.urls')),
]

# Car photos on your PC only; the live site maps /media/ in PythonAnywhere's Web tab.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
