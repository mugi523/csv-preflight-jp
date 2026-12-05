import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from csv_preflight import decode_csv, main, validate_path, validate_text


class EncodingTests(unittest.TestCase):
    def test_utf8_with_bom(self):
        text, detected = decode_csv("商品,数量\n豆,3\n".encode("utf-8-sig"))
        self.assertEqual(text, "商品,数量\n豆,3\n")
        self.assertEqual(detected, "utf-8-sig")

    def test_plain_utf8(self):
        self.assertEqual(decode_csv("商品,数量".encode("utf-8"))[1], "utf-8")

    def test_windows_cp932(self):
        raw = "商品,数量\r\n①,3\r\n".encode("cp932")
        text, detected = decode_csv(raw)
        self.assertEqual(text, "商品,数量\r\n①,3\r\n")
        self.assertEqual(detected, "cp932")

    def test_explicit_encoding_rejects_incompatible_data(self):
        with self.assertRaises(UnicodeDecodeError):
            decode_csv("商品".encode("cp932"), "utf-8")


class StructureTests(unittest.TestCase):
    def test_valid_with_quotes(self):
        report = validate_text('name,note\nitem,"a,b"\n')
        self.assertTrue(report.ok)
        self.assertEqual(report.records, 2)

    def test_missing_and_extra_fields(self):
        report = validate_text("a,b\n1\n2,3,4\n")
        self.assertEqual(
            [(p.code, p.start_line) for p in report.issues],
            [("ROW_WIDTH", 2), ("ROW_WIDTH", 3)],
        )

    def test_multiline_width_error_reports_physical_lines(self):
        report = validate_text('a,b\n"hello\nworld"\n1,2,3\n')
        self.assertEqual(
            [(p.start_line, p.end_line) for p in report.issues],
            [(2, 3), (4, 4)],
        )

    def test_blank_and_duplicate_headers(self):
        report = validate_text("a, , a\n1,2,3\n")
        self.assertEqual([p.code for p in report.issues], ["BLANK_HEADER", "DUPLICATE_HEADER"])

    def test_empty_file(self):
        self.assertEqual(validate_text("").issues[0].code, "EMPTY_FILE")

    def test_unterminated_quote(self):
        report = validate_text('a,b\n1,"broken\nquoted\n')
        issue = report.issues[0]
        self.assertEqual((issue.code, issue.start_line, issue.end_line), ("CSV_SYNTAX", 2, 3))

    def test_headerless(self):
        self.assertTrue(validate_text("1,1\n2,2\n", has_header=False).ok)

    def test_auto_delimiter_in_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.tsv"
            path.write_bytes(b"a\tb\n1\t2\n")
            report = validate_path(path, delimiter="auto")
            self.assertTrue(report.ok)
            self.assertEqual(report.delimiter, "\t")

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.csv"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                path.write_bytes(b"a,b\n1,2\n")
                self.assertEqual(main([str(path)]), 0)
                path.write_bytes(b"a,b\n1\n")
                self.assertEqual(main([str(path)]), 1)
                self.assertEqual(main([str(path) + ".missing"]), 2)


if __name__ == "__main__":
    unittest.main()
