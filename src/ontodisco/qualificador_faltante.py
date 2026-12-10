"""Moved to ``src.ontodisco.normative.qualificador_faltante``; this alias keeps old imports and mock targets working."""
import importlib
import sys

sys.modules[__name__] = importlib.import_module("src.ontodisco.normative.qualificador_faltante")
