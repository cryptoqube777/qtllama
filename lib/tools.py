"""Tools module - autodiscovers tool functions from ./tools/ directory.

Each .py file in ./tools/ is imported automatically. Every top-level function
that does not start with an underscore is registered by its function name.

To add tools:    drop a .py file with plain functions into ./tools/
To remove tools: delete the file (then hit Refresh in the UI)
To edit tools:   edit the file, then hit Refresh in the UI

Discovery rules:
  - All non-underscore functions defined in the file are registered.
  - If __all__ is defined, only the names listed there are registered.
  - Functions imported from other modules are never registered (wrong __module__).
"""

import importlib.util
import inspect
import json
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

TOOLS_DIR = Path(__file__).parent / "tools"


def _discover() -> Dict[str, Callable]:
    """Scan TOOLS_DIR for .py files and collect qualifying functions."""
    registry: Dict[str, Callable] = {}
    errors = []
    if not TOOLS_DIR.exists():
        TOOLS_DIR.mkdir(parents=True)
        return registry

    for path in sorted(TOOLS_DIR.glob("*.py")):
        if path.name.startswith("_"):
            continue
        module_name = f"_tool_{path.stem}"
        try:
            spec = importlib.util.spec_from_file_location(module_name, path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[module_name] = module
            spec.loader.exec_module(module)

            explicit = getattr(module, "__all__", None)

            for name, obj in inspect.getmembers(module, inspect.isfunction):
                if obj.__module__ != module_name:
                    continue  # skip functions imported from elsewhere
                if name in registry:
                    errors.append(f"* Duplicate tool name '{name}' in {path.name}")
                    continue
                if explicit is not None:
                    if name in explicit:
                        registry[name] = obj
                else:
                    if not name.startswith("_"):
                        registry[name] = obj
        except Exception as e:
            print(f"[tools] Failed to load {path.name}: {e}", file=sys.stderr)
    if errors:
        raise ValueError("\n".join(errors))
    return registry


TOOL_REGISTRY: Dict[str, Callable] = {}
TOOLS_ERROR: Optional[str] = None

try:
    TOOL_REGISTRY = _discover()
except Exception as e:
    TOOLS_ERROR = str(e)


def reload() -> None:
    """Re-scan the tools directory and refresh the registry in-place."""
    global TOOL_REGISTRY
    stale = [k for k in sys.modules if k.startswith("_tool_")]
    for k in stale:
        del sys.modules[k]
    TOOL_REGISTRY = _discover()


def get_tool_names() -> List[str]:
    """Return sorted list of available tool names."""
    return sorted(TOOL_REGISTRY.keys())


def get_tool_signature(name: str) -> Optional[Dict[str, Any]]:
    """Return parameter info for a tool function."""
    fn = TOOL_REGISTRY.get(name)
    if fn is None:
        return None
    sig = inspect.signature(fn)
    doc = inspect.getdoc(fn) or ""
    params = {}
    for param_name, param in sig.parameters.items():
        ann = param.annotation
        params[param_name] = {
            "annotation": ann.__name__ if hasattr(ann, "__name__") else str(ann),
            "default": param.default if param.default != inspect.Parameter.empty else None,
            "has_default": param.default != inspect.Parameter.empty,
        }
    return {"name": name, "doc": doc, "params": params}


def get_tool_function(name: str) -> Optional[Callable]:
    """Return the actual callable for a tool name."""
    return TOOL_REGISTRY.get(name)


def build_ollama_tool_spec(name: str, param_values: Dict[str, Any]) -> Dict[str, Any]:
    """Build an Ollama-compatible tool specification."""
    fn = TOOL_REGISTRY.get(name)
    if fn is None:
        return {}
    sig = inspect.signature(fn)
    doc = inspect.getdoc(fn) or ""
    type_map = {str: "string", int: "integer", float: "number", bool: "boolean"}
    properties = {}
    required = []
    for param_name, param in sig.parameters.items():
        json_type = type_map.get(param.annotation, "string")
        prop = {"type": json_type, "description": param_name}
        if param.default == inspect.Parameter.empty:
            required.append(param_name)
        else:
            prop["default"] = param_values.get(param_name, param.default)
        if param_name in param_values:
            prop["default"] = param_values[param_name]
        properties[param_name] = prop
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": doc.split("\n")[0],
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
            },
        },
    }
