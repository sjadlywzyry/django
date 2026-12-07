from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from courses.models import Course, CourseSession, Enrollment


class Command(BaseCommand):
    help = "ایجاد داده تستی برای فاز دوم (کاربران، دوره‌ها، جلسات و ثبت‌نام‌ها)"

    def handle(self, *args, **options):
        User = get_user_model()
        now = timezone.now()

        self.stdout.write("ساخت کاربران تستی...")
        instructors = [
            self._make_user(
                User, "ostad_ahmadi", "ahmadi@example.com", "Test12345",
                "instructor", "حمیدرضا", "سلیم وند",
            ),
            self._make_user(
                User, "ostad_karimi", "karimi@example.com", "Test12345",
                "instructor", "مریم", "کریمی",
            ),
        ]
        students = [
            self._make_user(
                User, "sara", "sara@example.com", "Test12345",
                "student", "سارا", "محمدی",
            ),
            self._make_user(
                User, "ali", "ali@example.com", "Test12345",
                "student", "علی", "رضایی",
            ),
            self._make_user(
                User, "reza", "reza@example.com", "Test12345",
                "student", "رضا", "کریمی",
            ),
        ]

        self.stdout.write("ساخت دوره‌های تستی...")
        courses_data = [
            {
                "title": "برنامه‌نویسی وب با جنگو",
                "subject": "برنامه‌نویسی",
                "description": "آموزش کامل فریم‌ورک جنگو از مقدماتی تا پیشرفته همراه با پروژه عملی.",
                "capacity": 30,
                "fee": 1500000,
                "delivery_mode": Course.DeliveryMode.ONLINE,
                "status": Course.Status.OPEN,
                "instructor": instructors[0],
                "starts_at": now + timedelta(days=7),
                "ends_at": now + timedelta(days=67),
            },
            {
                "title": "طراحی رابط کاربری مدرن",
                "subject": "طراحی",
                "description": "اصول طراحی UI/UX، کار با فیگما و طراحی ریسپانسیو.",
                "capacity": 25,
                "fee": 1200000,
                "delivery_mode": Course.DeliveryMode.ONLINE,
                "status": Course.Status.OPEN,
                "instructor": instructors[1],
                "starts_at": now + timedelta(days=10),
                "ends_at": now + timedelta(days=50),
            },
            {
                "title": "ساختمان داده و الگوریتم",
                "subject": "برنامه‌نویسی",
                "description": "آشنایی با ساختمان داده‌ها، پیچیدگی زمانی و الگوریتم‌های پایه.",
                "capacity": 40,
                "fee": 900000,
                "delivery_mode": Course.DeliveryMode.IN_PERSON,
                "status": Course.Status.OPEN,
                "instructor": instructors[0],
                "starts_at": now + timedelta(days=14),
                "ends_at": now + timedelta(days=74),
            },
            {
                "title": "هوش مصنوعی مقدماتی",
                "subject": "هوش مصنوعی",
                "description": "مفاهیم پایه هوش مصنوعی، یادگیری ماشین و شبکه‌های عصبی.",
                "capacity": 20,
                "fee": 2000000,
                "delivery_mode": Course.DeliveryMode.ONLINE,
                "status": Course.Status.OPEN,
                "instructor": instructors[1],
                "starts_at": now + timedelta(days=21),
                "ends_at": now + timedelta(days=81),
            },
            {
                "title": "زبان انگلیسی فنی",
                "subject": "زبان",
                "description": "این دوره پیش‌نویس است و در لیست عمومی نمایش داده نمی‌شود.",
                "capacity": 15,
                "fee": 500000,
                "delivery_mode": Course.DeliveryMode.ONLINE,
                "status": Course.Status.DRAFT,
                "instructor": instructors[1],
                "starts_at": now + timedelta(days=30),
                "ends_at": now + timedelta(days=90),
            },
        ]

        created_courses = []
        for data in courses_data:
            course, created = Course.objects.get_or_create(
                title=data["title"], defaults=data
            )
            if not created:
                for key, value in data.items():
                    setattr(course, key, value)
                course.save()
            created_courses.append(course)
            self.stdout.write(f"  - دوره: {course.title}")

        self.stdout.write("ساخت جلسات تستی...")
        for course in created_courses:
            if course.status != Course.Status.OPEN:
                continue
            if course.sessions.exists():
                continue
            for i in range(1, 4):
                start = course.starts_at + timedelta(days=(i - 1) * 7)
                CourseSession.objects.create(
                    course=course,
                    sequence=i,
                    title=f"جلسه {i} دوره {course.title}",
                    description=f"سرفصل‌های جلسه {i}",
                    starts_at=start,
                    ends_at=start + timedelta(hours=2),
                    location=(
                        ""
                        if course.delivery_mode == Course.DeliveryMode.ONLINE
                        else f"کلاس {100 + i}"
                    ),
                    meeting_url=(
                        "https://meet.example.com/demo"
                        if course.delivery_mode == Course.DeliveryMode.ONLINE
                        else ""
                    ),
                )

        self.stdout.write("ساخت ثبت‌نام‌های تستی...")
        enroll_data = [
            (students[0], created_courses[0], 92.5, "عملکرد عالی در تمرین‌ها."),
            (students[1], created_courses[0], None, ""),
            (students[0], created_courses[2], None, ""),
            (students[2], created_courses[1], None, ""),
        ]
        for student, course, grade, evaluation in enroll_data:
            enrollment, _ = Enrollment.objects.get_or_create(
                student=student,
                course=course,
                defaults={"status": Enrollment.Status.ACTIVE},
            )
            if grade is not None:
                enrollment.grade = grade
            if evaluation:
                enrollment.evaluation = evaluation
            enrollment.status = Enrollment.Status.ACTIVE
            enrollment.save()

        self.stdout.write(self.style.SUCCESS("داده تستی با موفقیت ساخته شد."))
        self.stdout.write(
            "کاربران: ostad_ahmadi / ostad_karimi / sara / ali / reza "
            "— رمز همه: Test12345"
        )

    def _make_user(
        self, User, username, email, password, role, first_name, last_name
    ):
        user, _ = User.objects.get_or_create(
            username=username, defaults={"email": email}
        )
        user.email = email
        user.role = role
        user.first_name = first_name
        user.last_name = last_name
        user.is_active = True
        user.set_password(password)
        user.save()
        return user