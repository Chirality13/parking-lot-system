from pathlib import Path
import subprocess
import sys

ROOT_DIR: Path = Path(__file__).resolve().parent.parent
MAIN_PY: Path = ROOT_DIR / "main.py"
SAMPLE_INPUT: Path = ROOT_DIR / "sample_input.txt"

EXPECTED_SAMPLE_OUTPUT: list[str] = [
    "Created a parking lot with 10 usable slots",
    "Allocated slot: (2, 1)",
    "Allocated slot: (2, 3)",
    "Allocated slot: (2, 5)",
    "Allocated slot: (1, 7)",
    "Allocated slot: (2, 7)",
    "Allocated slot: (4, 7)",
    "Allocated slot: (4, 4)",
    "Allocated slot: (5, 7)",
    "Allocated slot: (3, 1)",
    "Allocated slot: (4, 2)",
    "Slot (1, 7) is free",
    "Slot (2, 1) is free",
    "Slot        Registration No   Colour",
    "(2, 3)      KA-01-HH-9999     White",
    "(2, 5)      KA-01-BB-0001     Black",
    "(2, 7)      KA-01-HH-2701     Blue",
    "(3, 1)      KA-01-HH-8888     Red",
    "(4, 2)      KA-01-HH-1111     Blue",
    "(4, 4)      KA-01-HH-5555     Grey",
    "(4, 7)      KA-01-HH-3141     Black",
    "(5, 7)      KA-01-HH-6666     White",
    "Allocated slot: (2, 1)",
    "Allocated slot: (1, 7)",
    "Sorry, parking lot is full",
    "DL-12-AA-9999, KA-01-P-333, KA-01-HH-9999, KA-01-HH-6666",
    "(1, 7), (2, 1), (2, 3), (5, 7)",
    "(4, 7)",
    "Not found",
    "Not found",
]


def test_e2e_sample_input_cli() -> None:
    proc = subprocess.run(
        [sys.executable, str(MAIN_PY), str(SAMPLE_INPUT)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert proc.stderr == ""
    assert proc.stdout.splitlines() == EXPECTED_SAMPLE_OUTPUT


def test_cli_missing_argument_exits_cleanly() -> None:
    proc = subprocess.run(
        [sys.executable, str(MAIN_PY)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1
    assert proc.stderr.strip() != ""
    assert "Traceback" not in proc.stderr


def test_cli_missing_file_exits_cleanly() -> None:
    proc = subprocess.run(
        [sys.executable, str(MAIN_PY), str(ROOT_DIR / "does_not_exist_12345.txt")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1
    assert proc.stderr.strip() != ""
    assert "Traceback" not in proc.stderr


def test_cli_malformed_input_crlf_and_blank_lines(tmp_path: Path) -> None:
    bad_file: Path = tmp_path / "malformed.txt"
    content: str = (
        "\r\n"
        "   \r\n"
        "unknown_cmd foo\r\n"
        "create_parking_lot 2 2\r\n"
        "EP\r\n"
        "P#\r\n"
        "leave abc 1\r\n"
        "park   REG-1   White\r\n"
        "status extra_arg\r\n"
        "status\r\n"
    )
    bad_file.write_bytes(content.encode("utf-8"))

    proc = subprocess.run(
        [sys.executable, str(MAIN_PY), str(bad_file)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert "Traceback" not in proc.stderr
    assert "Traceback" not in proc.stdout

    lines: list[str] = proc.stdout.splitlines()
    assert lines[0].startswith("Invalid command:")
    assert lines[1] == "Created a parking lot with 2 usable slots"
    assert lines[2].startswith("Invalid command:")
    assert lines[3] == "Allocated slot: (1, 2)"
    assert lines[4].startswith("Invalid command:")
    assert lines[5] == "Slot        Registration No   Colour"
    assert lines[6] == "(1, 2)      REG-1             White"
