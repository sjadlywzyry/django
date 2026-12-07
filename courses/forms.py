from django import forms
from django.utils import timezone

from .models import Course, CourseMaterial, CourseSession, Enrollment


DATETIME_FORMAT = "%Y-%m-%dT%H:%M"
DATETIME_INPUT_FORMATS = [
    DATETIME_FORMAT,
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d %H:%M:%S",
]


def _add_form_control(fields):
    for field in fields.values():
        field.widget.attrs.setdefault("class", "form-input")


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = [
            "title",
            "subject",
            "description",
            "capacity",
            "starts_at",
            "ends_at",
            "fee",
            "delivery_mode",
            "status",
        ]
        widgets = {
            "title": forms.TextInput(
                attrs={"placeholder": "مثلا برنامه‌نویسی وب با جنگو"}
            ),
            "subject": forms.TextInput(attrs={"placeholder": "مثلا برنامه‌نویسی"}),
            "description": forms.Textarea(attrs={"rows": 4}),
            "capacity": forms.NumberInput(attrs={"min": 1}),
            "starts_at": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format=DATETIME_FORMAT
            ),
            "ends_at": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format=DATETIME_FORMAT
            ),
            "fee": forms.NumberInput(attrs={"min": 0}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["starts_at"].input_formats = DATETIME_INPUT_FORMATS
        self.fields["ends_at"].input_formats = DATETIME_INPUT_FORMATS
        if self.instance and self.instance.pk:
            for name in ("starts_at", "ends_at"):
                value = getattr(self.instance, name, None)
                if value:
                    self.initial[name] = timezone.localtime(value).strftime(
                        DATETIME_FORMAT
                    )
        _add_form_control(self.fields)


class CourseSessionForm(forms.ModelForm):
    class Meta:
        model = CourseSession
        fields = [
            "sequence",
            "title",
            "description",
            "starts_at",
            "ends_at",
            "location",
            "meeting_url",
        ]
        widgets = {
            "sequence": forms.NumberInput(attrs={"min": 1}),
            "title": forms.TextInput(attrs={"placeholder": "عنوان جلسه"}),
            "description": forms.Textarea(attrs={"rows": 3}),
            "starts_at": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format=DATETIME_FORMAT
            ),
            "ends_at": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format=DATETIME_FORMAT
            ),
            "location": forms.TextInput(attrs={"placeholder": "کلاس ۱۰۱ یا ..."}),
            "meeting_url": forms.URLInput(attrs={"placeholder": "https://..."}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["starts_at"].input_formats = DATETIME_INPUT_FORMATS
        self.fields["ends_at"].input_formats = DATETIME_INPUT_FORMATS
        if self.instance and self.instance.pk:
            for name in ("starts_at", "ends_at"):
                value = getattr(self.instance, name, None)
                if value:
                    self.initial[name] = timezone.localtime(value).strftime(
                        DATETIME_FORMAT
                    )
        _add_form_control(self.fields)


class EnrollmentGradeForm(forms.ModelForm):
    class Meta:
        model = Enrollment
        fields = ["status", "grade", "evaluation"]
        widgets = {
            "grade": forms.NumberInput(
                attrs={"min": 0, "max": 100, "step": "0.25"}
            ),
            "evaluation": forms.Textarea(
                attrs={"rows": 3, "placeholder": "نظر مدرس درباره دانشجو..."}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _add_form_control(self.fields)


class CourseMaterialForm(forms.ModelForm):
    class Meta:
        model = CourseMaterial
        fields = ["title", "file"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "جزوه جلسه اول"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _add_form_control(self.fields)


class CourseSearchForm(forms.Form):
    q = forms.CharField(
        label="جستجو",
        required=False,
        widget=forms.TextInput(
            attrs={
                "placeholder": "عنوان، موضوع یا توضیحات...",
                "class": "form-input",
            }
        ),
    )
    subject = forms.CharField(
        label="موضوع",
        required=False,
        widget=forms.TextInput(attrs={"class": "form-input"}),
    )