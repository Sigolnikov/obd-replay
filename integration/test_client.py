import unittest

from examples.python_obd import run


class ClientTest(unittest.TestCase):
    def test_rpm_no_data_and_speed_retry(self):
        self.assertEqual(run(), (1726, True, 42, 50))
