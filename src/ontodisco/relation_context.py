"""Moved to ``src.ontodisco.normative.relation_context``; this alias keeps old imports and mock targets working."""
import importlib
import sys

sys.modules[__name__] = importlib.import_module("src.ontodisco.normative.relation_context")
