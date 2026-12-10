"""Moved to ``src.ontodisco.corpus.pdf_to_corpus``; this alias keeps old imports and mock targets working."""
import importlib
import sys

sys.modules[__name__] = importlib.import_module("src.ontodisco.corpus.pdf_to_corpus")
