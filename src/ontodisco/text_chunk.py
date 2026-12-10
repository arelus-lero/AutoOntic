"""Moved to ``src.ontodisco.core.text_chunk``; this alias keeps old imports and mock targets working."""
import importlib
import sys

sys.modules[__name__] = importlib.import_module("src.ontodisco.core.text_chunk")
