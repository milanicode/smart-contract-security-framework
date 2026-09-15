"""sfsec — deterministic tooling for the Smart Contract Security Verification Framework.

The tooling is the authority on security status. AI agents and humans are
orchestrators: they invoke these commands and supply analysis artifacts, but
only the runner writes ledger records and only the gate declares completeness.
"""

from sfsec.framework import framework_version

__all__ = ["framework_version"]
