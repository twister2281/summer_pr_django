from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import ActivityLog, AttemptAnswer, Enrollment, ExamQuestion, Kingdom, SubjectAttempt, TestExam


User = get_user_model()


class RoyalFlowTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.kingdom = Kingdom.objects.create(name="Winterfell")
        self.exam = TestExam.objects.create(kingdom=self.kingdom, code="WIN-001", passing_score=100)
        self.question = ExamQuestion.objects.create(exam=self.exam, text="Зима близко?", correct_answer=True, order=1)

    def test_registration_and_login(self):
        response = self.client.post(
            reverse("home"),
            {
                "action": "register",
                "username": "arya",
                "role": "subject",
                "kingdom": self.kingdom.pk,
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
            },
        )
        self.assertRedirects(response, reverse("dashboard"), fetch_redirect_response=False)
        user = User.objects.get(username="arya")
        self.assertEqual(user.role, User.Role.SUBJECT)

    def test_subject_can_submit_exam_and_king_sees_candidate(self):
        subject = User.objects.create_user(
            username="sansa",
            password="StrongPass123!",
            role=User.Role.SUBJECT,
            kingdom=self.kingdom,
        )
        king = User.objects.create_user(
            username="robb",
            password="StrongPass123!",
            role=User.Role.KING,
            kingdom=self.kingdom,
        )

        self.client.force_login(subject)
        response = self.client.post(
            reverse("subject-dashboard"),
            {"question_%s" % self.question.pk: "True"},
        )
        self.assertRedirects(response, reverse("subject-dashboard"), fetch_redirect_response=False)
        attempt = SubjectAttempt.objects.get(subject=subject, exam=self.exam)
        self.assertTrue(attempt.is_passed)
        self.assertEqual(AttemptAnswer.objects.filter(attempt=attempt).count(), 1)

        self.client.force_login(king)
        response = self.client.get(reverse("king-dashboard"))
        self.assertContains(response, "sansa")

    def test_king_enrollment_limit_is_enforced(self):
        king = User.objects.create_user(
            username="ned",
            password="StrongPass123!",
            role=User.Role.KING,
            kingdom=self.kingdom,
        )
        candidates = []
        for idx in range(3):
            subject = User.objects.create_user(
                username=f"candidate{idx}",
                password="StrongPass123!",
                role=User.Role.SUBJECT,
                kingdom=self.kingdom,
            )
            attempt = SubjectAttempt.objects.create(subject=subject, exam=self.exam, score_percent=100, is_passed=True)
            candidates.append((subject, attempt))
        for subject, _ in candidates:
            Enrollment.objects.create(subject=subject, king=king, kingdom=self.kingdom)

        extra_subject = User.objects.create_user(
            username="extra",
            password="StrongPass123!",
            role=User.Role.SUBJECT,
            kingdom=self.kingdom,
        )
        extra_attempt = SubjectAttempt.objects.create(subject=extra_subject, exam=self.exam, score_percent=100, is_passed=True)

        self.client.force_login(king)
        response = self.client.post(reverse("enroll-subject", args=[extra_attempt.pk]))
        self.assertRedirects(response, reverse("king-dashboard"), fetch_redirect_response=False)
        self.assertFalse(Enrollment.objects.filter(subject=extra_subject).exists())

    def test_export_logs_returns_xlsx(self):
        admin = User.objects.create_superuser(username="admin", password="StrongPass123!")
        ActivityLog.objects.create(action=ActivityLog.Action.LOGIN, actor=admin, kingdom=self.kingdom, details="Logged in")

        self.client.force_login(admin)
        response = self.client.get(reverse("export-logs"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response["Content-Type"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
