import importlib
from pathlib import Path


def import_all_integrations(current_file: Path, package: str | None) -> None:
    current_dir = current_file.parent
    integrations_dir = current_dir / "integrations"

    for file_path in integrations_dir.glob("*.py"):
        if file_path.name == "__init__.py":
            continue
        module_name = file_path.stem
        importlib.import_module(f".integrations.{module_name}", package=package)
