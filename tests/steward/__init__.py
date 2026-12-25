"""Steward test package.

Makes tests/steward a regular package, matching tests/steward/issuehygiene/,
so pytest keeps the issuehygiene conftest autouse fixtures attached whatever
order the files are passed in. See #2508.
"""
