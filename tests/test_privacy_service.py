import unittest

from app.services.privacy_service import mask_student_number


class PrivacyServiceTestCase(unittest.TestCase):

    def test_masks_student_number(self):
        self.assertEqual(
            mask_student_number("2023-59928"),
            "******9928"
        )

    def test_masks_short_student_number(self):
        self.assertEqual(
            mask_student_number("1234"),
            "****"
        )

    def test_handles_empty_student_number(self):
        self.assertEqual(mask_student_number(""), "")

    def test_handles_none(self):
        self.assertIsNone(mask_student_number(None))


if __name__ == "__main__":
    unittest.main()
