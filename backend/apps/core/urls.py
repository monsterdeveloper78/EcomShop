from django.urls import path
from .views import (
    admin_jobs_list,
    admin_registry_list,
    admin_registry_records,
    admin_reports_summary,
    health_check,
)

urlpatterns = [
    path("health/", health_check, name="health-check"),
    path("admin/registry/", admin_registry_list, name="admin-registry-list"),
    path(
        "admin/registry/<str:model_key>/",
        admin_registry_records,
        name="admin-registry-records",
    ),
    path("admin/reports/summary/", admin_reports_summary, name="admin-reports-summary"),
    path("admin/jobs/", admin_jobs_list, name="admin-jobs-list"),
]
