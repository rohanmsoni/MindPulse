from django.contrib import admin
from django.urls import path, include
from django.shortcuts import redirect


urlpatterns = [
    path('admin/', admin.site.urls),
    path('tracker/', include('tracker.urls')),
    
    # This line hooks up login, logout, and password management paths automatically
    path('accounts/', include('django.contrib.auth.urls')), 
    path('', lambda request: redirect('tracker/dashboard/', permanent=False)),
]