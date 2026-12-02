from django import forms
from .models import DailyCheckIn

class DailyCheckInForm(forms.ModelForm):
    class Meta:
        model = DailyCheckIn
        # We only want the student to fill these 3 fields; the rest are calculated by the AI backend
        fields = ['mood', 'sleep_hours', 'journal_text']
        
        # Adding CSS styling classes to make things look clean later
        widgets = {
            'mood': forms.Select(attrs={'class': 'form-control'}),
            'sleep_hours': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.5', 'min': '0', 'max': '24'}),
            'journal_text': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Write down your thoughts...'}),
        }