from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Kingdom(models.Model):
    name = models.CharField(max_length=150, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class RoyalUser(AbstractUser):
    class Role(models.TextChoices):
        KING = "king", "Король"
        SUBJECT = "subject", "Подданный"

    role = models.CharField(max_length=16, choices=Role.choices, default=Role.SUBJECT)
    kingdom = models.ForeignKey(Kingdom, on_delete=models.PROTECT, related_name="users", null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["kingdom"],
                condition=Q(role="king"),
                name="unique_king_per_kingdom",
            )
        ]

    def __str__(self) -> str:
        return f"{self.username} ({self.get_role_display()})"

    @property
    def current_enrollment(self):
        return getattr(self, "enrollment", None)


class TestExam(models.Model):
    kingdom = models.OneToOneField(Kingdom, on_delete=models.CASCADE, related_name="exam")
    code = models.CharField(max_length=64, unique=True)
    passing_score = models.PositiveSmallIntegerField(default=100, validators=[MinValueValidator(0), MaxValueValidator(100)])

    class Meta:
        verbose_name = "Тестовое испытание"
        verbose_name_plural = "Тестовые испытания"

    def __str__(self) -> str:
        return f"{self.kingdom} / {self.code}"


class ExamQuestion(models.Model):
    exam = models.ForeignKey(TestExam, on_delete=models.CASCADE, related_name="questions")
    text = models.CharField(max_length=255)
    correct_answer = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self) -> str:
        return self.text


class SubjectAttempt(models.Model):
    subject = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attempts")
    exam = models.ForeignKey(TestExam, on_delete=models.CASCADE, related_name="attempts")
    submitted_at = models.DateTimeField(default=timezone.now)
    score_percent = models.PositiveSmallIntegerField(default=0)
    is_passed = models.BooleanField(default=False)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_attempts",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self) -> str:
        return f"{self.subject} -> {self.exam}"


class AttemptAnswer(models.Model):
    attempt = models.ForeignKey(SubjectAttempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(ExamQuestion, on_delete=models.CASCADE)
    answer = models.BooleanField()

    class Meta:
        unique_together = [["attempt", "question"]]

    def __str__(self) -> str:
        return f"{self.attempt_id}:{self.question_id}"


class Enrollment(models.Model):
    subject = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="enrollment")
    king = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="subjects")
    kingdom = models.ForeignKey(Kingdom, on_delete=models.CASCADE, related_name="enrollments")
    enrolled_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-enrolled_at"]

    def __str__(self) -> str:
        return f"{self.subject} -> {self.king}"


class ActivityLog(models.Model):
    class Action(models.TextChoices):
        REGISTER = "register", "Регистрация"
        LOGIN = "login", "Авторизация"
        TEST_SUBMITTED = "test_submitted", "Прохождение испытания"
        ENROLLED = "enrolled", "Зачисление"
        EXPORT = "export", "Экспорт логов"

    action = models.CharField(max_length=32, choices=Action.choices)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="activity_logs")
    subject = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="subject_activity_logs",
    )
    kingdom = models.ForeignKey(Kingdom, on_delete=models.SET_NULL, null=True, blank=True)
    details = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        return f"{self.get_action_display()} @ {self.created_at:%Y-%m-%d %H:%M}"


class Notification(models.Model):
    subject = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=200)
    body = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title
