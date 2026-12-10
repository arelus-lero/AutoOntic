"""Moved to ``src.ontodisco.llm.usage_gate``; this alias keeps old imports and mock targets working."""
import importlib
import sys

sys.modules[__name__] = importlib.import_module("src.ontodisco.llm.usage_gate")
