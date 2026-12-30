"""Authoritative ordered integral definitions for the registered three-loop bases.

A Kira integral key is meaningful only together with its family definition.
Raw topology order is not the registered coordinate system. The pinned data
binds the unchanged master catalogue and the precise ordered propagators.
"""
from dataclasses import replace
from pathlib import Path
import hashlib
import json

from three_loop import master_basis_correction_policy as policy
from three_loop import master_basis_api as api

ROOT = Path(__file__).resolve().parents[1]
DEFINITIONS_REL = Path("data/three_loop_master_basis_definitions.json")
DEFINITIONS_SHA = "44856f998e182076dad37e23354c616f2e324afab1d6e2db85622889b364c640"


def load_definitions(root=ROOT):
    """Validate the immutable definition file, catalogue binding and kinematics."""
    path = Path(root) / DEFINITIONS_REL
    policy.require(policy.sha(path) == DEFINITIONS_SHA, "Registered definitions file hash mismatch")
    data = policy.read(path)
    catalogue = policy.load_catalogue(root)
    policy.require(data["schema_version"] == 1
                   and data["status"] == "REGISTERED_OPERATIONAL_INTEGRAL_DEFINITIONS"
                   and data["catalogue_sha256"] == policy.CATALOG_SHA
                   and data["loop_momenta"] == ["k", "l", "r"]
                   and data["inverse_propagator_convention"] == "Q^2-m^2"
                   and data["kinematics_yaml"] == api.render_kinematics_yaml(),
                   "Registered definition convention mismatch")
    rows = data["families"]
    policy.require(set(rows) == set(catalogue), "Registered definition scope mismatch")
    for f, r in rows.items():
        c = catalogue[f]
        props = tuple(api.PropagatorSpec(**p) for p in r["propagators"])
        n = r["physical_count"]
        policy.require(r["basis_id"] == c["basis_id"]
                       and r["normalized_set_sha256"] == c["normalized_set_sha256"]
                       and len(props) == len(set(props)) == 12
                       and all(p.mass in ("0", "m2") for p in props)
                       and 0 < n <= 12 and r["top_sector"] == (1 << n) - 1,
                       f + ": definition identity mismatch")
    return data


def ordered_propagators(row):
    return tuple(api.PropagatorSpec(**p) for p in row["propagators"])


def fingerprint(family_id, data):
    """Fingerprint the exact integral convention and catalogue-bound family."""
    payload = {k: v for k, v in data.items() if k != "families"}
    payload["family_id"] = family_id
    payload["definition"] = data["families"][family_id]
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"))
                          .encode("utf-8")).hexdigest()


def permutation(source, destination, n):
    """Return destination-position -> source-position, zero based.

    Only an exact bijection of (momentum,mass) pairs preserving the physical/
    auxiliary partition is accepted. No guessed momentum/sign/ISP transforms.
    """
    source, destination = tuple(source), tuple(destination)
    policy.require(len(source) == len(destination) == len(set(source)) == len(set(destination)) == 12
                   and set(source[:n]) == set(destination[:n])
                   and set(source[n:]) == set(destination[n:]),
                   "Not a pure registered propagator permutation")
    return tuple(source.index(p) for p in destination)


def bind_topology_spec(spec, data):
    """Construct the registered FamilySpec from a topology-derived FamilySpec."""
    r = data["families"][spec.family_id]
    props = ordered_propagators(r)
    n = r["physical_count"]
    policy.require(spec.master_basis_id == r["basis_id"]
                   and spec.unique_physical_count == n
                   and spec.top_sector == r["top_sector"],
                   spec.family_id + ": topology/registered basis mismatch")
    order = permutation(spec.propagators, props, n)
    inverse = {source + 1: dest + 1 for dest, source in enumerate(order)}
    # raw_to_unique maps original physical lines to the *registered* slots.
    bound = replace(spec, propagators=props,
                    raw_to_unique=tuple(inverse[i] for i in spec.raw_to_unique),
                    auxiliary_names=tuple(spec.auxiliary_names[i-n] for i in order[n:]))
    validate_spec(bound, data)
    return bound


def validate_spec(spec, data=None):
    """Fail closed unless a solver spec uses the registered coordinates."""
    data = load_definitions() if data is None else data
    r = data["families"][spec.family_id]
    policy.require(spec.master_basis_id == r["basis_id"]
                   and spec.unique_physical_count == r["physical_count"]
                   and spec.top_sector == r["top_sector"]
                   and spec.propagators == ordered_propagators(r),
                   spec.family_id + ": incompatible registered integral definition")
    pin = r["source_config_sha256"]
    if pin:
        actual = hashlib.sha256(api.render_integralfamilies_yaml(spec).encode("utf-8")).hexdigest()
        policy.require(actual == pin, spec.family_id + ": registered configuration hash mismatch")
    return fingerprint(spec.family_id, data)


def validate_project(root, spec, data=None):
    """Validate an existing Kira project's coordinate system, read-only.

    The selected top-level sectors may differ; integral identity is determined
    by the exact ordered propagators, loop momenta and kinematics.
    """
    import yaml
    data = load_definitions() if data is None else data
    result = validate_spec(spec, data)
    config = Path(root) / "config"
    family_yaml = yaml.safe_load((config / "integralfamilies.yaml").read_text(encoding="utf-8"))
    rows = [r for r in family_yaml["integralfamilies"] if r["name"] == spec.family_id]
    policy.require(len(rows) == 1, spec.family_id + ": project family mismatch")
    row = rows[0]
    actual = tuple(api.PropagatorSpec(str(momentum), str(mass)) for momentum, mass in row["propagators"])
    policy.require(actual == spec.propagators and row["loop_momenta"] == data["loop_momenta"],
                   spec.family_id + ": project ordered propagators differ")
    actual_kin = yaml.safe_load((config / "kinematics.yaml").read_text(encoding="utf-8"))
    policy.require(actual_kin == yaml.safe_load(data["kinematics_yaml"]),
                   spec.family_id + ": project kinematics differ")
    return result


def convert_integral(key, source, destination):
    """Explicit coordinate conversion between two same-family FamilySpecs.

    Both definitions must be permutations of the registered definition.
    The caller must also use the same kinematic and momentum conventions;
    this function does not perform general momentum routing transformations.
    """
    data = load_definitions()
    f, indices = api.parse_integral(key)
    r = data["families"][f]
    n = r["physical_count"]
    policy.require(len(indices) == 12 and source.family_id == destination.family_id == f
                   and source.master_basis_id == destination.master_basis_id == r["basis_id"]
                   and source.unique_physical_count == destination.unique_physical_count == n
                   and source.top_sector == destination.top_sector == r["top_sector"],
                   "Integral conversion scope mismatch")
    registered = ordered_propagators(r)
    permutation(registered, source.propagators, n)
    permutation(registered, destination.propagators, n)
    order = permutation(source.propagators, destination.propagators, n)
    return f + "[" + ",".join(str(indices[i]) for i in order) + "]"
