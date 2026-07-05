from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import ActivityLog, AttemptAnswer, Enrollment, ExamQuestion, Kingdom, Notification, RoyalUser, SubjectAttempt, TestExam


class ExamQuestionInline(admin.TabularInline):
    model = ExamQuestion
    extra = 0


@admin.register(Kingdom)
class KingdomAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(TestExam)
class TestExamAdmin(admin.ModelAdmin):
    list_display = ("kingdom", "code", "passing_score")
    search_fields = ("code", "kingdom__name")
    inlines = [ExamQuestionInline]


@admin.register(RoyalUser)
class RoyalUserAdmin(UserAdmin):
    model = RoyalUser
    list_display = ("username", "role", "kingdom", "is_staff")
    list_filter = ("role", "kingdom", "is_staff", "is_superuser")
    fieldsets = UserAdmin.fieldsets + (("Royal profile", {"fields": ("role", "kingdom")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Royal profile", {"fields": ("role", "kingdom")}),)
    search_fields = ("username", "first_name", "last_name", "kingdom__name")


@admin.register(SubjectAttempt)
class SubjectAttemptAdmin(admin.ModelAdmin):
    list_display = ("subject", "exam", "score_percent", "is_passed", "submitted_at", "reviewed_by")
    list_filter = ("is_passed", "exam__kingdom")
    search_fields = ("subject__username", "exam__code")
    readonly_fields = ("submitted_at", "score_percent", "is_passed", "reviewed_by", "reviewed_at")


@admin.register(AttemptAnswer)
class AttemptAnswerAdmin(admin.ModelAdmin):
    list_display = ("attempt", "question", "answer")
    list_filter = ("answer",)


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("subject", "king", "kingdom", "enrolled_at")
    search_fields = ("subject__username", "king__username", "kingdom__name")


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("action", "actor", "subject", "kingdom", "created_at")
    list_filter = ("action", "kingdom")
    search_fields = ("details", "actor__username", "subject__username")
    readonly_fields = tuple(field.name for field in ActivityLog._meta.fields)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("title", "subject", "is_read", "created_at")
    list_filter = ("is_read",)
    search_fields = ("title", "body", "subject__username")
