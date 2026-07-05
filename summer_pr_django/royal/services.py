from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from .models import ActivityLog, Enrollment, Notification, RoyalUser, SubjectAttempt


def log_action(*, action, actor=None, subject=None, kingdom=None, details=""):
    return ActivityLog.objects.create(
        action=action,
        actor=actor,
        subject=subject,
        kingdom=kingdom,
        details=details,
    )


def evaluate_attempt(attempt: SubjectAttempt) -> SubjectAttempt:
    questions = list(attempt.exam.questions.all())
    answers = {answer.question_id: answer.answer for answer in attempt.answers.select_related("question")}
    correct = 0
    for question in questions:
        if answers.get(question.id) == question.correct_answer:
            correct += 1
    score = round((correct / len(questions)) * 100) if questions else 0
    attempt.score_percent = score
    attempt.is_passed = score >= attempt.exam.passing_score
    attempt.save(update_fields=["score_percent", "is_passed"])
    return attempt


@transaction.atomic
def enroll_subject(*, attempt: SubjectAttempt, king: RoyalUser) -> Enrollment:
    king = RoyalUser.objects.select_for_update().get(pk=king.pk)
    if king.role != RoyalUser.Role.KING:
        raise ValueError("Only kings can enroll subjects.")
    if Enrollment.objects.filter(subject=attempt.subject).exists():
        raise ValueError("Subject is already enrolled.")
    if king.subjects.count() >= 3:
        raise ValueError("The king already has the maximum number of subjects.")
    enrollment = Enrollment.objects.create(
        subject=attempt.subject,
        king=king,
        kingdom=king.kingdom,
    )
    Notification.objects.create(
        subject=attempt.subject,
        title="Вы зачислены в подданные",
        body=f"Король {king.get_full_name() or king.username} зачислил вас в подданные королевства {king.kingdom.name}.",
    )
    if attempt.subject.email:
        send_mail(
            subject="Вы зачислены в подданные",
            message=f"Король {king.get_full_name() or king.username} зачислил вас в подданные королевства {king.kingdom.name}.",
            from_email=None,
            recipient_list=[attempt.subject.email],
            fail_silently=False,
        )
    attempt.reviewed_by = king
    attempt.reviewed_at = timezone.now()
    attempt.save(update_fields=["reviewed_by", "reviewed_at"])
    log_action(
        action=ActivityLog.Action.ENROLLED,
        actor=king,
        subject=attempt.subject,
        kingdom=king.kingdom,
        details=f"Enrolled {attempt.subject.username}",
    )
    return enrollment
