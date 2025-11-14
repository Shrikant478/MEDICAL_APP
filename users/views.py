from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from .models import CustomUser, Patient, Doctor, PatientProfile, DoctorProfile, PatientRecord
from .serializers import UserSerializer, PatientListSerializer, PatientRecordSerializer

@api_view(['POST'])
@permission_classes([AllowAny])
def signup(request):
    data = request.data.copy()

    # Extract and parse profile data
    doctor_profile_data = None
    patient_profile_data = None

    if 'doctor_profile' in data:
        profile_data = data.pop('doctor_profile')
        # Handle FormData format - it comes as a list with JSON string
        if isinstance(profile_data, list) and len(profile_data) > 0:
            profile_str = profile_data[0]
            if isinstance(profile_str, str):
                import json
                try:
                    doctor_profile_data = json.loads(profile_str)
                except:
                    doctor_profile_data = None
            else:
                doctor_profile_data = profile_str
        elif isinstance(profile_data, str):
            import json
            try:
                doctor_profile_data = json.loads(profile_data)
            except:
                doctor_profile_data = None
        else:
            doctor_profile_data = profile_data

    if 'patient_profile' in data:
        profile_data = data.pop('patient_profile')
        # Handle FormData format - it comes as a list with JSON string
        if isinstance(profile_data, list) and len(profile_data) > 0:
            profile_str = profile_data[0]
            if isinstance(profile_str, str):
                import json
                try:
                    patient_profile_data = json.loads(profile_str)
                except:
                    patient_profile_data = None
            else:
                patient_profile_data = profile_str
        elif isinstance(profile_data, str):
            import json
            try:
                patient_profile_data = json.loads(profile_data)
            except:
                patient_profile_data = None
        else:
            patient_profile_data = profile_data

    # Handle profile picture - remove if it's 'null' string
    if 'profile_picture' in data and str(data['profile_picture']) == "['null']":
        data.pop('profile_picture')

    # Debug logging
    print("Received data:", dict(data))
    print("Doctor profile data:", doctor_profile_data)
    print("Patient profile data:", patient_profile_data)

    serializer = UserSerializer(data=data)
    if serializer.is_valid():
        user = serializer.save()

        # Create profiles after user is saved
        if user.user_type == 'doctor':
            try:
                if doctor_profile_data and isinstance(doctor_profile_data, dict):
                    # Ensure experience_years is an integer
                    if 'experience_years' in doctor_profile_data:
                        doctor_profile_data['experience_years'] = int(doctor_profile_data['experience_years'])
                    DoctorProfile.objects.create(user=user, **doctor_profile_data)
                    print("Doctor profile created successfully")
                else:
                    DoctorProfile.objects.create(user=user, specialization='', license_number='')
                    print("Empty doctor profile created")
            except Exception as e:
                print("Error creating doctor profile:", str(e))
                return Response({'error': f'Failed to create doctor profile: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        elif user.user_type == 'patient':
            try:
                if patient_profile_data and isinstance(patient_profile_data, dict):
                    PatientProfile.objects.create(user=user, **patient_profile_data)
                    print("Patient profile created successfully")
                else:
                    PatientProfile.objects.create(user=user)
                    print("Empty patient profile created")
            except Exception as e:
                print("Error creating patient profile:", str(e))
                return Response({'error': f'Failed to create patient profile: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        refresh = RefreshToken.for_user(user)
        return Response({
            'message': f'Welcome {user.first_name} {user.last_name}!',
            'user': UserSerializer(user).data,
            'tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }
        }, status=status.HTTP_201_CREATED)

    print("Serializer errors:", serializer.errors)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    username = request.data.get('username')
    password = request.data.get('password')

    user = authenticate(username=username, password=password)
    if user:
        refresh = RefreshToken.for_user(user)
        return Response({
            'message': f'Welcome back {user.first_name} {user.last_name}!',
            'user': UserSerializer(user).data,
            'tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }
        })
    return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard(request):
    user = request.user

    # Get base user data
    user_data = {
        'id': user.id,
        'username': user.username,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'email': user.email,
        'user_type': user.user_type,
        'phone_number': user.phone_number,
        'address_line1': user.address_line1,
        'city': user.city,
        'state': user.state,
        'pincode': user.pincode,
        'profile_picture': user.profile_picture.url if user.profile_picture else None,
    }

    # Add profile-specific data
    if user.user_type == 'doctor':
        try:
            doctor_profile = user.doctor_profile
            user_data['doctor_profile'] = {
                'specialization': doctor_profile.specialization,
                'license_number': doctor_profile.license_number,
                'experience_years': doctor_profile.experience_years,
                'hospital_name': doctor_profile.hospital_name,
            }
        except:
            user_data['doctor_profile'] = None

    elif user.user_type == 'patient':
        try:
            patient_profile = user.patient_profile
            user_data['patient_profile'] = {
                'date_of_birth': patient_profile.date_of_birth,
                'blood_group': patient_profile.blood_group,
                'emergency_contact': patient_profile.emergency_contact,
                'assigned_doctor_name': f"Dr. {patient_profile.assigned_doctor.user.first_name} {patient_profile.assigned_doctor.user.last_name}" if patient_profile.assigned_doctor else "No doctor assigned",
            }
        except:
            user_data['patient_profile'] = None

    response_data = {
        'message': f'Welcome to your dashboard, {user.first_name} {user.last_name}!',
        'user_data': user_data
    }

    # Add doctor-specific data
    if user.user_type == 'doctor':
        try:
            doctor_profile = user.doctor_profile
            patients = PatientProfile.objects.filter(assigned_doctor=doctor_profile)
            patients_serializer = PatientListSerializer(patients, many=True)
            response_data['patients'] = patients_serializer.data
        except:
            response_data['patients'] = []

    return Response(response_data)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_patients(request):
    if request.user.user_type != 'doctor':
        return Response({'error': 'Only doctors can access this endpoint'}, status=status.HTTP_403_FORBIDDEN)

    try:
        doctor_profile = request.user.doctor_profile
        patients = PatientProfile.objects.filter(assigned_doctor=doctor_profile)
        serializer = PatientListSerializer(patients, many=True)
        return Response(serializer.data)
    except:
        return Response({'error': 'Doctor profile not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_medical_record(request):
    if request.user.user_type != 'doctor':
        return Response({'error': 'Only doctors can add medical records'}, status=status.HTTP_403_FORBIDDEN)

    try:
        doctor_profile = request.user.doctor_profile
        patient_id = request.data.get('patient_id')
        diagnosis = request.data.get('diagnosis')
        prescription = request.data.get('prescription')
        notes = request.data.get('notes', '')

        patient_profile = PatientProfile.objects.get(id=patient_id, assigned_doctor=doctor_profile)

        record = PatientRecord.objects.create(
            patient=patient_profile,
            doctor=doctor_profile,
            diagnosis=diagnosis,
            prescription=prescription,
            notes=notes
        )

        serializer = PatientRecordSerializer(record)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    except PatientProfile.DoesNotExist:
        return Response({'error': 'Patient not found or not assigned to this doctor'}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
