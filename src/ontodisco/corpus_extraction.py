"""Moved to ``src.ontodisco.corpus.corpus_extraction``; this alias keeps old imports and mock targets working."""
import importlib
import sys

sys.modules[__name__] = importlib.import_module("src.ontodisco.corpus.corpus_extraction")
