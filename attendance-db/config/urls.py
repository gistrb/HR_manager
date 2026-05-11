from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/internal/", include("core.urls")),
    path("api/public/", include("core.public_urls")),
]
