from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

User = get_user_model()


class AuthenticationTests(TestCase):
    
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='TestPass123!',
            phone='+250788123456'
        )
    
    def test_jwt_login_success(self):
        response = self.client.post('/api/auth/token/obtain/', {
            'username': 'testuser',
            'password': 'TestPass123!'
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
    
    def test_jwt_login_invalid_credentials(self):
        response = self.client.post('/api/auth/token/obtain/', {
            'username': 'testuser',
            'password': 'WrongPassword'
        })
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_jwt_login_missing_username(self):
        response = self.client.post('/api/auth/token/obtain/', {
            'password': 'TestPass123!'
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_jwt_login_missing_password(self):
        response = self.client.post('/api/auth/token/obtain/', {
            'username': 'testuser'
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_session_login_success(self):
        response = self.client.post('/api/auth/login/session/', {
            'username': 'testuser',
            'password': 'TestPass123!'
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('user', response.data)
        self.assertEqual(response.data['auth_method'], 'session')
    
    def test_session_logout(self):
        self.client.login(username='testuser', password='TestPass123!')
        response = self.client.post('/api/auth/logout/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_whoami_authenticated(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get('/api/auth/whoami/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['user']['username'], 'testuser')
    
    def test_whoami_unauthenticated(self):
        response = self.client.get('/api/auth/whoami/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_password_change_success(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post('/api/auth/password/change/', {
            'old_password': 'TestPass123!',
            'new_password': 'NewPass456!',
            'confirm_password': 'NewPass456!'
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_password_change_wrong_old_password(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post('/api/auth/password/change/', {
            'old_password': 'WrongPassword',
            'new_password': 'NewPass456!',
            'confirm_password': 'NewPass456!'
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_password_change_mismatch(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post('/api/auth/password/change/', {
            'old_password': 'TestPass123!',
            'new_password': 'NewPass456!',
            'confirm_password': 'DifferentPass!'
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class TokenBlacklistTests(TestCase):
    
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='tokenuser',
            email='token@example.com',
            password='TokenPass123!',
            phone='+250788999888'
        )
    
    def test_token_blacklist_success(self):
        login_response = self.client.post('/api/auth/token/obtain/', {
            'username': 'tokenuser',
            'password': 'TokenPass123!'
        })
        refresh_token = login_response.data['refresh']
        
        self.client.force_authenticate(user=self.user)
        response = self.client.post('/api/auth/token/blacklist/', {
            'refresh': refresh_token
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_token_blacklist_missing_token(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post('/api/auth/token/blacklist/', {})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)