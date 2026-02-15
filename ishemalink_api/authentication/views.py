from typing import Dict, Any
from rest_framework import status, generics, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from django.contrib.auth import get_user_model
from drf_spectacular.utils import extend_schema, OpenApiResponse
from core.validators import get_nid_validation_response
from .serializers import UserRegistrationSerializer, AgentOnboardingSerializer, NIDVerificationSerializer, UserProfileSerializer

User = get_user_model()

@extend_schema(request=UserRegistrationSerializer, responses={201: UserRegistrationSerializer, 400: OpenApiResponse(description='Validation error')}, tags=['Authentication'])
@api_view(['POST'])
@permission_classes([AllowAny])
def register_user(req: Request) -> Response:
    ser = UserRegistrationSerializer(data=req.data)
    if ser.is_valid():
        try:
            usr = ser.save()
            return Response({"message": "User registered successfully", "user": ser.data}, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({"error": "Registration failed", "details": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    return Response({"error": "Validation failed", "details": ser.errors}, status=status.HTTP_400_BAD_REQUEST)

@extend_schema(request=AgentOnboardingSerializer, responses={201: AgentOnboardingSerializer, 400: OpenApiResponse(description='Validation error')}, tags=['Authentication'])
@api_view(['POST'])
@permission_classes([AllowAny])
def onboard_agent(req: Request) -> Response:
    ser = AgentOnboardingSerializer(data=req.data)
    if ser.is_valid():
        try:
            agt = ser.save()
            return Response({"message": "Agent onboarded successfully", "agent": ser.data}, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({"error": "Agent onboarding failed", "details": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    return Response({"error": "Validation failed", "details": ser.errors}, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
@permission_classes([AllowAny])
def verify_nid(req: Request) -> Response:
    doc: str = req.data.get('nid', '')
    if not doc:
        return Response({"valid": False, "error": "NID is required."}, status=status.HTTP_400_BAD_REQUEST)
    try:
        result: Dict[str, Any] = get_nid_validation_response(doc)
        if result['valid']:
            return Response(result, status=status.HTTP_200_OK)
        return Response(result, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
    except Exception as e:
        return Response({"valid": False, "error": "NID validation service unavailable", "details": str(e)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_current_user_profile(req: Request) -> Response:
    ser = UserProfileSerializer(req.user)
    return Response(ser.data, status=status.HTTP_200_OK)

class UserProfileDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]
    
    def get_object(self):
        return self.request.user
