from django.contrib import admin
from .models import DailyCheckIn, Exercise, ActivityLog

@admin.register(DailyCheckIn)
class DailyCheckInAdmin(admin.ModelAdmin):
    # This lets us view all these calculated columns in the admin dashboard!
    list_display = ('student', 'date', 'mood', 'sleep_hours', 'sentiment_score', 'stress_index')

@admin.register(Exercise)
class ExerciseAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'duration_minutes', 'min_stress_level')

@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ('student', 'exercise', 'completed_at')