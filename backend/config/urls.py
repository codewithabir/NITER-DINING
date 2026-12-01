from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def api_root(_request):
    return JsonResponse({
        "status": "ok",
        "service": "NITER DINING API",
        "endpoints": {
            "api": "/api/v1/",
            "admin": "/django-admin/",
        },
    })


urlpatterns = [
    path("", api_root),
    path("django-admin/", admin.site.urls),
    path("api/v1/", include("apps.accounts.urls")),
    path("api/v1/", include("apps.dining.urls")),
    path("api/v1/", include("apps.finance.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
