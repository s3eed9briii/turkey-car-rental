"""URL configuration for the carrental project.

Each path maps a web address to a view. The rentals app owns the tourist pages
and the office pages (/office/).
"""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('office/', include('rentals.office_urls')),
    path('', include('rentals.urls')),
]
