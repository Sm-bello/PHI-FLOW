"""PHI-FLOW core: Physics-informed urban airflow reconstruction and virtual sensing.

Public surface of phi-flow-core. Every module below is importable from the
package root:

    from phi_flow import contracts, geometry, reference, sensors, reconstruction
    from phi_flow import validation, exposure, osm_urban

The ``api`` module depends on scipy and is imported lazily:

    from phi_flow.api import PhiFlowService   # requires scipy
"""

from phi_flow import contracts, exposure, geometry, osm_urban, reference
from phi_flow import reconstruction, sensors, validation

from phi_flow.contracts import (
    CoordinateFrame,
    ExperimentProvenance,
    FlowField,
    ReconstructionResult,
    SensorHealth,
    SensorNetwork,
    SensorObservation,
    ValidationReport,
    ValidityFlag,
    enu_to_wgs84,
    load_flow_field_npz,
    save_flow_field_npz,
    wgs84_to_enu,
)

__version__ = "0.5.0-prep"

__all__ = [
    "__version__",
    "api",
    "contracts",
    "exposure",
    "geometry",
    "osm_urban",
    "reference",
    "reconstruction",
    "sensors",
    "validation",
    "CoordinateFrame",
    "ExperimentProvenance",
    "FlowField",
    "ReconstructionResult",
    "SensorHealth",
    "SensorNetwork",
    "SensorObservation",
    "ValidationReport",
    "ValidityFlag",
    "enu_to_wgs84",
    "wgs84_to_enu",
    "save_flow_field_npz",
    "load_flow_field_npz",
]
