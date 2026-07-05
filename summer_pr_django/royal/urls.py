from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("logout/", views.logout_view, name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("dashboard/subject/", views.subject_dashboard, name="subject-dashboard"),
    path("dashboard/king/", views.king_dashboard, name="king-dashboard"),
    path("dashboard/king/attempts/<int:attempt_id>/", views.attempt_detail, name="attempt-detail"),
    path("dashboard/king/enroll/<int:attempt_id>/", views.enroll_view, name="enroll-subject"),
    path("logs/export/", views.export_logs, name="export-logs"),
]
