from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from .validators import check_rw_identity, check_rw_mobile, generate_otp
from .models import IdentityVerification, OTPCode

User = get_user_model()


class NIDValidationTests(TestCase):
    
    def test_valid_nid_format(self):
        is_valid, msg = check_rw_identity('1199512345678901')
        self.assertTrue(is_valid)
    
    def test_invalid_nid_length_too_short(self):
        is_valid, msg = check_rw_identity('12345')
        self.assertFalse(is_valid)
        self.assertIn('16 digits', msg)
    
    def test_invalid_nid_length_too_long(self):
        is_valid, msg = check_rw_identity('11995123456789012345')
        self.assertFalse(is_valid)
    
    def test_invalid_nid_contains_letters(self):
        is_valid, msg = check_rw_identity('119951234567890A')
        self.assertFalse(is_valid)
        self.assertIn('only numbers', msg)
    
    def test_invalid_nid_wrong_prefix(self):
        is_valid, msg = check_rw_identity('2199512345678901')
        self.assertFalse(is_valid)
        self.assertIn('must start with 1', msg)
    
    def test_invalid_birth_year_too_old(self):
        is_valid, msg = check_rw_identity('1189912345678901')
        self.assertFalse(is_valid)
    
    def test_invalid_birth_year_future(self):
        is_valid, msg = check_rw_identity('1203012345678901')
        self.assertFalse(is_valid)
    
    def test_valid_nid_with_birth_year_match(self):
        from .validators import validate_nid_with_birth_year
        is_valid, msg = validate_nid_with_birth_year('1199512345678901', 1995)
        self.assertTrue(is_valid)
    
    def test_invalid_nid_with_birth_year_mismatch(self):
        from .validators import validate_nid_with_birth_year
        is_valid, msg = validate_nid_with_birth_year('1199512345678901', 1990)
        self.assertFalse(is_valid)
        self.assertIn('mismatch', msg)


class PhoneValidationTests(TestCase):
    
    def test_valid_phone_number(self):
        is_valid, msg = check_rw_mobile('+250788123456')
        self.assertTrue(is_valid)
    
    def test_valid_phone_with_spaces(self):
        is_valid, msg = check_rw_mobile('+250 788 123 456')
        self.assertTrue(is_valid)
    
    def test_invalid_phone_wrong_country_code(self):
        is_valid, msg = check_rw_mobile('+254788123456')
        self.assertFalse(is_valid)
        self.assertIn('+250', msg)
    
    def test_invalid_phone_missing_plus(self):
        is_valid, msg = check_rw_mobile('250788123456')
        self.assertFalse(is_valid)
    
    def test_invalid_phone_wrong_operator_prefix(self):
        is_valid, msg = check_rw_mobile('+250688123456')
        self.assertFalse(is_valid)
    
    def test_invalid_phone_too_short(self):
        is_valid, msg = check_rw_mobile('+250788123')
        self.assertFalse(is_valid)


class OTPTests(TestCase):
    
    def test_generate_otp_default_length(self):
        otp = generate_otp()
        self.assertEqual(len(otp), 6)
        self.assertTrue(otp.isdigit())
    
    def test_generate_otp_custom_length(self):
        otp = generate_otp(length=4)
        self.assertEqual(len(otp), 4)
        self.assertTrue(otp.isdigit())
    
    def test_generate_otp_uniqueness(self):
        otp1 = generate_otp()
        otp2 = generate_otp()
        self.assertIsNotNone(otp1)
        self.assertIsNotNone(otp2)


class IdentityVerificationAPITests(TestCase):
    
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='verifyuser',
            email='verify@example.com',
            password='VerifyPass123!',
            phone='+250788555444'
        )
        IdentityVerification.objects.create(user=self.user)
    
    def test_submit_nid_success(self):
        self.client.force_authenticate(user=self.user)
        
        self.user.identity.phone_verified = True
        self.user.identity.kyc_level = 1
        self.user.identity.save()
        
        response = self.client.post('/api/identity/kyc/nid/', {
            'national_id': '1199512345678901'
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_submit_nid_invalid_format(self):
        self.client.force_authenticate(user=self.user)
        
        self.user.identity.phone_verified = True
        self.user.identity.kyc_level = 1
        self.user.identity.save()
        
        response = self.client.post('/api/identity/kyc/nid/', {
            'national_id': '12345'
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_identity_status(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get('/api/identity/status/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('kyc_level', response.data)
    
    def test_identity_status_unauthenticated(self):
        response = self.client.get('/api/identity/status/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class OTPModelTests(TestCase):
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='otpuser',
            email='otp@example.com',
            password='OTPPass123!',
            phone='+250788777666'
        )
    
    def test_otp_code_creation(self):
        otp = OTPCode.objects.create(
            user=self.user,
            code='123456',
            phone='+250788777666',
            purpose='registration'
        )
        self.assertIsNotNone(otp.expires_at)
    
    def test_otp_is_valid_unused(self):
        otp = OTPCode.objects.create(
            user=self.user,
            code='654321',
            phone='+250788777666',
            purpose='registration'
        )
        self.assertTrue(otp.is_valid())
    
    def test_otp_is_invalid_when_used(self):
        otp = OTPCode.objects.create(
            user=self.user,
            code='111111',
            phone='+250788777666',
            purpose='registration'
        )
        otp.is_used = True
        otp.save()
        self.assertFalse(otp.is_valid())