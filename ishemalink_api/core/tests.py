import unittest
from core.validators import (
    check_rw_mobile,
    check_rw_identity,
    verify_mobile_detailed,
    verify_identity_detailed,
    prettify_mobile,
    prettify_identity,
    get_nid_validation_response,
    get_phone_validation_response
)

class RwandaPhoneValidatorTests(unittest.TestCase):
    def test_valid_phone_numbers(self):
        valid_phones = [
            "+250788123456",
            "+250 788 123 456",
            "+250-788-123-456",
            "+250788 123 456",
            "+250 78 812 3456",
            "+250722123456",
            "+250732123456",
            "+250792123456",
        ]
        for phone in valid_phones:
            with self.subTest(phone=phone):
                self.assertTrue(
                    check_rw_mobile(phone),
                    f"Should accept valid phone: {phone}"
                )
    
    def test_invalid_phone_numbers(self):
        invalid_phones = [
            "+250688123456",
            "+250888123456",
            "0788123456",
            "+25078812345",
            "+2507881234567",
            "+251788123456",
            "+250 788 123",
            "250788123456",
            "+250188123456",
            "",
            None,
        ]
        for phone in invalid_phones:
            with self.subTest(phone=phone):
                self.assertFalse(
                    check_rw_mobile(phone),
                    f"Should reject invalid phone: {phone}"
                )
    
    def test_phone_detailed_validation(self):
        is_valid, error = verify_mobile_detailed("+250788123456")
        self.assertTrue(is_valid)
        self.assertEqual(error, "")
        is_valid, error = verify_mobile_detailed("0788123456")
        self.assertFalse(is_valid)
        self.assertIn("country code", error.lower())
        is_valid, error = verify_mobile_detailed("+25078812")
        self.assertFalse(is_valid)
        self.assertIn("13 characters", error)
        is_valid, error = verify_mobile_detailed("+250688123456")
        self.assertFalse(is_valid)
        self.assertIn("must start with 7", error.lower())
    def test_phone_formatting(self):
        test_cases = [
            ("+250788123456", "+250 788 123 456"),
            ("0788123456", "+250 788 123 456"),
        ]
        for input_phone, expected in test_cases:
            with self.subTest(input=input_phone):
                result = prettify_mobile(input_phone)
                self.assertEqual(result, expected)


class RwandaNIDValidatorTests(unittest.TestCase):
    def test_valid_nids(self):
        valid_nids = [
            "1199680123456789",
            "1 1996 8012 3456 789",
            "1-1996-8012-3456-789",
            "1234567890123456",
            "1000000000000000",
            "1999999999999999",
        ]
        for nid in valid_nids:
            with self.subTest(nid=nid):
                self.assertTrue(
                    check_rw_identity(nid),
                    f"Should accept valid NID: {nid}"
                )
    
    def test_invalid_nids(self):
        invalid_nids = [
            "2199680123456789",
            "119968012345678",
            "11996801234567890",
            "199680123456789A",
            "0199680123456789",
            "",
            None,
            "1234567890",
            "ABCD EFGH IJKL MNOP",
        ]
        for nid in invalid_nids:
            with self.subTest(nid=nid):
                self.assertFalse(
                    check_rw_identity(nid),
                    f"Should reject invalid NID: {nid}"
                )
    
    def test_nid_detailed_validation(self):
        is_valid, error = verify_identity_detailed("1199680123456789")
        self.assertTrue(is_valid)
        self.assertEqual(error, "")
        is_valid, error = verify_identity_detailed("119968012345678")
        self.assertFalse(is_valid)
        self.assertIn("16 digits", error)
        is_valid, error = verify_identity_detailed("2199680123456789")
        self.assertFalse(is_valid)
        self.assertIn("start with 1", error)
        is_valid, error = verify_identity_detailed("119968012345678A")
        self.assertFalse(is_valid)
        self.assertIn("numeric", error.lower())
    def test_nid_formatting(self):
        test_cases = [
            ("1199680123456789", "1199 6801 2345 6789"),
            ("1234567890123456", "1234 5678 9012 3456"),
        ]
        for input_nid, expected in test_cases:
            with self.subTest(input=input_nid):
                result = prettify_identity(input_nid)
                self.assertEqual(result, expected)


class ValidationResponseTests(unittest.TestCase):
    def test_nid_validation_response_valid(self):
        response = get_nid_validation_response("1199680123456789")
        self.assertTrue(response['valid'])
        self.assertEqual(response['nid'], "1199 6801 2345 6789")
        self.assertIn('message', response)
    
    def test_nid_validation_response_invalid(self):
        response = get_nid_validation_response("2199680123456789")
        self.assertFalse(response['valid'])
        self.assertIn('error', response)
        self.assertIn('start with 1', response['error'])
    
    def test_phone_validation_response_valid(self):
        response = get_phone_validation_response("+250788123456")
        self.assertTrue(response['valid'])
        self.assertEqual(response['phone'], "+250 788 123 456")
        self.assertIn('message', response)
    
    def test_phone_validation_response_invalid(self):
        response = get_phone_validation_response("0788123456")
        self.assertFalse(response['valid'])
        self.assertIn('error', response)
        self.assertIn('country code', response['error'].lower())


if __name__ == '__main__':
    unittest.main()
