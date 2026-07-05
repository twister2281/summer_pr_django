from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework.viewsets import ReadOnlyModelViewSet

from .models import ActivityLog, Enrollment, Kingdom, Notification, SubjectAttempt, TestExam
from .serializers import ActivityLogSerializer, EnrollmentSerializer, KingdomSerializer, NotificationSerializer, SubjectAttemptSerializer, TestExamSerializer


class KingdomViewSet(ReadOnlyModelViewSet):
    queryset = Kingdom.objects.all()
    serializer_class = KingdomSerializer


class TestExamViewSet(ReadOnlyModelViewSet):
    queryset = TestExam.objects.select_related("kingdom").prefetch_related("questions")
    serializer_class = TestExamSerializer


class SubjectAttemptViewSet(ReadOnlyModelViewSet):
    queryset = SubjectAttempt.objects.select_related("subject", "exam", "exam__kingdom").prefetch_related("answers__question")
    serializer_class = SubjectAttemptSerializer


class EnrollmentViewSet(ReadOnlyModelViewSet):
    queryset = Enrollment.objects.select_related("subject", "king", "kingdom")
    serializer_class = EnrollmentSerializer


class ActivityLogViewSet(ReadOnlyModelViewSet):
    queryset = ActivityLog.objects.select_related("actor", "subject", "kingdom")
    serializer_class = ActivityLogSerializer


class NotificationViewSet(ReadOnlyModelViewSet):
    queryset = Notification.objects.select_related("subject")
    serializer_class = NotificationSerializer


router = DefaultRouter()
router.register("kingdoms", KingdomViewSet)
router.register("exams", TestExamViewSet)
router.register("attempts", SubjectAttemptViewSet)
router.register("enrollments", EnrollmentViewSet)
router.register("logs", ActivityLogViewSet)
router.register("notifications", NotificationViewSet)

urlpatterns = [path("", include(router.urls))]
