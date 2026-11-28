"""Scoring for the KEOS-Qwen corpus.

Separate from the firing path on purpose. `fire.py` records what a call returned;
this package decides whether the answer was right. Conflating the two is what let
seventeen attempts carrying `outcome: OK` be read as seventeen passes.
"""
