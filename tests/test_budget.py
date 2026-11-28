import unittest

from fwsize.budget import SizeError, check_growth, check_usage, parse_size
from fwsize.compare import compare
from tests.test_compare import firmware


class SizeParsingTests(unittest.TestCase):
    def test_accepts_binary_suffixes_and_signs(self):
        self.assertEqual(parse_size("512"), 512)
        self.assertEqual(parse_size("256K"), 256 * 1024)
        self.assertEqual(parse_size("2 KiB"), 2048)
        self.assertEqual(parse_size("1MiB"), 1024 * 1024)
        self.assertEqual(parse_size("+1K"), 1024)
        self.assertEqual(parse_size("-2K"), -2048)

    def test_rejects_unknown_or_empty_sizes(self):
        for value in ("", "12MB", "K", "1.5K"):
            with self.subTest(value=value), self.assertRaises(SizeError):
                parse_size(value)


class BudgetTests(unittest.TestCase):
    def test_usage_equal_to_limit_passes(self):
        self.assertEqual(check_usage(firmware(), flash=0x160, ram=0xA0), ())

    def test_usage_above_limit_identifies_resource(self):
        violations = check_usage(firmware(), flash=0x100, ram=0xA0)

        self.assertEqual(len(violations), 1)
        self.assertEqual(violations[0].resource, "flash")
        self.assertEqual(violations[0].actual, 0x160)
        self.assertEqual(violations[0].limit, 0x100)

    def test_growth_limit_is_signed(self):
        old = firmware(flash=100, ram=50)
        new = firmware(flash=80, ram=70)
        result = compare(old, new)

        self.assertEqual(check_growth(result, flash=0, ram=20), ())
        violations = check_growth(result, flash=-30, ram=19)
        self.assertEqual([item.resource for item in violations], ["flash", "ram"])

    def test_unset_limits_do_not_fail(self):
        self.assertEqual(check_usage(firmware()), ())
        self.assertEqual(check_growth(compare(firmware(), firmware())), ())


if __name__ == "__main__":
    unittest.main()
