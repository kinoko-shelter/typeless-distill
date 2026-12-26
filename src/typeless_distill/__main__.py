"""Allow running `python -m typeless_distill`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
