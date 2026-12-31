"""Cross-library IK and whole-body IK benchmark."""

from wbc_ik_bench.schema import (
    DEFAULT_ORIENTATION_TOL_RAD,
    DEFAULT_POSITION_TOL_M,
    RESULTS_SCHEMA_VERSION,
)

__version__ = "0.1.0"

__all__ = [
    "DEFAULT_ORIENTATION_TOL_RAD",
    "DEFAULT_POSITION_TOL_M",
    "RESULTS_SCHEMA_VERSION",
    "__version__",
]
