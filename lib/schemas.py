"""Schemas module - autodiscovers Pydantic models from ./schemas/ directory.

Each .py file in ./schemas/ is imported automatically. Any class that
subclasses pydantic.BaseModel is registered by its class name.

To add a schema:   drop a new .py file into ./schemas/
To remove a schema: delete or move the file out of ./schemas/
To edit a schema:  edit the file, then hit the Refresh button in the UI
                   (or restart the app)
"""

import importlib.util
import inspect
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel

# Directory that contains individual schema files
SCHEMAS_DIR = Path(__file__).parent / "schemas"


def _discover() -> Dict[str, type[BaseModel]]:
    """Scan SCHEMAS_DIR for .py files and collect all BaseModel subclasses.

    Registration rules (applied in order):
    1. If the file defines __all__, only names listed there are registered.
    2. Otherwise, any BaseModel subclass defined in that file is registered,
       unless its name starts with an underscore (treated as private/helper).
    """
    registry: Dict[str, type[BaseModel]] = {}
    errors = []
    if not SCHEMAS_DIR.exists():
        SCHEMAS_DIR.mkdir(parents=True)
        return registry

    for path in sorted(SCHEMAS_DIR.glob("*.py")):
        if path.name.startswith("_"):
            continue  # skip __init__.py etc.
        module_name = f"_schema_{path.stem}"
        try:
            spec = importlib.util.spec_from_file_location(module_name, path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[module_name] = module
            spec.loader.exec_module(module)

            explicit = getattr(module, "__all__", None)

            for name, obj in inspect.getmembers(module, inspect.isclass):
                if not (issubclass(obj, BaseModel) and obj is not BaseModel):
                    continue
                if obj.__module__ != module_name:
                    continue  # imported from elsewhere (e.g. BaseModel itself)
                if name in registry:
                    errors.append(f"* Duplicate schema name '{name}' in {path.name}")
                if explicit is not None:
                    if name in explicit:
                        registry[name] = obj
                else:
                    if not name.startswith("_"):
                        registry[name] = obj
        except Exception as e:
            print(f"[schemas] Failed to load {path.name}: {e}", file=sys.stderr)
    if errors:
        raise ValueError("\n".join(errors))
    return registry


SCHEMA_REGISTRY: Dict[str, type[BaseModel]] = {}
SCHEMA_ERROR: Optional[str] = None

try:
    SCHEMA_REGISTRY = _discover()
except Exception as e:
    SCHEMA_ERROR = str(e)


def reload() -> None:
    """Re-scan the schemas directory and refresh the registry in-place.
    Call this when the Refresh button is pressed in the UI.
    """
    global SCHEMA_REGISTRY
    stale = [k for k in sys.modules if k.startswith("_schema_")]
    for k in stale:
        del sys.modules[k]
    SCHEMA_REGISTRY = _discover()


def get_schema_names() -> List[str]:
    """Return sorted list of available schema names."""
    return sorted(SCHEMA_REGISTRY.keys())


def get_schema_json(name: str) -> Optional[str]:
    """Return JSON schema string for the given model name."""
    model = SCHEMA_REGISTRY.get(name)
    if model is None:
        return None
    return json.dumps(model.model_json_schema(), indent=2)


def get_schema_class(name: str) -> Optional[type[BaseModel]]:
    """Return the pydantic class for the given name."""
    return SCHEMA_REGISTRY.get(name)
