from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.throttling import AnonRateThrottle
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth import login, logout
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from drf_spectacular.utils import extend_schema, OpenApiResponse
from typing import Dict, Any
from .models import User, LoginAttempt
from .serializers import (
    SessionLoginSerializer, JWTLoginSerializer, 
    UserSerializer, PasswordChangeSerializer
)


class LoginRateThrottle(AnonRateThrottle):
    rate = '5/m'


def log_login_attempt(req, username: str, success: bool) -> None:
    LoginAttempt.objects.create(
        username=username,
        ip_address=req.META.get('REMOTE_ADDR', '0.0.0.0'),
        success=success,
        user_agent=req.META.get('HTTP_USER_AGENT', '')
    )


@extend_schema(
    request=SessionLoginSerializer,
    responses={200: UserSerializer, 401: OpenApiResponse(description='Invalid credentials')},
    tags=['Authentication - Session']
)
@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([LoginRateThrottle])
def session_login(req) -> Response:
    ser = SessionLoginSerializer(data=req.data)
    if ser.is_valid():
        user = ser.validated_data['user']
        login(req, user)
        log_login_attempt(req, user.username, True)
        
        return Response({
            'message': 'Login successful',
            'auth_method': 'session',
            'user': UserSerializer(user).data
        })
    
    log_login_attempt(req, req.data.get('username', ''), False)
    return Response(ser.errors, status=status.HTTP_401_UNAUTHORIZED)


@extend_schema(
    responses={200: OpenApiResponse(description='Logout successful')},
    tags=['Authentication - Session']
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def session_logout(req) -> Response:
    logout(req)
    return Response({'message': 'Logged out successfully'})


@extend_schema(
    request=JWTLoginSerializer,
    responses={200: OpenApiResponse(description='JWT tokens'), 401: OpenApiResponse(description='Invalid credentials')},
    tags=['Authentication - JWT']
)
@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([LoginRateThrottle])
def jwt_obtain_token(req) -> Response:
    ser = JWTLoginSerializer(data=req.data)
    if ser.is_valid():
        from django.contrib.auth import authenticate
        user = authenticate(
            username=ser.validated_data['username'],
            password=ser.validated_data['password']
        )
        
        if user:
            log_login_attempt(req, user.username, True)
            refresh = RefreshToken.for_user(user)
            refresh['user_type'] = user.user_type
            refresh['is_verified'] = user.is_verified
            
            return Response({
                'refresh': str(refresh),
                'access': str(refresh.access_token),
                'user': UserSerializer(user).data
            })
        
        log_login_attempt(req, ser.validated_data['username'], False)
        return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
    
    return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    responses={200: UserSerializer},
    tags=['Authentication - Common']
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def whoami(req) -> Response:
    auth_method = 'session' if req.session.session_key else 'jwt'
    
    return Response({
        'user': UserSerializer(req.user).data,
        'auth_method': auth_method,
        'is_authenticated': True
    })


@extend_schema(
    request=PasswordChangeSerializer,
    responses={200: OpenApiResponse(description='Password changed'), 400: OpenApiResponse(description='Validation error')},
    tags=['Authentication - Common']
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def change_password(req) -> Response:
    ser = PasswordChangeSerializer(data=req.data)
    if ser.is_valid():
        user = req.user
        
        if not user.check_password(ser.validated_data['old_password']):
            return Response({'error': 'Current password is incorrect'}, status=status.HTTP_400_BAD_REQUEST)
        
        user.set_password(ser.validated_data['new_password'])
        user.save()
        
        return Response({'message': 'Password changed successfully'})
    
    return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    responses={200: OpenApiResponse(description='Token blacklisted'), 400: OpenApiResponse(description='Invalid token')},
    tags=['Authentication - JWT']
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def blacklist_token(req) -> Response:
    try:
        refresh_token = req.data.get('refresh')
        if not refresh_token:
            return Response({'error': 'Refresh token required'}, status=status.HTTP_400_BAD_REQUEST)
        
        token = RefreshToken(refresh_token)
        token.blacklist()
        
        return Response({'message': 'Token blacklisted successfully. User logged out.'})
    except Exception as e:
        return Response({'error': f'Token blacklist failed: {str(e)}'}, status=status.HTTP_400_BAD_REQUEST)