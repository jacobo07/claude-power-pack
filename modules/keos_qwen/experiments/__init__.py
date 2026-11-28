"""Bounded experiments against the pinned local model.

Every experiment here consults the one ledger before EVERY call and records after
each one. An experiment that decides its budget once and then spends N calls has
a bound on paper only.
"""
