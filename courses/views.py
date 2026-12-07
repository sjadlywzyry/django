from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import instructor_required

from .forms import (
    CourseForm,
    CourseMaterialForm,
    CourseSearchForm,
    CourseSessionForm,
    EnrollmentGradeForm,
)
from .models import Course, CourseSession, Enrollment


def course_list(request):
    form = CourseSearchForm(request.GET or None)
    courses = (
        Course.objects.select_related("instructor")
        .filter(status=Course.Status.OPEN)
        .order_by("-created_at")
    )

    if form is not None and form.is_valid():
        q = (form.cleaned_data.get("q") or "").strip()
        subject = (form.cleaned_data.get("subject") or "").strip()
        if q:
            courses = courses.filter(
                Q(title__icontains=q)
                | Q(subject__icontains=q)
                | Q(description__icontains=q)
            )
        if subject:
            courses = courses.filter(subject__icontains=subject)
    else:
        form = CourseSearchForm()

    subjects = (
        Course.objects.filter(status=Course.Status.OPEN)
        .values_list("subject", flat=True)
        .distinct()
        .order_by("subject")
    )

    selected_subject = (request.GET.get("subject") or "").strip()
    subject_options = [
        {"value": s, "selected": (s == selected_subject)}
        for s in subjects
    ]

    user = request.user
    if user.is_authenticated and user.is_superuser:
        can_create = True
    elif user.is_authenticated and getattr(user, "role", None) == "instructor":
        can_create = True
    else:
        can_create = False

    return render(
        request,
        "courses/course_list.html",
        {
            "courses": courses,
            "form": form,
            "subjects": subjects,
            "subject_options": subject_options,
            "can_create": can_create,
        },
    )

def course_detail(request, pk):
    course = get_object_or_404(
        Course.objects.select_related("instructor").prefetch_related(
            "sessions", "materials"
        ),
        pk=pk,
    )

    enrollment = None
    is_enrolled_active = False
    if request.user.is_authenticated and getattr(request.user, "role", None) == "student":
        enrollment = Enrollment.objects.filter(
            student=request.user, course=course
        ).first()
        if enrollment and enrollment.status == Enrollment.Status.ACTIVE:
            is_enrolled_active = True

    is_owner = request.user.is_authenticated and (
        course.instructor_id == request.user.id or request.user.is_superuser
    )

    can_enroll = False
    if not request.user.is_authenticated:
        enroll_message = "برای ثبت‌نام ابتدا وارد شوید."
    elif request.user.is_superuser:
        enroll_message = "حساب مدیر نمی‌تواند ثبت‌نام کند."
    elif getattr(request.user, "role", None) != "student":
        enroll_message = "فقط دانشجو می‌تواند در دوره ثبت‌نام کند."
    elif enrollment and enrollment.status == Enrollment.Status.ACTIVE:
        enroll_message = "شما در این دوره ثبت‌نام کرده‌اید."
    elif enrollment and enrollment.status == Enrollment.Status.COMPLETED:
        enroll_message = "شما این دوره را قبلا گذرانده‌اید."
    elif course.status != Course.Status.OPEN:
        enroll_message = "ثبت‌نام این دوره باز نیست."
    elif course.seats_left <= 0:
        enroll_message = "ظرفیت دوره تکمیل شده است."
    else:
        can_enroll = True
        enroll_message = ""

    similar_courses = (
        Course.objects.filter(
            subject__iexact=course.subject, status=Course.Status.OPEN
        )
        .exclude(pk=course.pk)
        .order_by("-created_at")[:3]
    )

    show_materials = is_owner or is_enrolled_active

    return render(
        request,
        "courses/course_detail.html",
        {
            "course": course,
            "enrollment": enrollment,
            "is_enrolled_active": is_enrolled_active,
            "is_owner": is_owner,
            "can_enroll": can_enroll,
            "enroll_message": enroll_message,
            "similar_courses": similar_courses,
            "show_materials": show_materials,
        },
    )


