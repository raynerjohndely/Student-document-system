from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import SimpleRouter

from accounts import api as auth
from notifications.api import Notifications
from reports import api as reports
from requests_management import api
from . import web

router = SimpleRouter(use_regex_path=False)
router.register("documents", api.Catalog, basename="document")
router.register("requests", api.Requests, basename="request")
router.register("notifications", Notifications, basename="notification")
api_urlpatterns = [
    path("api/auth/register/", auth.Register.as_view()),
    path("api/auth/login/", auth.Login.as_view()),
    path("api/auth/token/refresh/", auth.Refresh.as_view()),
    path("api/auth/logout/", auth.Logout.as_view()),
    path("api/auth/profile/", auth.Profile.as_view()),
    path("api/staff/assigned-requests/", api.Assigned.as_view({"get": "list"})),
    path("api/attachments/<int:pk>/download/", api.AttachmentDownload.as_view()),
    path("api/reports/dashboard/", reports.Report.as_view()),
    path("api/reports/requests/", reports.RequestReport.as_view()),
    path("api/reports/processing-time/", reports.ProcessingTime.as_view()),
    path("api/reports/staff-performance/", reports.StaffPerformance.as_view()),
    path("api/schema/", SpectacularAPIView.as_view(authentication_classes=[], permission_classes=[]), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema", authentication_classes=[], permission_classes=[])),
    path("api/", include(router.urls)),
]
urlpatterns = [*api_urlpatterns, path("", include(web.urlpatterns))]
