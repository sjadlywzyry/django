from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def instructor_required(view_func):
    """فقط مدرس (و مدیر) اجازه ورود دارد."""

    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        user = request.user
        if user.is_superuser:
            return view_func(request, *args, **kwargs)
        if getattr(user, "role", None) != "instructor":
            messages.error(request, "این بخش فقط برای مدرس است.")
            return redirect("courses:course_list")
        return view_func(request, *args, **kwargs)

    return _wrapped_view


def student_required(view_func):
    """فقط دانشجو (و مدیر) اجازه ورود دارد."""

    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        user = request.user
        if user.is_superuser:
            return view_func(request, *args, **kwargs)
        if getattr(user, "role", None) != "student":
            messages.error(request, "این بخش فقط برای دانشجو است.")
            return redirect("courses:course_list")
        return view_func(request, *args, **kwargs)

    return _wrapped_view