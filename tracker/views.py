import io
from datetime import timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Avg
from django.http import FileResponse

from .models import DailyCheckIn, Exercise, ActivityLog
from .forms import DailyCheckInForm

def calculate_streak(user):
    today = timezone.now().date()
    
    # 1. Fetch user checkins safely
    if hasattr(DailyCheckIn, 'student'):
        user_checkins = DailyCheckIn.objects.filter(student=user)
    elif hasattr(DailyCheckIn, 'user'):
        user_checkins = DailyCheckIn.objects.filter(user=user)
    else:
        return 0

    # 2. Extract dates safely into a Python set
    checkin_dates = set()
    for item in user_checkins:
        val = getattr(item, 'date', None) or getattr(item, 'created_at', None)
        if val:
            checkin_dates.add(val.date() if hasattr(val, 'date') and callable(val.date) else val)

    if not checkin_dates:
        return 0

    # 3. Calculate streak backwards from today or yesterday
    streak = 0
    current_date = today if today in checkin_dates else (today - timedelta(days=1))

    while current_date in checkin_dates:
        streak += 1
        current_date -= timedelta(days=1)

    return streak


@login_required
def dashboard(request):
    logs = DailyCheckIn.objects.filter(student=request.user).order_by('-date')
    current_streak = calculate_streak(request.user)

    return render(request, 'tracker/dashboard.html', {
        'logs': logs,
        'current_streak': current_streak,
    })


@login_required
def checkin(request):
    if request.method == 'POST':
        form = DailyCheckInForm(request.POST)
        if form.is_valid():
            checkin_instance = form.save(commit=False)
            checkin_instance.student = request.user
            checkin_instance.save()
            return redirect('dashboard')
    else:
        form = DailyCheckInForm()

    today = timezone.now().date()
    seven_days_ago = today - timedelta(days=6)
    
    recent_logs = DailyCheckIn.objects.filter(
        student=request.user,
        date__gte=seven_days_ago
    ).order_by('date')

    log_dict = {log.date.strftime('%Y-%m-%d'): log for log in recent_logs}

    weekly_chart_data = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        day_str = day.strftime('%Y-%m-%d')
        log = log_dict.get(day_str)

        if log and hasattr(log, 'stress_index') and log.stress_index is not None:
            height_pct = min(100, max(15, int(log.stress_index * 100)))
        else:
            height_pct = 20

        weekly_chart_data.append({
            'day': day.strftime('%a'),
            'height': height_pct,
            'has_log': log is not None,
        })

    total_checkins = DailyCheckIn.objects.filter(student=request.user).count()
    avg_sleep_query = DailyCheckIn.objects.filter(student=request.user).aggregate(Avg('sleep_hours'))
    avg_sleep = round(avg_sleep_query['sleep_hours__avg'], 1) if avg_sleep_query['sleep_hours__avg'] else 7.0

    context = {
        'form': form,
        'weekly_chart_data': weekly_chart_data,
        'total_checkins': total_checkins,
        'avg_sleep': avg_sleep,
    }
    return render(request, 'tracker/checkin.html', context)


@login_required
def exercise_list(request):
    latest_checkin = DailyCheckIn.objects.filter(student=request.user).order_by('-date').first()
    current_stress = latest_checkin.stress_index if (latest_checkin and latest_checkin.stress_index) else 0.0

    recommended_exercises = Exercise.objects.filter(min_stress_level__lte=current_stress)
    all_exercises = Exercise.objects.all()

    return render(request, 'tracker/exercises.html', {
        'recommended': recommended_exercises,
        'exercises': all_exercises,
        'all_exercises': all_exercises,
        'current_stress': current_stress,
    })


@login_required
def wellness_view(request):
    """Added missing wellness view for navigation routing"""
    all_exercises = Exercise.objects.all()
    return render(request, 'tracker/exercises.html', {
        'exercises': all_exercises,
        'all_exercises': all_exercises,
    })


@login_required
def breathing_exercise_view(request, exercise_id):
    exercise = get_object_or_404(Exercise, id=exercise_id)
    return render(request, 'tracker/breathing.html', {'exercise': exercise})


@login_required
def stretching_exercise_view(request, exercise_id):
    exercise = get_object_or_404(Exercise, id=exercise_id)
    return render(request, 'tracker/stretching.html', {'exercise': exercise})


@login_required
def stress_burst_view(request):
    exercise, _ = Exercise.objects.get_or_create(
        title="Stress Burst",
        defaults={
            'description': 'Pop floating bubbles to relieve stress.',
            'min_stress_level': 0.0,
            'duration_minutes': 5
        }
    )
    
    return render(request, 'tracker/stress_burst.html', {
        'exercise': exercise
    })


@login_required
def music_exercise(request, exercise_id):
    exercise = get_object_or_404(Exercise, id=exercise_id)
    return render(request, 'tracker/music.html', {'exercise': exercise})


@login_required
def complete_exercise(request, exercise_id):
    exercise = get_object_or_404(Exercise, id=exercise_id)
    ActivityLog.objects.create(student=request.user, exercise=exercise)
    return redirect('exercise_list')


