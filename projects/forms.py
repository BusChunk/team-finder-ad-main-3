from django import forms

from projects.models import Project
from users.validators import validate_github_url


class ProjectForm(forms.ModelForm):
    """Форма создания и редактирования проекта."""

    status = forms.ChoiceField(
        label="Статус",
        choices=(
            (Project.STATUS_OPEN, "Открыт"),
            (Project.STATUS_CLOSED, "Закрыт"),
        ),
        initial=Project.STATUS_OPEN,
    )

    class Meta:
        model = Project
        fields = ["name", "description", "github_url", "status"]
        labels = {
            "name": "Название проекта",
            "description": "Описание проекта",
            "github_url": "Ссылка на GitHub",
        }
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Название проекта"}),
            "description": forms.Textarea(
                attrs={"rows": 5, "placeholder": "Расскажите о проекте"}
            ),
            "github_url": forms.URLInput(
                attrs={"placeholder": "https://github.com/username/project"}
            ),
        }

    def clean_github_url(self) -> str:
        github_url = self.cleaned_data.get("github_url", "")
        validate_github_url(github_url)
        return github_url
