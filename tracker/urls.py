from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.dashboard, name='dashboard'),
    path('checkin/', views.checkin, name='checkin'),
    path('exercises/', views.exercise_list, name='exercise_list'),
    path('exercise/breathing/<int:exercise_id>/', views.breathing_exercise_view, name='breathing_exercise'),
    path('exercise/complete/<int:exercise_id>/', views.complete_exercise, name='complete_exercise'),
    path('reports/', views.reports_view, name='reports'),
    path('wellness/', views.wellness_view, name='wellness'),
    path('stress-burst/', views.stress_burst_view, name='stress_burst'),
    path('exercise/stretching/<int:exercise_id>/', views.stretching_exercise_view, name='stretching_exercise'),
    path('exercise/music/<int:exercise_id>/', views.music_exercise, name='music_exercise'),
    
    # Newly added route for professional PDF exports
    path('export-pdf/<str:report_type>/', views.generate_mental_health_pdf, name='export_pdf'),
]