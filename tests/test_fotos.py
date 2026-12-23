import unittest
from datetime import date

from PIL import Image

from fauna.fotos import moment_de_la_foto


class TestMoment(unittest.TestCase):
    def moment(self, data):
        imatge = Image.new("RGB", (1, 1))
        if data is not None:
            imatge.getexif()[0x0132] = data
        return moment_de_la_foto(imatge)

    def test_data_i_hora(self):
        self.assertEqual(self.moment("2026:05:03 07:45:00"), (date(2026, 5, 3), 7))
        self.assertEqual(self.moment("2026:05:03 00:10:00"), (date(2026, 5, 3), 0))

    def test_sense_hora_o_sense_data(self):
        self.assertEqual(self.moment("2026:05:03"), (date(2026, 5, 3), None))
        for data in (None, "", "0000:00:00 00:00:00", "ahir"):
            with self.subTest(data=data):
                self.assertEqual(self.moment(data), (None, None))


if __name__ == "__main__":
    unittest.main()
