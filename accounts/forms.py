from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import User


class SignUpForm(UserCreationForm):
    email = forms.EmailField(label="ایمیل", required=True)
    first_name = forms.CharField(label="نام", required=False)
    last_name = forms.CharField(label="نام خانوادگی", required=False)
    role = forms.ChoiceField(
        label="نقش",
        choices=User.Role.choices,
        initial=User.Role.STUDENT,
    )
    phone = forms.CharField(label="شماره تماس", required=False)

    class Meta:
        model = User
        fields = ("username", "email", "first_name", "last_name", "role", "phone")

    field_order = [
        "username",
        "email",
        "first_name",
        "last_name",
        "role",
        "phone",
        "password1",
        "password2",
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "نام کاربری"
        self.fields["password1"].label = "رمز عبور"
        self.fields["password2"].label = "تکرار رمز عبور"
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-input")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("این ایمیل قبلا ثبت شده است.")
        return email


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "نام کاربری"
        self.fields["password"].label = "رمز عبور"
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-input")