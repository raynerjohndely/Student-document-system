from django.conf import settings
from django.http import FileResponse, Http404
from django.urls import path
from django.views.decorators.http import require_safe

from .urls import api_urlpatterns


@require_safe
def download_apk(request):
    if not settings.DEBUG:
        raise Http404
    package = settings.BASE_DIR / "apk" / "student-records-phone.apk"
    try:
        stream = package.open("rb")
    except FileNotFoundError as error:
        raise Http404("The phone APK is being prepared.") from error
    return FileResponse(stream, as_attachment=True, content_type="application/vnd.android.package-archive")


urlpatterns = [*api_urlpatterns, path("download/", download_apk, name="phone-apk")]
