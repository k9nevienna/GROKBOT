import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec=importlib.util.spec_from_file_location("import_kraken",Path(__file__).resolve().parents[1]/"paper/import_kraken.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class ImportTest(unittest.TestCase):
    def test_exact_coverage_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/"XBTEUR_240.csv"
            src.write_text("0,10,12,9,11,100,5\n14400,11,12,10,10,120,7\n")
            result=m.convert(src,root/"out","BTC/EUR",240,0,28800)
            self.assertEqual(result["rows"],2)
            self.assertEqual(json.loads((root/"out/BTC_EUR-4h.json").read_text())[1][0],14400000)
            with self.assertRaises(FileExistsError): m.convert(src,root/"out","BTC/EUR",240,0,28800)

    def test_daily_filename(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); src=root/"XBTEUR_1440.csv"
            src.write_text("0,10,12,9,11,100,5\n")
            m.convert(src,root/"out","BTC/EUR",1440,0,86400)
            self.assertTrue((root/"out/BTC_EUR-1d.json").is_file())

    def test_gap_duplicate_invalid_candle(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/"XBTEUR_240.csv"
            for data in ["0,10,12,9,11,100,5\n",
                         "0,10,12,9,11,100,5\n0,10,12,9,11,100,5\n",
                         "0,10,8,9,11,100,5\n14400,11,12,10,10,120,7\n"]:
                src.write_text(data)
                with self.assertRaises(ValueError):
                    m.convert(src,root/"out","BTC/EUR",240,0,28800)
                self.assertFalse((root/"out").exists())

if __name__=="__main__": unittest.main()
