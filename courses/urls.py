from django.urls import path

from . import views


app_name = "courses"


urlpatterns = [
    path("", views.course_list, name="course_list"),
    path("my/", views.my_courses, name="my_courses"),
    path("dashboard/", views.instructor_dashboard, name="instructor_dashboard"),
    path("create/", views.course_create, name="course_create"),
    path("<int:pk>/", views.course_detail, name="course_detail"),
    path("<int:pk>/edit/", views.course_update, name="course_update"),
    path("<int:pk>/enroll/", views.enroll_course, name="enroll_course"),
    path("<int:pk>/sessions/add/", views.session_create, name="session_create"),
    path("<int:pk>/students/", views.enrolled_students, name="enrolled_students"),
    path("<int:pk>/materials/upload/",views.material_upload,name="material_upload",),
    path("sessions/<int:pk>/edit/", views.session_update, name="session_update"),
    path("sessions/<int:pk>/delete/",views.session_delete,name="session_delete",),
    path("enrollments/<int:pk>/grade/",views.grade_update,name="grade_update",),
]