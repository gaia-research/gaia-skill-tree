"""Module entrypoint for `python3 -m scripts.monthly_closeout`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
