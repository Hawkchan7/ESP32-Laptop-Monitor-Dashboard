"""Small protocol-format checks; run with: python -m unittest discover -s tests"""
import unittest
from datetime import datetime

class ProtocolTests(unittest.TestCase):
    def test_example_packet_has_ten_fields(self):
        packet = "18.0,62.4,35.0,54.0,2048,8192,120.0,game.exe,29-12-2026,14:25:30"
        self.assertEqual(len(packet.split(",")), 10)

    def test_date_time_formats(self):
        now = datetime(2026, 12, 29, 14, 25, 30)
        self.assertEqual(now.strftime("%d-%m-%Y"), "29-12-2026")
        self.assertEqual(now.strftime("%H:%M:%S"), "14:25:30")

if __name__ == "__main__":
    unittest.main()
