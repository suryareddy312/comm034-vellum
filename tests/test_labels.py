from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from labels import measure, sentences, word_frequency, sentence_starts, sentence_lengths


class Measures(unittest.TestCase):
    def test_file_api(self):
        with TemporaryDirectory() as folder:
            f = Path(folder, "label.txt")
            f.write_text("The pin. The pin is bent!", encoding="utf8")
            self.assertEqual([("pin", 2), ("bent", 1)], word_frequency(f))
            self.assertEqual([("the", 2)], sentence_starts(f))
            self.assertEqual(dict(mean=3, median=3, sd=1), sentence_lengths(f))

    def test_quotes_and_titles(self):
        t = 'Dr. Gill said “Look!” Is it blue?! Yes.'.encode()
        self.assertEqual([4,3,1], list(map(len, sentences(t))))

    def test_blank_and_soft_line_break(self):
        self.assertEqual([["red", "ink"], ["wax"]], list(sentences(b"red\r\nink\r\n\r\nwax")))

    def test_order_and_limits(self):
        r = measure(" ".join(f"Label{i}." for i in range(66)).encode())
        self.assertEqual((50,30),(len(r["terms"]),len(r["openings"])))
        self.assertEqual("label10",r["terms"][2][0])

    def test_empty(self):
        self.assertIsNone(measure(b'... !')["lengths"]["sd"])

    def test_unicode(self):
        r = measure("\ufeffPotter’s POTTER'S slip-cast. Café cafe\u0301".encode())
        self.assertEqual([("café",2),("potter's",2),("slip-cast",1)], r["terms"])

    def test_number(self):
        self.assertEqual(1, measure(b"Made in 1922.5 or later.")["sentences"])

    def test_single(self):
        self.assertEqual(0,measure(b"One line")["lengths"]["sd"])

    def test_bad_encoding(self):
        with self.assertRaises(UnicodeDecodeError):
            measure(b"\xff")

    def test_originals(self):
        for f in (Path(__file__).parents[1]/"examples").glob("*.txt"):
            r = measure(f.read_bytes())
            self.assertEqual(r["words"], sum(k*n for k,n in r["histogram"]))
