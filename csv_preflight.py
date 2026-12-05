"""Validate the basic structure of a CSV file before importing it."""

from __future__ import annotations

import argparse
import csv
import io
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Problem:
    start_line: int
    end_line: int
    code: str
    message: str

    def __str__(self) -> str:
        lines = (
            f"{self.start_line}-{self.end_line}"
            if self.start_line != self.end_line
            else str(self.start_line)
        )
        return f"line {lines}: [{self.code}] {self.message}"


@dataclass(frozen=True)
class Report:
    encoding: str
    delimiter: str
    records: int
    issues: tuple[Problem, ...]

    @property
    def ok(self) -> bool:
        return not self.issues


def decode_csv(raw: bytes, encoding: str = "auto") -> tuple[str, str]:
    """Decode a UTF-8 (with or without BOM) or Windows-31J/CP932 file."""
    if encoding != "auto":
        return raw.decode(encoding), encoding
    # A UTF-8 BOM is part of the encoding, not the first header.
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig"), "utf-8-sig"
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return raw.decode("cp932"), "cp932"


def choose_delimiter(text: str, requested: str) -> str:
    """Resolve names or detect a comma, tab, semicolon or pipe delimiter."""
    aliases = {"comma": ",", "tab": "\t", "semicolon": ";", "pipe": "|"}
    if requested != "auto":
        if requested in aliases:
            return aliases[requested]
        if len(requested) == 1 and requested not in '"\r\n\x00':
            return requested
        raise ValueError("delimiter must be a single character or a supported name")
    try:
        return csv.Sniffer().sniff(text[:65536], delimiters=",\t;|").delimiter
    except csv.Error:
        return ","


def validate_text(
    text: str,
    *,
    encoding: str = "unknown",
    delimiter: str = ",",
    has_header: bool = True,
) -> Report:
    """Report structural errors without rewriting or printing input records."""
    issues: list[Problem] = []
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
    expected_width: int | None = None
    records = 0

    while True:
        start = reader.line_num + 1
        try:
            row = next(reader)
        except StopIteration:
            break
        except csv.Error as exc:
            issues.append(Problem(start, max(start, reader.line_num), "CSV_SYNTAX", str(exc)))
            # A broken quoted record can consume several following lines;
            # subsequent record boundaries cannot be inferred reliably.
            break
        end = reader.line_num
        records += 1

        if expected_width is None:
            expected_width = len(row)
            if expected_width == 0:
                issues.append(Problem(start, end, "EMPTY_FIRST_RECORD", "first record has no fields"))
            if has_header:
                normalized = [name.strip() for name in row]
                blanks = [str(i + 1) for i, name in enumerate(normalized) if not name]
                if blanks:
                    issues.append(Problem(start, end, "BLANK_HEADER",
                                          f"empty column name at position(s) {', '.join(blanks)}"))
                counts = Counter(name for name in normalized if name)
                duplicates = [str(i + 1) for i, name in enumerate(normalized) if counts[name] > 1]
                if duplicates:
                    issues.append(Problem(start, end, "DUPLICATE_HEADER",
                                          f"duplicate column name at position(s) {', '.join(duplicates)}"))
        elif len(row) != expected_width:
            issues.append(Problem(start, end, "ROW_WIDTH",
                                  f"expected {expected_width} field(s), found {len(row)}"))

    if not records and not issues:
        issues.append(Problem(1, 1, "EMPTY_FILE", "file contains no CSV records"))
    return Report(encoding, delimiter, records, tuple(issues))


def validate_path(
    path: Path,
    *,
    encoding: str = "auto",
    delimiter: str = "comma",
    has_header: bool = True,
) -> Report:
    text, actual_encoding = decode_csv(path.read_bytes(), encoding)
    actual_delimiter = choose_delimiter(text, delimiter)
    return validate_text(
        text,
        encoding=actual_encoding,
        delimiter=actual_delimiter,
        has_header=has_header,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check CSV structure locally before importing a file."
    )
    parser.add_argument("path", type=Path, help="CSV file to inspect")
    parser.add_argument(
        "--encoding", choices=("auto", "utf-8", "utf-8-sig", "cp932"), default="auto",
        help="input encoding (default: auto, UTF-8 then CP932)",
    )
    parser.add_argument(
        "--delimiter", default="comma",
        help="comma, tab, semicolon, pipe, auto, or a single character (default: comma)",
    )
    parser.add_argument("--no-header", action="store_true", help="treat the first record as data")
    args = parser.parse_args(argv)
    try:
        report = validate_path(
            args.path,
            encoding=args.encoding,
            delimiter=args.delimiter,
            has_header=not args.no_header,
        )
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"Unable to read CSV: {exc}", file=sys.stderr)
        return 2

    for problem in report.issues:
        print(problem)
    status = "OK" if report.ok else "FAILED"
    print(f"{status}: {report.records} record(s), {len(report.issues)} issue(s); "
          f"encoding={report.encoding}, delimiter={report.delimiter!r}")
    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
