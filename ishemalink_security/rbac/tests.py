from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from .models import RoleAssignment

User = get_user_model()


class RBACTests(TestCase):
    
    def setUp(self):
        self.client = APIClient()
        self.admin_user = User.objects.create_user(
            username='admin',
            email='admin@example.com',
            password='AdminPass123!',
            phone='+250788111222',
            user_type='ADMIN',
            is_staff=True
        )
        self.regular_user = User.objects.create_user(
            username='customer',
            email='customer@example.com',
            password='CustomerPass123!',
            phone='+250788333444',
            user_type='CUSTOMER'
        )
    
    def test_list_roles_authenticated(self):
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.get('/api/rbac/roles/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('roles', response.data)
    
    def test_list_roles_unauthenticated(self):
        response = self.client.get('/api/rbac/roles/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_assign_role_as_admin_success(self):
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.post('/api/rbac/assign/', {
            'user_id': self.regular_user.id,
            'role': 'DRIVER'
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.regular_user.refresh_from_db()
        self.assertEqual(self.regular_user.user_type, 'DRIVER')
    
    def test_assign_role_as_non_admin_forbidden(self):
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.post('/api/rbac/assign/', {
            'user_id': self.admin_user.id,
            'role': 'DRIVER'
        })
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_assign_invalid_role(self):
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.post('/api/rbac/assign/', {
            'user_id': self.regular_user.id,
            'role': 'INVALID_ROLE'
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_assign_role_missing_user_id(self):
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.post('/api/rbac/assign/', {
            'role': 'DRIVER'
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_assign_agent_role_requires_sector(self):
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.post('/api/rbac/assign/', {
            'user_id': self.regular_user.id,
            'role': 'AGENT'
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_assign_agent_role_with_sector(self):
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.post('/api/rbac/assign/', {
            'user_id': self.regular_user.id,
            'role': 'AGENT',
            'sector': 'Kigali'
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.regular_user.refresh_from_db()
        self.assertEqual(self.regular_user.sector, 'Kigali')
    
    def test_role_history_own_user(self):
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.get('/api/rbac/history/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['username'], 'customer')
    
    def test_role_history_other_user_as_admin(self):
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get(f'/api/rbac/history/?user_id={self.regular_user.id}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_role_history_other_user_as_non_admin_forbidden(self):
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.get(f'/api/rbac/history/?user_id={self.admin_user.id}')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class RoleAssignmentModelTests(TestCase):
    
    def setUp(self):
        self.admin = User.objects.create_user(
            username='modeladmin',
            email='modeladmin@example.com',
            password='Pass123!',
            phone='+250788888999',
            user_type='ADMIN'
        )
        self.user = User.objects.create_user(
            username='modeluser',
            email='modeluser@example.com',
            password='Pass123!',
            phone='+250788777888',
            user_type='CUSTOMER'
        )
    
    def test_role_assignment_creation(self):
        assignment = RoleAssignment.objects.create(
            user=self.user,
            role='DRIVER',
            assigned_by=self.admin
        )
        self.assertEqual(assignment.role, 'DRIVER')
        self.assertEqual(assignment.assigned_by, self.admin)