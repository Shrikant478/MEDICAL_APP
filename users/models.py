from django.db import models
from django.contrib.auth.models import AbstractUser

class CustomUser(AbstractUser):
    USER_TYPE_CHOICES = (
        ('patient', 'Patient'),
        ('doctor', 'Doctor'),
    )
    user_type = models.CharField(max_length=10, choices=USER_TYPE_CHOICES)
    first_name = models.CharField(max_length=30)
    last_name = models.CharField(max_length=30)
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True, null=True)
    email = models.EmailField(unique=True)
    address_line1 = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)
    phone_number = models.CharField(max_length=15, blank=True, null=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.user_type})"

    class Meta:
        db_table = 'medical_users'

class DoctorProfile(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='doctor_profile')
    specialization = models.CharField(max_length=100)
    license_number = models.CharField(max_length=50, blank=True, null=True)
    experience_years = models.PositiveIntegerField(default=0)
    hospital_name = models.CharField(max_length=200, blank=True, null=True)

    def __str__(self):
        return f"Dr. {self.user.first_name} {self.user.last_name} - {self.specialization}"

    class Meta:
        db_table = 'doctor_details'

class PatientProfile(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='patient_profile')
    date_of_birth = models.DateField(blank=True, null=True)
    blood_group = models.CharField(max_length=5, blank=True, null=True)
    emergency_contact = models.CharField(max_length=15, blank=True, null=True)
    assigned_doctor = models.ForeignKey(DoctorProfile, on_delete=models.SET_NULL, blank=True, null=True, related_name='assigned_patients')

    def __str__(self):
        return f"{self.user.first_name} {self.user.last_name} - Patient"

    class Meta:
        db_table = 'patient_table'

class PatientRecord(models.Model):
    patient = models.ForeignKey(PatientProfile, on_delete=models.CASCADE, related_name='medical_records')
    doctor = models.ForeignKey(DoctorProfile, on_delete=models.CASCADE, related_name='patient_records')
    diagnosis = models.TextField()
    prescription = models.TextField()
    notes = models.TextField(blank=True, null=True)
    visit_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Record for {self.patient.user.first_name} {self.patient.user.last_name} - {self.visit_date.date()}"

    class Meta:
        db_table = 'medical_records'

class PatientManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(user_type='patient')

class DoctorManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(user_type='doctor')

class Patient(CustomUser):
    objects = PatientManager()

    class Meta:
        proxy = True

    def save(self, *args, **kwargs):
        self.user_type = 'patient'
        super().save(*args, **kwargs)

class Doctor(CustomUser):
    objects = DoctorManager()

    class Meta:
        proxy = True

    def save(self, *args, **kwargs):
        self.user_type = 'doctor'
        super().save(*args, **kwargs)
