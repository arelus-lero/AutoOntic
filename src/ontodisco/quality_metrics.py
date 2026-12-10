"""Moved to ``src.ontodisco.metrics.quality_metrics``; this alias keeps old imports and mock targets working."""
import importlib
import sys

sys.modules[__name__] = importlib.import_module("src.ontodisco.metrics.quality_metrics")
