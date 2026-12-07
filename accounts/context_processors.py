def role_flags(request):
    """نقش کاربر را به‌صورت آماده برای تمپلیت‌ها برمی‌گرداند."""
    user = getattr(request, "user", None)

    if user is None or not user.is_authenticated:
        return {
            "is_instructor": False,
            "is_student": False,
            "role_label": "",
        }

    if user.is_superuser:
        return {
            "is_instructor": True,
            "is_student": True,
            "role_label": "مدیر",
        }

    role = getattr(user, "role", None)
    if role == "instructor":
        return {
            "is_instructor": True,
            "is_student": False,
            "role_label": "مدرس",
        }

    return {
        "is_instructor": False,
        "is_student": True,
        "role_label": "دانشجو",
    }