@login_required
def reports_view(request):
    today = timezone.now().date()
    
    weekly_labels = []
    weekly_data = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        weekly_labels.append(day.strftime('%a'))
        
        logs = DailyCheckIn.objects.filter(student=request.user, date=day)
        avg_stress = logs.aggregate(Avg('stress_index'))['stress_index__avg']
        weekly_data.append(round(avg_stress, 1) if avg_stress is not None else 0)

    monthly_labels = []
    monthly_data = []
    for i in range(3, -1, -1):
        start_day = today - timedelta(days=(i * 7) + 6)
        end_day = today - timedelta(days=i * 7)
        
        monthly_labels.append(f"Week {4 - i}")
        
        logs = DailyCheckIn.objects.filter(
            student=request.user, 
            date__gte=start_day, 
            date__lte=end_day
        )
        avg_stress = logs.aggregate(Avg('stress_index'))['stress_index__avg']
        monthly_data.append(round(avg_stress, 1) if avg_stress is not None else 0)

    valid_weekly = [v for v in weekly_data if v > 0]
    weekly_avg = sum(valid_weekly) / len(valid_weekly) if valid_weekly else 0.0

    suggested_exercises = Exercise.objects.filter(min_stress_level__lte=weekly_avg)[:3]
    suggest_doctor = weekly_avg >= 0.7

    context = {
        'weekly_labels': weekly_labels,
        'weekly_data': weekly_data,
        'monthly_labels': monthly_labels,
        'monthly_data': monthly_data,
        'weekly_avg': round(weekly_avg, 2),
        'suggested_exercises': suggested_exercises,
        'suggest_doctor': suggest_doctor,
    }
    return render(request, 'tracker/reports.html', context)


@login_required
def generate_mental_health_pdf(request, report_type):
    # 1. Determine date range (Weekly = 7 days, Monthly = 30 days)
    days_count = 7 if report_type == 'weekly' else 30
    start_date = timezone.now().date() - timedelta(days=days_count)
    
    logs = DailyCheckIn.objects.filter(student=request.user, date__gte=start_date).order_by('-date')

    # 2. Setup PDF buffer and document template
    buffer = io.BytesIO()
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors

    doc = SimpleDocTemplate(
        buffer, 
        pagesize=letter,
        rightMargin=40, leftMargin=40,
        topMargin=40, bottomMargin=40
    )
    story = []
    styles = getSampleStyleSheet()

    # Clinical styles
    title_style = ParagraphStyle('DocTitle', parent=styles['Heading1'], fontSize=18, leading=22, textColor=colors.HexColor('#0F172A'), spaceAfter=4)
    subtitle_style = ParagraphStyle('DocSubtitle', parent=styles['Normal'], fontSize=9, leading=13, textColor=colors.HexColor('#64748B'), spaceAfter=15)
    heading_style = ParagraphStyle('SectionHeading', parent=styles['Heading2'], fontSize=13, leading=16, textColor=colors.HexColor('#1E293B'), spaceBefore=10, spaceAfter=6)
    body_style = ParagraphStyle('ClinicalBody', parent=styles['Normal'], fontSize=9, leading=13, textColor=colors.HexColor('#334155'))
    header_style = ParagraphStyle('TableHeader', parent=styles['Normal'], fontSize=9, leading=13, textColor=colors.white, fontName="Helvetica-Bold")

    # 3. Header Section
    story.append(Paragraph("MindPulse Clinical Health Report", title_style))
    report_label = "Weekly Report (Past 7 Days)" if report_type == 'weekly' else "Monthly Report (Past 30 Days)"
    story.append(Paragraph(f"<b>Student:</b> {request.user.username} | <b>Period:</b> {report_label} | <b>Generated:</b> {timezone.now().strftime('%Y-%m-%d')}", subtitle_style))
    story.append(Spacer(1, 5))

    # 4. Overview Metrics Box
    total_logs = logs.count()
    avg_sleep = logs.aggregate(Avg('sleep_hours'))['sleep_hours__avg'] or 7.0
    avg_stress = logs.aggregate(Avg('stress_index'))['stress_index__avg'] or 0.0

    summary_data = [
        [Paragraph("<b>Total Check-ins</b>", body_style), Paragraph("<b>Avg Sleep Duration</b>", body_style), Paragraph("<b>Avg Stress Index</b>", body_style)],
        [Paragraph(str(total_logs), body_style), Paragraph(f"{round(avg_sleep, 1)} Hours", body_style), Paragraph(f"{round(avg_stress, 2)}", body_style)]
    ]
    summary_table = Table(summary_data, colWidths=[170, 170, 170])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#F1F5F9')),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E1')),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 10))

    # 5. Detailed Logs Table
    story.append(Paragraph("Detailed Daily Log History", heading_style))
    
    table_data = [[
        Paragraph("<b>Date</b>", header_style),
        Paragraph("<b>Mood</b>", header_style),
        Paragraph("<b>Sleep (h)</b>", header_style),
        Paragraph("<b>Stress Index</b>", header_style),
        Paragraph("<b>Journal Notes</b>", header_style)
    ]]

    for log in logs:
        mood_val = getattr(log, 'mood', 'N/A')
        sleep_val = getattr(log, 'sleep_hours', 'N/A')
        stress_val = getattr(log, 'stress_index', 'N/A')
        journal_val = getattr(log, 'journal_text', 'No entry')
        
        table_data.append([
            Paragraph(str(log.date), body_style),
            Paragraph(str(mood_val), body_style),
            Paragraph(str(sleep_val), body_style),
            Paragraph(str(stress_val), body_style),
            Paragraph(str(journal_val), body_style)
        ])

    log_table = Table(table_data, colWidths=[70, 65, 55, 55, 264])
    log_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0F172A')),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E2E8F0')),
    ]))
    
    for i in range(5):
        table_data[0][i].style.textColor = colors.white

    story.append(log_table)

    # 6. Build and Return FileResponse
    doc.build(story)
    buffer.seek(0)
    return FileResponse(buffer, as_attachment=True, filename=f"MindPulse_{report_type}_report.pdf")

