from django.urls import path
from . import views

urlpatterns = [
    path('signup/', views.signup, name='signup'),
    path('login/', views.login, name='login'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('patients/', views.get_patients, name='get_patients'),
    path('add-record/', views.add_medical_record, name='add_medical_record'),
]
