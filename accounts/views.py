from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from .forms import LoginForm, SignUpForm


def signup_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                f"{user.username} عزیز، ثبت‌نام شما با موفقیت انجام شد.",
            )
            return redirect("accounts:dashboard")
        messages.error(request, "لطفا خطاهای فرم را اصلاح کنید.")
    else:
        form = SignUpForm()

    return render(request, "accounts/signup.html", {"form": form})


class CustomLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True
    success_url = reverse_lazy("accounts:dashboard")


@login_required
def dashboard_view(request):
    user = request.user
    if user.is_superuser:
        return redirect("/admin/")
    if getattr(user, "role", None) == "instructor":
        return redirect("courses:instructor_dashboard")
    return redirect("courses:course_list")