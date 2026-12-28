"""Independent diagnostic of confirmed requirement addresses; not a drawing parser."""
from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class Member:
    occurrence: str
    designation: str
    revision: str
    feature: str


@dataclass(frozen=True)
class Joint:
    assembly: str
    revision: str
    members: tuple[Member, Member]
    joint_kind: str = "dimension_defined"

    def key(self):
        return self.assembly, self.revision, self.joint_kind, tuple(sorted(self.members))


@dataclass(frozen=True)
class Requirement:
    joint: Joint
    stage: str
    target: tuple[Member, ...]
    field: str
    owner: tuple[str, str]  # document designation, revision
    value_um: tuple[int, ...]  # dimensional fields only in this diagnostic

    def key(self):
        return self.joint.key(), self.stage, tuple(sorted(self.target)), self.field


@dataclass(frozen=True)
class Row:
    requirement: Requirement
    role: str  # mandatory / reference / unknown
    confirmed: bool  # read and bound to the exact document and address


@dataclass(frozen=True)
class Operation:
    joint: Joint
    stage: str
    target: tuple[Member, ...]
    document: tuple[str, str]

    def key(self):
        return self.joint.key(), self.stage, tuple(sorted(self.target)), self.document


def valid_member(m):
    return isinstance(m, Member) and all(isinstance(s, str) and s and s == s.strip()
        for s in (m.occurrence, m.designation, m.revision, m.feature))


def valid_joint(j):
    return (isinstance(j, Joint) and all(isinstance(s, str) and s and s == s.strip()
        for s in (j.assembly, j.revision)) and isinstance(j.joint_kind, str) and j.joint_kind in {"dimension_defined", "pin_defined_taper"}
        and isinstance(j.members, tuple) and len(j.members) == 2
        and all(valid_member(m) for m in j.members)
        and j.members[0].occurrence != j.members[1].occurrence)


def valid_requirement(r, role="mandatory"):
    return (isinstance(r, Requirement) and valid_joint(r.joint)
        and r.stage in {"pilot_on_part", "finish_in_assembly", "fit_to_mate"}
        and isinstance(r.target, tuple) and len(r.target) in (1, 2) and all(valid_member(m) for m in r.target) and len(set(r.target)) == len(r.target)
        and set(r.target) <= set(r.joint.members) and r.field == "diameter_limits"
        and isinstance(r.owner, tuple) and len(r.owner) == 2 and all(isinstance(s, str) and s and s == s.strip() for s in r.owner)
        and isinstance(r.value_um, tuple) and len(r.value_um) in ({1, 2} if role in {"reference", "unknown"} else {2})
        and all(type(n) is int and n > 0 for n in r.value_um)
        and (len(r.value_um) == 1 or r.value_um[0] <= r.value_um[1]))


def valid_operation(o):
    return (isinstance(o, Operation) and valid_joint(o.joint)
        and o.stage in {"pilot_on_part", "finish_in_assembly", "fit_to_mate"}
        and isinstance(o.target, tuple) and len(o.target) in (1, 2) and all(valid_member(m) for m in o.target) and len(set(o.target)) == len(o.target)
        and set(o.target) <= set(o.joint.members) and isinstance(o.document, tuple) and len(o.document) == 2
        and all(isinstance(s, str) and s and s == s.strip() for s in o.document))


def diagnose(requirements, expected_operations, rows, operations, *, complete):
    """Use only explicitly declared, manually addressed, homogeneous dimension requirements.

    This is a conservative policy for this fixture: exactly one authoritative
    row per address. Unknown or absent evidence cannot be treated as acceptance.
    Other drawing rules, geometric correctness, workholding and release are separate.
    """
    def outcome(status, reason):
        return {"status": status, "reason": reason, "manufacturing_release_allowed": False}

    if complete is not True or not requirements or not expected_operations:
        return outcome("manual_review", "incomplete_contract_or_observation")
    if not all(valid_requirement(r) for r in requirements):
        return outcome("manual_review", "invalid_expected_requirement")
    if not all(valid_operation(o) for o in (*expected_operations, *operations)):
        return outcome("manual_review", "invalid_operation_address")
    if any(r.joint.joint_kind != "dimension_defined" for r in requirements):
        return outcome("manual_review", "unsupported_definition_mode")
    if any(not isinstance(row, Row) or row.role not in {"mandatory", "reference", "unknown"}
           or not valid_requirement(row.requirement, row.role) for row in rows):
        return outcome("manual_review", "malformed_observed_row")
    requested = {r.key(): r for r in requirements}
    if len(requested) != len(requirements):
        return outcome("manual_review", "duplicate_expected_address")
    declared = {r.joint.key() for r in requirements}
    for r in requirements:
        part_docs = {(m.designation, m.revision) for m in r.target}
        if r.stage == "pilot_on_part":
            good_scope = len(r.target) == 1 and r.owner in part_docs
        elif r.stage == "finish_in_assembly":
            good_scope = len(r.target) == 2 and r.owner == (r.joint.assembly, r.joint.revision)
        else:  # explicit fit-to-mate source; no generic ESKD rule inferred
            good_scope = len(r.target) == 2 and r.owner in part_docs
        if not good_scope:
            return outcome("manual_review", "inconsistent_expected_scope")
    map_operations = {Operation(r.joint, r.stage, r.target, r.owner).key() for r in requirements}
    expected_keys = [o.key() for o in expected_operations]
    if len(set(expected_keys)) != len(expected_keys) or set(expected_keys) != map_operations:
        return outcome("manual_review", "inconsistent_expected_operations")
    def family(j):
        return j.assembly, tuple(sorted((m.occurrence, m.designation, m.feature) for m in j.members))
    families = {family(r.joint) for r in requirements}
    if any(family(r.requirement.joint) in families and r.requirement.joint.key() not in declared for r in rows):
        return outcome("manual_review", "mixed_revision_or_definition_mode")
    if any(family(o.joint) in families and o.joint.key() not in declared for o in operations):
        return outcome("manual_review", "mixed_operation_revision_or_definition_mode")
    # Only supplied scope, no authority inferred from a similar hole or a second member.
    observed = [row for row in rows if row.requirement.joint.key() in declared]
    if any(row.confirmed is not True or row.role == "unknown" for row in observed):
        return outcome("manual_review", "unconfirmed_observed_row")
    if any(row.requirement.key() not in requested and row.role == "mandatory" for row in observed):
        return outcome("mismatch", "unexpected_mandatory_address")
    for key, req in requested.items():
        eligible = [row for row in observed if row.requirement.key() == key and row.role == "mandatory"]
        if len(eligible) != 1:
            return outcome("mismatch", "no_unique_mandatory_owner")
        actual = eligible[0].requirement
        if actual.owner != req.owner or actual.value_um != req.value_um:
            return outcome("mismatch", "conflicting_owner_or_value")
    actual_keys = [o.key() for o in operations if o.joint.key() in declared]
    # A recorded operation at a stale revision is not relevant proof; require the full exact set.
    if len(actual_keys) != len(set(actual_keys)) or set(actual_keys) != set(expected_keys):
        return outcome("mismatch", "operation_scope_or_stage")
    return outcome("address_contract_passed", "confirmed_unique_owners_and_operations")
