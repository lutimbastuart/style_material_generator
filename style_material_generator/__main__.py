"""Allow `python -m style_material_generator ...`."""
from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
