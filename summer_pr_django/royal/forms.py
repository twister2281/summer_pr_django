from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import ExamQuestion, Kingdom, RoyalUser


class RegistrationForm(UserCreationForm):
    username = forms.CharField(label="Логин")
    role = forms.ChoiceField(choices=RoyalUser.Role.choices, label="Роль")
    kingdom = forms.ModelChoiceField(queryset=Kingdom.objects.none(), label="Королевство")

    class Meta(UserCreationForm.Meta):
        model = RoyalUser
        fields = ("username", "role", "kingdom", "password1", "password2")

    def __init__(self, *args, kingdom_queryset=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["kingdom"].queryset = kingdom_queryset or Kingdom.objects.all()

    def clean(self):
        cleaned_data = super().clean()
        role = cleaned_data.get("role")
        kingdom = cleaned_data.get("kingdom")
        if role == RoyalUser.Role.KING and kingdom and kingdom.users.filter(role=RoyalUser.Role.KING).exists():
            self.add_error("kingdom", "У этого королевства уже есть король.")
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = self.cleaned_data["role"]
        user.kingdom = self.cleaned_data["kingdom"]
        if commit:
            user.save()
        return user


class RoyalAuthenticationForm(AuthenticationForm):
    username = forms.CharField(label="Логин")


class SubjectAttemptForm(forms.Form):
    def __init__(self, *args, questions: list[ExamQuestion], **kwargs):
        super().__init__(*args, **kwargs)
        for question in questions:
            self.fields[f"question_{question.pk}"] = forms.ChoiceField(
                label=question.text,
                choices=((True, "True"), (False, "False")),
                widget=forms.RadioSelect,
                required=True,
            )

    def answers(self):
        result = {}
        for name, value in self.cleaned_data.items():
            if name.startswith("question_"):
                result[int(name.split("_", 1)[1])] = value == "True"
        return result