@login_required
def enroll_course(request, pk):
    if request.method != "POST":
        return redirect("courses:course_detail", pk=pk)

    if request.user.is_superuser:
        messages.error(
            request, "حساب مدیر نمی‌تواند ثبت‌نام کند. با حساب دانشجو وارد شوید."
        )
        return redirect("courses:course_detail", pk=pk)

    if getattr(request.user, "role", None) != "student":
        messages.error(request, "فقط دانشجو می‌تواند در دوره ثبت‌نام کند.")
        return redirect("courses:course_detail", pk=pk)

    try:
        with transaction.atomic():
            course = Course.objects.select_for_update().get(pk=pk)

            if course.status != Course.Status.OPEN:
                messages.error(request, "ثبت‌نام این دوره باز نیست.")
                return redirect("courses:course_detail", pk=pk)

            existing = (
                Enrollment.objects.select_for_update()
                .filter(student=request.user, course=course)
                .first()
            )

            if existing and existing.status == Enrollment.Status.ACTIVE:
                messages.info(request, "شما قبلا در این دوره ثبت‌نام کرده‌اید.")
                return redirect("courses:course_detail", pk=pk)

            if existing and existing.status == Enrollment.Status.COMPLETED:
                messages.info(request, "شما این دوره را قبلا گذرانده‌اید.")
                return redirect("courses:course_detail", pk=pk)

            taken = (
                Enrollment.objects.filter(course=course)
                .exclude(status=Enrollment.Status.CANCELLED)
                .count()
            )
            if taken >= course.capacity:
                messages.error(request, "ظرفیت دوره تکمیل شده است.")
                return redirect("courses:course_detail", pk=pk)

            if existing and existing.status == Enrollment.Status.CANCELLED:
                existing.status = Enrollment.Status.ACTIVE
                existing.grade = None
                existing.evaluation = ""
                existing.save()
                messages.success(
                    request, f"ثبت‌نام شما در دوره «{course.title}» مجددا فعال شد."
                )
            else:
                Enrollment.objects.create(
                    student=request.user,
                    course=course,
                    status=Enrollment.Status.ACTIVE,
                )
                messages.success(
                    request, f"ثبت‌نام شما در دوره «{course.title}» با موفقیت انجام شد."
                )
    except Course.DoesNotExist:
        messages.error(request, "دوره موردنظر یافت نشد.")
        return redirect("courses:course_list")

    return redirect("courses:course_detail", pk=pk)


@login_required
def my_courses(request):
    if not request.user.is_superuser and getattr(request.user, "role", None) != "student":
        messages.error(request, "این بخش فقط برای دانشجو است.")
        return redirect("courses:course_list")

    enrollments = (
        Enrollment.objects.select_related("course", "course__instructor")
        .filter(student=request.user)
        .exclude(status=Enrollment.Status.CANCELLED)
        .order_by("-enrolled_at")
    )
    return render(request, "courses/my_courses.html", {"enrollments": enrollments})


@instructor_required
def instructor_dashboard(request):
    qs = Course.objects.select_related("instructor").order_by("-created_at")
    if not request.user.is_superuser:
        qs = qs.filter(instructor=request.user)
    qs = qs.annotate(
        active_students=Count(
            "enrollments",
            filter=~Q(enrollments__status=Enrollment.Status.CANCELLED),
        )
    )
    return render(request, "courses/instructor_dashboard.html", {"courses": qs})


@instructor_required
def course_create(request):
    if request.method == "POST":
        form = CourseForm(request.POST)
        if form.is_valid():
            course = form.save(commit=False)
            course.instructor = request.user
            course.save()
            messages.success(request, f"دوره «{course.title}» ساخته شد.")
            return redirect("courses:course_detail", pk=course.pk)
        messages.error(request, "لطفا خطاهای فرم را اصلاح کنید.")
    else:
        form = CourseForm()
    return render(
        request, "courses/course_form.html", {"form": form, "course": None}
    )


@instructor_required
def course_update(request, pk):
    if request.user.is_superuser:
        course = get_object_or_404(Course, pk=pk)
    else:
        course = get_object_or_404(Course, pk=pk, instructor=request.user)

    if request.method == "POST":
        form = CourseForm(request.POST, instance=course)
        if form.is_valid():
            form.save()
            messages.success(request, "تغییرات دوره ذخیره شد.")
            return redirect("courses:course_detail", pk=course.pk)
        messages.error(request, "لطفا خطاهای فرم را اصلاح کنید.")
    else:
        form = CourseForm(instance=course)

    return render(
        request, "courses/course_form.html", {"form": form, "course": course}
    )


