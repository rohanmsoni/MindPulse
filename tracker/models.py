from django.db import models
from django.conf import settings
from textblob import TextBlob

# 1. Your original DailyCheckIn Model
class DailyCheckIn(models.Model):
    MOOD_CHOICES = [
        ('HAPPY', 'Happy/Calm'),
        ('STRESSED', 'Stressed/Overwhelmed'),
        ('ANXIOUS', 'Anxious/Restless'),
        ('SAD', 'Sad/Low Energy'),
        ('NEUTRAL', 'Neutral'),
    ]

    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    date = models.DateField(auto_now_add=True)
    
    # User Inputs
    mood = models.CharField(max_length=20, choices=MOOD_CHOICES)
    sleep_hours = models.FloatField()
    journal_text = models.TextField(blank=True, help_text="How are you feeling today?")
    
    # AI & Backend Metrics
    sentiment_score = models.FloatField(default=0.0)  
    stress_index = models.FloatField(default=0.0)     

    def save(self, *args, **kwargs):
        if self.journal_text:
            analysis = TextBlob(self.journal_text)
            self.sentiment_score = round(analysis.sentiment.polarity, 2)
        else:
            self.sentiment_score = 0.0

        sleep_deficit = max(0.0, 8.0 - self.sleep_hours)
        sentiment_penalty = 1.0 - self.sentiment_score 
        self.stress_index = round(sleep_deficit + (sentiment_penalty * 2.0), 2)

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student.username} - {self.date} ({self.mood})"


# 2. Your new Exercise Models
class Exercise(models.Model):
    CATEGORY_CHOICES = [
        ('EXERCISE', 'Guided Exercises & Stretching'),
        ('GAME', 'Mini Games & Interactive'),
        ('MUSIC', 'Music & Sound Therapy'),
    ]
    
    title = models.CharField(max_length=100)
    description = models.TextField()
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    min_stress_level = models.FloatField(default=0.0)
    duration_minutes = models.IntegerField(default=5)


    def __str__(self):
        return f"{self.title} ({self.get_category_display()})"


class ActivityLog(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    exercise = models.ForeignKey(Exercise, on_delete=models.CASCADE)
    completed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.username} completed {self.exercise.title}"