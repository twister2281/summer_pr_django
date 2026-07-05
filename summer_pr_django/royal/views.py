from io import BytesIO

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from openpyxl import Workbook

from .forms import RoyalAuthenticationForm, RegistrationForm, SubjectAttemptForm
from .models import ActivityLog, AttemptAnswer, Notification, RoyalUser, SubjectAttempt, TestExam
from .services import enroll_subject, evaluate_attempt, log_action


def home(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    login_form = RoyalAuthenticationForm(request, data=request.POST or None)
    registration_form = RegistrationForm(request.POST or None)

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "login" and login_form.is_valid():
            user = login_form.get_user()
            login(request, user)
            log_action(action=ActivityLog.Action.LOGIN, actor=user, kingdom=user.kingdom, details="User logged in")
            return redirect("dashboard")
        if action == "register" and registration_form.is_valid():
            user = registration_form.save()
            login(request, user)
            log_action(action=ActivityLog.Action.REGISTER, actor=user, kingdom=user.kingdom, details="User registered")
            return redirect("dashboard")

    return render(
        request,
        "royal/home.html",
        {"login_form": login_form, "registration_form": registration_form},
    )


@login_required
def logout_view(request):
    logout(request)
    return redirect("home")


@login_required
def dashboard(request):
    if request.user.role == RoyalUser.Role.KING:
        return redirect("king-dashboard")
    return redirect("subject-dashboard")


@login_required
def subject_dashboard(request):
    if request.user.role != RoyalUser.Role.SUBJECT:
        return HttpResponseForbidden("Only subjects can access this page.")

    exam = TestExam.objects.filter(kingdom=request.user.kingdom).prefetch_related("questions").first()
    questions = list(exam.questions.all()) if exam else []
    latest_attempt = (
        SubjectAttempt.objects.filter(subject=request.user, exam=exam).prefetch_related("answers__question").first()
        if exam
        else None
    )
    passed_attempt = (
        SubjectAttempt.objects.filter(subject=request.user, exam=exam, is_passed=True)
        .prefetch_related("answers__question")
        .first()
        if exam
        else None
    )
    enrollment = request.user.enrollment if hasattr(request.user, "enrollment") else None
    form = None

    if exam and not passed_attempt:
        form = SubjectAttemptForm(request.POST or None, questions=questions)
        if request.method == "POST" and form.is_valid():
            with transaction.atomic():
                attempt = SubjectAttempt.objects.create(subject=request.user, exam=exam)
                for question in questions:
                    AttemptAnswer.objects.create(
                        attempt=attempt,
                        question=question,
                        answer=form.cleaned_data[f"question_{question.pk}"] == "True",
                    )
                evaluate_attempt(attempt)
                log_action(
                    action=ActivityLog.Action.TEST_SUBMITTED,
                    actor=request.user,
                    subject=request.user,
                    kingdom=request.user.kingdom,
                    details=f"Score: {attempt.score_percent}",
                )
            messages.success(request, "Испытание сохранено.")
            return redirect("subject-dashboard")

    return render(
        request,
        "royal/subject_dashboard.html",
        {
            "exam": exam,
            "questions": questions,
            "form": form,
            "latest_attempt": latest_attempt,
            "passed_attempt": passed_attempt,
            "enrollment": enrollment,
            "notifications": request.user.notifications.all()[:10],
        },
    )


@login_required
def king_dashboard(request):
    if request.user.role != RoyalUser.Role.KING:
        return HttpResponseForbidden("Only kings can access this page.")

    qualified_attempts = (
        SubjectAttempt.objects.filter(
            exam__kingdom=request.user.kingdom,
            is_passed=True,
            subject__enrollment__isnull=True,
        )
        .select_related("subject", "exam")
        .prefetch_related("answers__question")
    )
    subject_count = request.user.subjects.count()
    return render(
        request,
        "royal/king_dashboard.html",
        {
            "attempts": qualified_attempts,
            "subject_count": subject_count,
            "limit": 3,
            "activity_logs": ActivityLog.objects.filter(actor=request.user).all()[:10],
        },
    )


@login_required
def attempt_detail(request, attempt_id):
    if request.user.role != RoyalUser.Role.KING:
        return HttpResponseForbidden("Only kings can access this page.")
    attempt = get_object_or_404(
        SubjectAttempt.objects.select_related("subject", "exam", "exam__kingdom").prefetch_related("answers__question"),
        pk=attempt_id,
        exam__kingdom=request.user.kingdom,
    )
    return render(request, "royal/attempt_detail.html", {"attempt": attempt})


@login_required
def enroll_view(request, attempt_id):
    if request.method != "POST":
        return HttpResponseForbidden("POST required.")
    attempt = get_object_or_404(
        SubjectAttempt.objects.select_related("subject", "exam", "exam__kingdom"),
        pk=attempt_id,
        exam__kingdom=request.user.kingdom,
        is_passed=True,
    )
    try:
        enroll_subject(attempt=attempt, king=request.user)
    except ValueError as exc:
        messages.error(request, str(exc))
        return redirect("king-dashboard")
    messages.success(request, f"{attempt.subject.username} зачислен.")
    return redirect("king-dashboard")


@login_required
def export_logs(request):
    if not request.user.is_staff:
        return HttpResponseForbidden("Only staff can export logs.")

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Logs"
    sheet.append(["ID", "Action", "Actor", "Subject", "Kingdom", "Details", "Created at"])
    for log in ActivityLog.objects.select_related("actor", "subject", "kingdom").all():
        sheet.append(
            [
                log.id,
                log.get_action_display(),
                log.actor.username if log.actor else "",
                log.subject.username if log.subject else "",
                log.kingdom.name if log.kingdom else "",
                log.details,
                timezone.localtime(log.created_at).strftime("%Y-%m-%d %H:%M:%S"),
            ]
        )

    buffer = BytesIO()
    workbook.save(buffer)
    buffer.seek(0)
    log_action(action=ActivityLog.Action.EXPORT, actor=request.user, details="Exported activity logs")
    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = 'attachment; filename="activity_logs.xlsx"'
    return response
