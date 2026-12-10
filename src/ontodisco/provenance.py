"""Moved to ``src.ontodisco.core.provenance``; this alias keeps old imports and mock targets working."""
import importlib
import sys

sys.modules[__name__] = importlib.import_module("src.ontodisco.core.provenance")