@instructor_required
def session_create(request, pk):
    if request.user.is_superuser:
        course = get_object_or_404(Course, pk=pk)
    else:
        course = get_object_or_404(Course, pk=pk, instructor=request.user)

    if request.method == "POST":
        form = CourseSessionForm(request.POST)
        if form.is_valid():
            session = form.save(commit=False)
            session.course = course
            try:
                session.full_clean()
            except ValidationError as exc:
                for field, errors in exc.message_dict.items():
                    for error in errors:
                        form.add_error(
                            field if field != "__all__" else None, error
                        )
            else:
                session.save()
                messages.success(request, f"جلسه {session.sequence} اضافه شد.")
                return redirect("courses:course_detail", pk=course.pk)
        messages.error(request, "لطفا خطاهای فرم را اصلاح کنید.")
    else:
        last = (
            course.sessions.order_by("-sequence")
            .values_list("sequence", flat=True)
            .first()
            or 0
        )
        form = CourseSessionForm(initial={"sequence": last + 1})

    return render(
        request,
        "courses/session_form.html",
        {"form": form, "course": course, "session": None},
    )


@instructor_required
def session_update(request, pk):
    if request.user.is_superuser:
        session = get_object_or_404(
            CourseSession.objects.select_related("course"), pk=pk
        )
    else:
        session = get_object_or_404(
            CourseSession.objects.select_related("course"),
            pk=pk,
            course__instructor=request.user,
        )
    course = session.course

    if request.method == "POST":
        form = CourseSessionForm(request.POST, instance=session)
        if form.is_valid():
            try:
                form.instance.full_clean()
            except ValidationError as exc:
                for field, errors in exc.message_dict.items():
                    for error in errors:
                        form.add_error(
                            field if field != "__all__" else None, error
                        )
            else:
                form.save()
                messages.success(request, "جلسه ویرایش شد.")
                return redirect("courses:course_detail", pk=course.pk)
        messages.error(request, "لطفا خطاهای فرم را اصلاح کنید.")
    else:
        form = CourseSessionForm(instance=session)

    return render(
        request,
        "courses/session_form.html",
        {"form": form, "course": course, "session": session},
    )


@instructor_required
def session_delete(request, pk):
    if request.user.is_superuser:
        session = get_object_or_404(
            CourseSession.objects.select_related("course"), pk=pk
        )
    else:
        session = get_object_or_404(
            CourseSession.objects.select_related("course"),
            pk=pk,
            course__instructor=request.user,
        )
    course = session.course

    if request.method == "POST":
        session.delete()
        messages.success(request, "جلسه حذف شد.")
        return redirect("courses:course_detail", pk=course.pk)

    return render(
        request,
        "courses/session_confirm_delete.html",
        {"session": session, "course": course},
    )


@instructor_required
def enrolled_students(request, pk):
    if request.user.is_superuser:
        course = get_object_or_404(Course, pk=pk)
    else:
        course = get_object_or_404(Course, pk=pk, instructor=request.user)

    enrollments = (
        Enrollment.objects.select_related("student")
        .filter(course=course)
        .order_by("-enrolled_at")
    )
    return render(
        request,
        "courses/enrolled_students.html",
        {"course": course, "enrollments": enrollments},
    )


@instructor_required
def grade_update(request, pk):
    if request.user.is_superuser:
        enrollment = get_object_or_404(
            Enrollment.objects.select_related("course", "student"), pk=pk
        )
    else:
        enrollment = get_object_or_404(
            Enrollment.objects.select_related("course", "student"),
            pk=pk,
            course__instructor=request.user,
        )

    if request.method == "POST":
        form = EnrollmentGradeForm(request.POST, instance=enrollment)
        if form.is_valid():
            form.save()
            messages.success(
                request, f"نمره {enrollment.student.username} ثبت شد."
            )
            return redirect(
                "courses:enrolled_students", pk=enrollment.course_id
            )
        messages.error(request, "لطفا خطاهای فرم را اصلاح کنید.")
    else:
        form = EnrollmentGradeForm(instance=enrollment)

    return render(
        request,
        "courses/grade_form.html",
        {"form": form, "enrollment": enrollment},
    )


@instructor_required
def material_upload(request, pk):
    if request.user.is_superuser:
        course = get_object_or_404(Course, pk=pk)
    else:
        course = get_object_or_404(Course, pk=pk, instructor=request.user)

    if request.method == "POST":
        form = CourseMaterialForm(request.POST, request.FILES)
        if form.is_valid():
            material = form.save(commit=False)
            material.course = course
            material.uploaded_by = request.user
            material.save()
            messages.success(request, "فایل آموزشی بارگذاری شد.")
            return redirect("courses:course_detail", pk=course.pk)
        messages.error(request, "لطفا خطاهای فرم را اصلاح کنید.")
    else:
        form = CourseMaterialForm()

    return render(
        request,
        "courses/material_form.html",
        {"form": form, "course": course},
    )