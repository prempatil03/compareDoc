"""Desktop UI entry: python -m compare_tool.gui"""

from compare_tool.app.ui.main_window import run


def main() -> int:
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
