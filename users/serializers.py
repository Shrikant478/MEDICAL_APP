from rest_framework import serializers
from .models import CustomUser, DoctorProfile, PatientProfile, PatientRecord

class DoctorProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = DoctorProfile
        fields = ['specialization', 'license_number', 'experience_years', 'hospital_name']

class PatientProfileSerializer(serializers.ModelSerializer):
    assigned_doctor_name = serializers.SerializerMethodField()

    class Meta:
        model = PatientProfile
        fields = ['date_of_birth', 'blood_group', 'emergency_contact', 'assigned_doctor_name']

    def get_assigned_doctor_name(self, obj):
        if obj.assigned_doctor:
            return f"Dr. {obj.assigned_doctor.user.first_name} {obj.assigned_doctor.user.last_name}"
        return "No doctor assigned"

class PatientRecordSerializer(serializers.ModelSerializer):
    patient_name = serializers.SerializerMethodField()
    doctor_name = serializers.SerializerMethodField()

    class Meta:
        model = PatientRecord
        fields = ['id', 'patient_name', 'doctor_name', 'diagnosis', 'prescription', 'notes', 'visit_date']

    def get_patient_name(self, obj):
        return f"{obj.patient.user.first_name} {obj.patient.user.last_name}"

    def get_doctor_name(self, obj):
        return f"Dr. {obj.doctor.user.first_name} {obj.doctor.user.last_name}"

class PatientListSerializer(serializers.ModelSerializer):
    user_info = serializers.SerializerMethodField()
    medical_records = PatientRecordSerializer(many=True, read_only=True)

    class Meta:
        model = PatientProfile
        fields = ['id', 'user_info', 'date_of_birth', 'blood_group', 'emergency_contact', 'medical_records']

    def get_user_info(self, obj):
        return {
            'id': obj.user.id,
            'first_name': obj.user.first_name,
            'last_name': obj.user.last_name,
            'email': obj.user.email,
            'phone_number': obj.user.phone_number,
            'address': f"{obj.user.address_line1}, {obj.user.city}, {obj.user.state} - {obj.user.pincode}"
        }

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    class Meta:
        model = CustomUser
        fields = [
            'id', 'username', 'first_name', 'last_name', 'profile_picture',
            'email', 'password', 'confirm_password', 'user_type', 'phone_number',
            'address_line1', 'city', 'state', 'pincode'
        ]

    def validate(self, data):
        if data['password'] != data['confirm_password']:
            raise serializers.ValidationError("Passwords do not match")
        return data

    def create(self, validated_data):
        validated_data.pop('confirm_password')
        user = CustomUser.objects.create_user(**validated_data)
        return user
