import logging
import sys
from pathlib import Path

from .configure_program import configure
from .help import show_help
from .main import main as run_vocoder


def show_progress_messages():
    """Print the vocoder's own info log messages to the terminal as plain lines."""
    package_logger = logging.getLogger("fft_channel_vocoder")
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(message)s"))
    package_logger.addHandler(handler)
    package_logger.setLevel(logging.INFO)


def cli():
    show_progress_messages()
    if len(sys.argv) < 2:
        check_and_run_vocoder()
        return

    arg = sys.argv[1]

    if arg in ["-h", "--help"]:
        show_help()
    elif arg in ["-c", "--config"]:
        configure()
    else:
        check_and_run_vocoder()


def check_and_run_vocoder():
    input_path = Path("input")

    if not input_path.exists():
        print("Error: input folder does not exist.")
        print()
        show_help()
        return

    has_files = False
    for extension in ["wav", "mid", "txt"]:
        if any(input_path.glob(f"*.{extension}")):
            has_files = True
            break

    if not has_files:
        print("Error: No input files found in input folder.")
        print()
        show_help()
        return

    output_path = Path("output")
    output_path.mkdir(exist_ok=True)

    run_vocoder()
