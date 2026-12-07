"""FFT Channel Vocoder - Apply spectral envelope transfer using FFT processing."""

import logging

# Imported as run_vocoder, not main: binding the name "main" here would
# shadow the main submodule itself (fft_channel_vocoder.main), making the
# submodule unreachable through the package's public attributes.
from .main import files_exist, whisper
from .main import main as run_vocoder

# Library convention: stay silent unless the calling program configures logging.
logging.getLogger(__name__).addHandler(logging.NullHandler())

__version__ = "1.3.0"
__all__ = ["files_exist", "run_vocoder", "whisper"]
