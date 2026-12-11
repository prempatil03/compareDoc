"""Phase 0 smoke test — package imports cleanly."""

from compare_tool import __version__


def test_version_is_set():
    assert __version__ == "0.1.0"
