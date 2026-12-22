"""Check and fix voiceover scripts before they go into a text-to-speech tool."""
from .core import Issue, check, estimate_seconds, fix, word_count

__version__ = "0.1.0"
__all__ = ["Issue", "check", "fix", "word_count", "estimate_seconds", "__version__"]
