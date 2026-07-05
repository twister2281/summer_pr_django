from rest_framework import serializers

from .models import ActivityLog, AttemptAnswer, Enrollment, ExamQuestion, Kingdom, Notification, RoyalUser, SubjectAttempt, TestExam


class KingdomSerializer(serializers.ModelSerializer):
    class Meta:
        model = Kingdom
        fields = ["id", "name"]


class ExamQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExamQuestion
        fields = ["id", "text", "correct_answer", "order"]


class TestExamSerializer(serializers.ModelSerializer):
    questions = ExamQuestionSerializer(many=True, read_only=True)
    kingdom = KingdomSerializer(read_only=True)

    class Meta:
        model = TestExam
        fields = ["id", "kingdom", "code", "passing_score", "questions"]


class AttemptAnswerSerializer(serializers.ModelSerializer):
    question = ExamQuestionSerializer(read_only=True)

    class Meta:
        model = AttemptAnswer
        fields = ["id", "question", "answer"]


class SubjectAttemptSerializer(serializers.ModelSerializer):
    subject = serializers.CharField(source="subject.username", read_only=True)
    exam = TestExamSerializer(read_only=True)
    answers = AttemptAnswerSerializer(many=True, read_only=True)

    class Meta:
        model = SubjectAttempt
        fields = ["id", "subject", "exam", "submitted_at", "score_percent", "is_passed", "answers"]


class EnrollmentSerializer(serializers.ModelSerializer):
    subject = serializers.CharField(source="subject.username", read_only=True)
    king = serializers.CharField(source="king.username", read_only=True)
    kingdom = KingdomSerializer(read_only=True)

    class Meta:
        model = Enrollment
        fields = ["id", "subject", "king", "kingdom", "enrolled_at"]


class ActivityLogSerializer(serializers.ModelSerializer):
    actor = serializers.CharField(source="actor.username", read_only=True)
    subject = serializers.CharField(source="subject.username", read_only=True)
    kingdom = KingdomSerializer(read_only=True)

    class Meta:
        model = ActivityLog
        fields = ["id", "action", "actor", "subject", "kingdom", "details", "created_at"]


class NotificationSerializer(serializers.ModelSerializer):
    subject = serializers.CharField(source="subject.username", read_only=True)

    class Meta:
        model = Notification
        fields = ["id", "subject", "title", "body", "is_read", "created_at"]
