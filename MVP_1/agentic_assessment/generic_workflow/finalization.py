"""NCS-02 trace prefix, immutable records and governed finalization."""

from collections import Counter
from copy import deepcopy
from functools import lru_cache

from agentic_assessment.shared_kernel.findings import derive_findings
from agentic_assessment.shared_kernel.lifecycle import lifecycle_id_for
from agentic_assessment.shared_kernel.validation import require_contract

from .authority_intake import _is_digest, _is_id
from .canonicalization import PROFILE, WorkflowError, canonical_bytes, parse_json
from .records import companion_revision, projection_digest, raw_digest, verify_identities
from .validation import FINAL, TRACE, _normalized_record, validate_dependencies

_FRZ = "FINALIZATION_INPUT_FROZEN"
_ROW = frozenset({
    "record_type", "logical_record_id", "record_revision_id", "content_digest",
    "dependency_revision_ids", "supersedes_record_revision_id",
})
_SCOPE = {"assessment_id", "execution_revision_id", "approved_plan_revision_id"}
_V2_IDS = {
    "EVIDENCE_MANIFEST": "assessment_id",
    "EVIDENCE_MAPPING": "mapping_id",
    "EVIDENCE_LIFECYCLE_RECORD": "lifecycle_id",
    "EVIDENCE_ACCEPTANCE_RECORD": "acceptance_id",
    "REQUIREMENT_ASSESSMENT": "requirement_assessment_id",
    "FINDING": "finding_id",
    "EXECUTION_EVENT": "event_id",
}
_WC_IDS = {
    "PLAN_APPROVAL_BINDING": "assessment_id",
    "HUMAN_AUTHORIZATION_RECORD": "authorization_record_id",
    "APPLICABILITY_DECISION_RECORD": "decision_id",
    "AUTHORITY_SNAPSHOT": "authority_registry_id",
}
_EVENT_SUBJECTS = {
    "INTEGRITY_CHECKED": "EVIDENCE_LIFECYCLE_RECORD",
    "CONTENT_REVIEW_RECORDED": "EVIDENCE_LIFECYCLE_RECORD",
    "EVIDENCE_ACCEPTANCE_RECORDED": "EVIDENCE_ACCEPTANCE_RECORD",
    "REQUIREMENT_ASSESSED": "REQUIREMENT_ASSESSMENT",
    "FINDING_RECORDED": "FINDING",
}


def require(condition, code):
    if not condition:
        raise WorkflowError(code)


def closed(record, fields):
    require(type(record) is dict and record.keys() == fields, "invalid_closed_contract")


def framed_digest(domain, payload):
    return raw_digest(canonical_bytes({"profile": PROFILE, "domain": domain, "payload": payload}))


def prefix_digest(prefix):
    verify_identities(TRACE, prefix)
    entries = prefix["entries"]
    require(prefix["execution_state"] == "RUNNING" and entries, "invalid_trace_prefix")
    stages = [int(row["stage_id"][1:]) for row in entries]
    require(stages == sorted(stages) and set(stages) == set(range(1, 13)), "invalid_prefix_stages")
    terminal = entries[-1]
    require(
        (terminal["stage_id"], terminal["event_type"], terminal["status"], terminal["reason_code"])
        == ("S12", "STAGE_EXECUTION", "SUCCEEDED", _FRZ)
        and sum(row["reason_code"] == _FRZ for row in entries) == 1
        and _is_digest(terminal["result_digest"]), "invalid_prefix_boundary",
    )
    require(all(row["event_type"] not in {"FINALIZATION_EVALUATED", "OUTPUT_COMMITTED"} for row in entries)
            and all(row["record_type"] in (_V2_IDS.keys() | _WC_IDS.keys()) - {"EXECUTION_EVENT"}
                    for row in prefix["record_revisions"]), "downstream_prefix_evidence")
    projected = {key: value for key, value in prefix.items() if key != "trace_digest"}
    return framed_digest("WORKFLOW_TRACE_PREFIX",
                         _normalized_record(TRACE, projected, excluded=("trace_digest",)))


def validate_candidate_trace(prefix, candidate):
    verify_identities(TRACE, candidate)
    prefix_digest(prefix)
    names = set(prefix) - {"entries", "trace_digest", "execution_state"}
    require(all(candidate[key] == prefix[key] for key in names)
            and candidate["entries"][:len(prefix["entries"])] == prefix["entries"], "trace_prefix_substitution")
    downstream = candidate["entries"][len(prefix["entries"]):]
    require(candidate["execution_state"] == "COMPLETED" and
            [(e["stage_id"], e["event_type"], e["status"]) for e in downstream] == [
                ("S13", "FINALIZATION_EVALUATED", "SUCCEEDED"), ("S14", "STAGE_EXECUTION", "SUCCEEDED"),
            ], "invalid_candidate_trace_tail")


def _ids(items):
    require(type(items) is list and all(_is_id(x) for x in items), "invalid_revision_references")
    require(len(items) == len(set(items)), "duplicate_revision_reference")
    return sorted(items)


@lru_cache(maxsize=4096)
def _checked_frozen_bytes(kind, original_bytes):
    record = require_contract(kind.lower(), parse_json(original_bytes))
    return framed_digest("FROZEN_V2_RECORD_CONTENT", {"record_type": kind, "record": record})


def frozen_content(kind, record):
    require(type(kind) is str and kind in _V2_IDS, "invalid_frozen_record_type")
    return _checked_frozen_bytes(kind, canonical_bytes(record))


def _frozen_revision(kind, logical, digest, dependencies):
    return "REV-" + raw_digest(canonical_bytes({
        "profile": PROFILE, "domain": "WORKFLOW_RECORD_REVISION", "record_type": kind,
        "logical_id": logical, "content_digest": digest, "dependencies": _ids(dependencies),
    }))


def frozen_revision(kind, record, dependencies):
    digest = frozen_content(kind, record)
    return _frozen_revision(kind, record[_V2_IDS[kind]], digest, dependencies)


def _sort(row):
    return row["record_type"], row["logical_record_id"], row["record_revision_id"]


def _validate_row(row):
    closed(row, _ROW)
    kind, logical, rid = _sort(row)
    require(type(kind) is str and kind in _V2_IDS.keys() | _WC_IDS.keys()
            and _is_id(logical) and _is_id(rid) and _is_digest(row["content_digest"]), "invalid_inventory_identity")
    deps = _ids(row["dependency_revision_ids"])
    predecessor = row["supersedes_record_revision_id"]
    require(rid not in deps and (predecessor is None or _is_id(predecessor) and predecessor in deps),
            "invalid_record_predecessor")
    return {**row, "dependency_revision_ids": deps}


def record_set_digest(payload):
    closed(payload, _SCOPE | {"records"})
    require(all(_is_id(payload[key]) for key in _SCOPE) and type(payload["records"]) is list, "invalid_inventory")
    records = [_validate_row(row) for row in payload["records"]]
    require(all(row["record_type"] != "EXECUTION_EVENT" for row in records), "event_in_current_inventory")
    require(len({_sort(row)[:2] for row in records}) == len({row["record_revision_id"] for row in records})
            == len(records), "duplicate_current_record")
    return framed_digest("CURRENT_RECORD_SET", {**payload, "records": sorted(records, key=_sort)})


def _wc_dependencies(kind, record):
    keys = {
        "PLAN_APPROVAL_BINDING": ("plan_revision_id", "authorization_record_id"),
        "APPLICABILITY_DECISION_RECORD": ("decision_revision_id", "authorization_record_id"),
        "HUMAN_AUTHORIZATION_RECORD": ("subject_revision_id", "authority_snapshot_id", "supersedes_authorization_id"),
        "AUTHORITY_SNAPSHOT": ("supersedes_snapshot_id",),
    }[kind]
    return sorted({record[k] for k in keys if record[k] is not None})


@lru_cache(maxsize=4096)
def _checked_wc_bytes(kind, original_bytes):
    record = parse_json(original_bytes)
    verify_identities("workflow." + kind.lower(), record)
    return (record[_WC_IDS[kind]], companion_revision(kind, record),
            projection_digest("DP10", record, record_type=kind), tuple(_wc_dependencies(kind, record)))


class RecordGraph:
    """Capture verified runtime records, keeping predecessors and evidence separate from current heads."""

    def __init__(self, assessment, plan):
        self.assessment, self.plan = assessment, plan
        self.current, self.history, self.events, self.external = {}, {}, {}, {}

    def reference(self, identifier, kind, digest, operation=None):
        require(_is_id(identifier) and _is_id(kind) and _is_digest(digest), "invalid_external_evidence")
        row = {"reference_id": identifier, "kind": kind, "content_digest": digest,
               "verified_operation": deepcopy(operation)}
        require(self.external.setdefault(identifier, row) == row, "conflicting_external_evidence")

    def add_wc(self, kind, record, *, historic=False):
        logical, revision, digest, dependencies = _checked_wc_bytes(kind, canonical_bytes(record))
        row = dict(
            record_type=kind, logical_record_id=logical, record_revision_id=revision,
            content_digest=digest, dependency_revision_ids=list(dependencies), supersedes_record_revision_id=None,
        )
        return self._save(row, record, historic=historic)

    def add_v2(self, kind, record, dependencies=(), *, replace=False):
        key = kind, record[_V2_IDS[kind]]
        previous = self.current.get(key)
        require((previous is not None) == replace or kind == "EXECUTION_EVENT", "conflicting_record_revision")
        parent = previous["identity"]["record_revision_id"] if previous else None
        deps = sorted({self.plan, *dependencies} | ({parent} if parent else set()))
        digest = frozen_content(kind, record)
        rid = _frozen_revision(kind, key[1], digest, deps)
        row = dict(
            record_type=kind, logical_record_id=key[1], record_revision_id=rid,
            content_digest=digest, dependency_revision_ids=deps,
            supersedes_record_revision_id=parent,
        )
        if previous:
            self.history[parent] = previous
            del self.current[key]
        return self._save(row, record)

    def _save(self, row, record, *, historic=False):
        item = {"identity": row, "record": deepcopy(record)}
        kind, logical, rid = _sort(row)
        ledger, key = (self.history, rid) if historic else (
            (self.events, logical) if kind == "EXECUTION_EVENT" else (self.current, (kind, logical))
        )
        require(ledger.setdefault(key, item) == item, "conflicting_record_revision")
        return rid

    def rid(self, kind, logical):
        item = self.current.get((kind, logical))
        require(item is not None, "unresolved_record_dependency")
        return item["identity"]["record_revision_id"]

    def rows(self):
        return sorted((deepcopy(item["identity"]) for item in self.current.values()), key=_sort)

    def document(self, execution_revision_id):
        return deepcopy(dict(
            schema_version="1.0.0", assessment_id=self.assessment, execution_revision_id=execution_revision_id,
            approved_plan_revision_id=self.plan,
            records=sorted(self.current.values(), key=lambda item: _sort(item["identity"])),
            predecessors=sorted(self.history.values(), key=lambda item: _sort(item["identity"])),
            event_revisions=list(self.events.values()),
            external_dependencies=sorted(self.external.values(), key=lambda row: row["reference_id"]),
        ))


def _validate_item(item, plan):
    closed(item, {"identity", "record"})
    row = _validate_row(item["identity"])
    kind, logical, rid = _sort(row)
    record = item["record"]
    require(type(record) is dict, "invalid_record_source")
    require(row == item["identity"], "noncanonical_dependency_order")
    deps = row["dependency_revision_ids"]
    if kind in _WC_IDS:
        expected = _checked_wc_bytes(kind, canonical_bytes(record))
        require((logical, rid, row["content_digest"], tuple(deps)) == expected
                and row["supersedes_record_revision_id"] is None, "invalid_wc_record_identity")
    else:
        digest = frozen_content(kind, record)
        require(plan in deps and rid == _frozen_revision(kind, logical, digest, deps)
                and logical == record[_V2_IDS[kind]] and row["content_digest"] == digest,
                "invalid_frozen_record_identity")
    return row


def _verify_lineage(current, history):
    nodes = {row["record_revision_id"]: row for row in current + history}
    children = {}
    for row in nodes.values():
        predecessor = row["supersedes_record_revision_id"]
        if predecessor is not None:
            require(predecessor in nodes and _sort(nodes[predecessor])[:2] == _sort(row)[:2]
                    and predecessor not in children, "invalid_companion_lineage")
            children[predecessor] = row
    require(all(row["record_revision_id"] not in children for row in current), "stale_current_head")
    require(all(row["record_revision_id"] in children or row["record_type"] in _WC_IDS for row in history),
            "orphan_historical_record")


def _verify_membership(document):
    """Determine direct frozen dependencies from the retained records and authorizations."""
    plan = document["approved_plan_revision_id"]
    current = {(item["identity"]["record_type"], item["identity"]["logical_record_id"]): item
               for item in document["records"]}
    all_items = document["records"] + document["predecessors"]
    by_revision = {item["identity"]["record_revision_id"]: item for item in all_items}

    def of(kind):
        return [item for (label, _),item in current.items() if label == kind]

    def rid(item):
        return item["identity"]["record_revision_id"]

    def proof(action, subject_type, subject_id, actor=None):
        matches = [item for item in of("HUMAN_AUTHORIZATION_RECORD")
                   if (item["record"]["action"], item["record"]["subject_type"], item["record"]["subject_id"])
                   == (action, subject_type, subject_id)
                   and item["record"]["decision"] == "APPROVED"
                   and (actor is None or any(row["principal_id"] == actor for row in item["record"]["approvals"]))]
        require(len(matches) == 1, "missing_or_ambiguous_record_authorization")
        return rid(matches[0])

    def referenced(kind, identifier):
        item = current.get((kind, identifier))
        require(item is not None, "missing_current_dependency")
        return rid(item)

    mappings = {item["record"]["mapping_id"]: item for item in of("EVIDENCE_MAPPING")}
    lifecycles = {lifecycle_id_for(assessment_id=row["assessment_id"], mapping_id=row["mapping_id"],
                                   evidence_id=row["evidence_id"]): key
                  for key,item in mappings.items() for row in (item["record"],)}
    applicability = {item["record"]["question_id"]: item for item in of("APPLICABILITY_DECISION_RECORD")}
    acceptances = {item["record"]["mapping_id"]: item for item in of("EVIDENCE_ACCEPTANCE_RECORD")}
    require(len(acceptances) == len(of("EVIDENCE_ACCEPTANCE_RECORD")), "multiple_current_acceptances")
    for item in all_items + document["event_revisions"]:
        identity, row = item["identity"], item["record"]
        kind = identity["record_type"]
        if kind not in _V2_IDS:
            continue
        require(row["assessment_id"] == document["assessment_id"], "frozen_assessment_mismatch")
        expected = {plan}
        predecessor = identity["supersedes_record_revision_id"]
        previous = by_revision.get(predecessor)
        if predecessor is not None:
            expected.add(predecessor)
        if kind == "EVIDENCE_MAPPING":
            decision = applicability.get(row["question_id"])
            if decision:
                expected.add(rid(decision))
        elif kind == "EVIDENCE_LIFECYCLE_RECORD":
            key = lifecycles.get(row["lifecycle_id"])
            require(key is not None, "unbound_evidence_lifecycle")
            if row["state"] == "CONTENT_REVIEWED":
                require(previous is not None and previous["record"]["state"] == "INTEGRITY_VERIFIED",
                        "invalid_content_review_predecessor")
                expected.add(proof("RECORD_EVIDENCE_CONTENT_REVIEW", "EVIDENCE_CONTENT_REVIEW", key, row["recorded_by"]))
            elif row["state"] in {"ACCEPTED", "REJECTED"}:
                require(previous is not None and previous["record"]["state"] == "CONTENT_REVIEWED"
                        and key in acceptances and acceptances[key]["record"]["decision"] == row["state"],
                        "invalid_evidence_terminal_predecessor")
                expected.add(rid(acceptances[key]))
            else:
                require(previous is None, "unexpected_integrity_predecessor")
                expected.update([rid(mappings[key]), referenced("EVIDENCE_MANIFEST", row["assessment_id"])])
        elif kind == "EVIDENCE_ACCEPTANCE_RECORD":
            expected.add(referenced("EVIDENCE_MAPPING", row["mapping_id"]))
            expected.add(proof("APPROVE_EVIDENCE_DECISION", "EVIDENCE_ACCEPTANCE", row["mapping_id"], row["reviewer_id"]))
            matches = [rid(prior) for prior in all_items
                       if prior["identity"]["record_type"] == "EVIDENCE_LIFECYCLE_RECORD"
                       and prior["record"]["lifecycle_id"] == row["lifecycle_id"]
                       and prior["record"]["state"] == "CONTENT_REVIEWED"]
            require(len(matches) == 1, "invalid_acceptance_review")
            expected.add(matches[0])
        elif kind == "REQUIREMENT_ASSESSMENT":
            for key,mapping in mappings.items():
                if (mapping["record"]["question_id"], mapping["record"]["requirement_ref"]) != (
                    row["question_id"], row["requirement_ref"],
                ):
                    continue
                expected.add(rid(mapping))
                revisions = [item for item in of("EVIDENCE_LIFECYCLE_RECORD")
                             if lifecycles.get(item["record"]["lifecycle_id"]) == key]
                expected.update(rid(item) for item in revisions)
                if key in acceptances:
                    expected.add(rid(acceptances[key]))
            if row["question_id"] in applicability:
                expected.add(rid(applicability[row["question_id"]]))
        elif kind == "FINDING":
            expected.add(referenced("REQUIREMENT_ASSESSMENT", row["requirement_assessment_id"]))
            if row["disposition"] != "PENDING":
                action = {"ACCEPTED": "ACCEPT_ASSESSMENT_FINDING", "MODIFIED": "MODIFY_ASSESSMENT_FINDING",
                          "REJECTED": "REJECT_ASSESSMENT_FINDING"}[row["disposition"]]
                require(previous is not None and previous["record"]["disposition"] == "PENDING",
                        "invalid_finding_predecessor")
                expected.add(proof(action, "FINDING_DISPOSITION", row["finding_id"], row["reviewer_id"]))
        elif kind == "EXECUTION_EVENT":
            target = _EVENT_SUBJECTS.get(row["event_type"])
            if target:
                links = [ref for ref in identity["dependency_revision_ids"] if ref != plan]
                require(len(links) == 1 and links[0] in by_revision
                        and (by_revision[links[0]]["identity"]["record_type"],
                             by_revision[links[0]]["identity"]["logical_record_id"]) == (target, row.get("subject_id")),
                        "invalid_frozen_event_subject")
                expected.add(links[0])
        require(sorted(expected) == identity["dependency_revision_ids"], "invalid_direct_dependency_membership")


def validate_records(document, prefix, execution_events):
    """Reconcile complete stored WC/v2 bytes, current heads, references and the event stream."""
    closed(document, _SCOPE | {"schema_version", "records", "predecessors", "event_revisions", "external_dependencies"})
    require(document["schema_version"] == "1.0.0" and
            all(document[key] == prefix[key] for key in _SCOPE), "record_set_scope_mismatch")
    plan = document["approved_plan_revision_id"]
    collections = ("records", "predecessors", "event_revisions", "external_dependencies")
    require(all(type(document[key]) is list for key in collections), "invalid_record_collections")
    current, history, events = ([_validate_item(item, plan) for item in document[key]] for key in collections[:3])
    require(current == sorted(current, key=_sort) and history == sorted(history, key=_sort),
            "noncanonical_inventory_order")
    require(prefix["record_revisions"] == current, "prefix_record_inventory_mismatch")
    rows = current + history + events
    identifiers = {row["record_revision_id"] for row in rows}
    require(len(identifiers) == len(rows), "duplicate_graph_node")
    _verify_lineage(current, history)
    aliases = set()
    for item, row in zip(document["records"] + document["predecessors"], current + history):
        key = {"HUMAN_AUTHORIZATION_RECORD": "authorization_record_id", "AUTHORITY_SNAPSHOT": "authority_snapshot_id",
               "APPLICABILITY_DECISION_RECORD": "decision_revision_id",
               "PLAN_APPROVAL_BINDING": "plan_revision_id"}.get(row["record_type"])
        if key:
            aliases.add(item["record"][key])
    refs = set()
    for item in document["external_dependencies"]:
        closed(item, {"reference_id", "kind", "content_digest", "verified_operation"})
        identifier = item["reference_id"]
        require(_is_id(identifier) and _is_id(item["kind"]) and _is_digest(item["content_digest"])
                and identifier not in refs, "invalid_external_reference")
        operation = item["verified_operation"]
        if operation is not None:
            closed(operation, {"action", "assessment_id", "plan_revision_id", "target_id", "outcome",
                               "actor", "at", "rationale", "basis_refs", "payload", "replacement"})
            proof = [value["record"] for value in document["records"]
                     if value["identity"]["record_type"] == "HUMAN_AUTHORIZATION_RECORD"
                     and value["record"]["subject_revision_id"] == identifier]
            require(len(proof) == 1 and operation["assessment_id"] == document["assessment_id"]
                    and operation["plan_revision_id"] == plan
                    and (operation["action"], operation["assessment_id"], operation["target_id"], item["content_digest"])
                    == (proof[0]["action"], proof[0]["assessment_id"], proof[0]["subject_id"], proof[0]["subject_digest"]),
                    "unbound_operation_evidence")
        refs.add(identifier)
    require(all(dep in identifiers | aliases | refs for row in rows for dep in row["dependency_revision_ids"]),
            "unresolved_revision_reference")
    validate_dependencies({row["record_revision_id"]: row["dependency_revision_ids"] for row in rows})
    _verify_membership(document)
    require(type(execution_events) is list and
            execution_events == [item["record"] for item in document["event_revisions"]]
            and all(row["record_type"] == "EXECUTION_EVENT" for row in events)
            and [e["sequence"] for e in execution_events] == list(range(1, len(events) + 1)),
            "frozen_event_stream_mismatch")
    links = [row for row in prefix["entries"] if row["v2_event_id"] is not None]
    require([(row["v2_event_id"], row["result_digest"]) for row in links] ==
            [(row["logical_record_id"], row["content_digest"]) for row in events], "unbound_frozen_event")
    return record_set_digest({**{key: document[key] for key in _SCOPE}, "records": current})


def evaluate_finalization(run, prefix, inventory, events, destination, destination_ready):
    """Compute each gate from independently checked scope and records captured by the workflow."""
    from .provider import build_mappings

    graph = run.graph
    plan = run.req.plan
    question_ids = set(run.questions)
    atomic = run.atomic
    findings = run.findings
    plan_refs = [graph.rid("PLAN_APPROVAL_BINDING", plan["assessment_id"])]
    plan_authorization = graph.current.get(("HUMAN_AUTHORIZATION_RECORD", plan["authorization_record_id"]))
    atomic_refs = [graph.rid("REQUIREMENT_ASSESSMENT", row["requirement_assessment_id"]) for row in atomic.values()]
    conditional = [key for key, question in run.questions.items() if question.condition_id is not None]
    approved_app = [run.applicability[key].decision for key in conditional if run.applicability[key].decision]
    app_refs = [graph.rid("APPLICABILITY_DECISION_RECORD", item["decision_id"]) for item in approved_app]
    auth_refs = lambda cases: [graph.rid("HUMAN_AUTHORIZATION_RECORD", item) for item in cases]
    coverage = bool(question_ids) and plan["mandatory_coverage_digest"] == run.spec.coverage_digest
    all_atomic = (set(atomic) == question_ids
                  and len({row["requirement_assessment_id"] for row in atomic.values()}) == len(atomic)
                  and all((row["question_id"], row["assessment_id"], row["requirement_ref"]) ==
                          (key, plan["assessment_id"], run.questions[key].requirement_ref) for key,row in atomic.items()))
    app_valid = len(approved_app) == len(conditional) and all(
        row["decision"] in {"APPLICABLE", "NOT_APPLICABLE"} for row in approved_app
    )
    mappings = {
        item["mapping_id"]: item for key, question in run.questions.items()
        for item in build_mappings(plan["assessment_id"], question, run.now, active=run.applicability[key].active)
    }
    mapping_refs = [graph.rid("EVIDENCE_MAPPING", key) for key in run.mappings]
    accepted = {row["acceptance_id"]: (key, row) for key,row in run.acceptance.items()}
    credits = [(qid, identifier) for qid,row in atomic.items() for identifier in row["accepted_evidence_acceptance_ids"]]
    provenance, credit_refs = True, []
    for qid, identifier in credits:
        if identifier not in accepted:
            provenance = False
            continue
        key,row = accepted[identifier]
        review = run.review_subjects.get(key)
        decision = run.req.acceptances.get(key)
        lifecycle = run.lifecycle.get(key)
        if (row["decision"] != "ACCEPTED" or row["question_id"] != qid or key not in mappings
                or mappings[key]["mapping_status"] != "IN_SCOPE" or review is None or decision is None
                or lifecycle is None or lifecycle["state"] != "ACCEPTED" or "sha256" not in lifecycle
                or row["lifecycle_id"] != lifecycle["lifecycle_id"] or row["reviewer_id"] != decision.actor):
            provenance = False
            continue
        credit_refs.extend([graph.rid("EVIDENCE_LIFECYCLE_RECORD", lifecycle["lifecycle_id"]),
                            graph.rid("EVIDENCE_ACCEPTANCE_RECORD", identifier)])
        credit_refs.extend(auth_refs([review[0].authorization_id, decision.authorization_id]))
    counts = Counter(row["outcome"] for row in atomic.values())
    unresolved = counts["UNRESOLVED"] + len(question_ids - atomic.keys())
    applicable = sum(answer.active for answer in run.applicability.values())
    expected = {row.finding_id: row.to_contract() for row in derive_findings(list(atomic.values()))}
    finding_refs = [graph.rid("FINDING", key) for key in findings]
    inventory_exact = set(expected) == set(findings)
    for key, row in expected.items():
        retained = graph.current.get(("FINDING", key))
        if retained is None:
            inventory_exact = False
        else:
            previous = retained["identity"]["supersedes_record_revision_id"]
            origin = graph.history.get(previous, retained)
            inventory_exact &= origin["record"] == row
    disposed = {key for key, row in findings.items() if key in run.req.dispositions
                and row["status"] == "RESOLVED" and row["disposition"] != "PENDING"}
    authority = [item for (kind, _), item in graph.current.items() if kind == "AUTHORITY_SNAPSHOT"]
    graph_ok, inventory_digest = False, None
    try:
        inventory_digest = validate_records(inventory, prefix, events)
        graph_ok = True
    except (WorkflowError, ValueError):
        pass
    prefix_ok, trace_digest = False, None
    try:
        trace_digest = prefix_digest(prefix)
        prefix_ok = prefix["record_revisions"] == graph.rows()
    except WorkflowError:
        pass
    governance_ok = (run.engine._gateway.policy_identity == ("S56", prefix["governance_snapshot_digest"])
                     and len(authority) == 1 and authority[0]["record"]["authority_snapshot_id"]
                     == prefix["authority_snapshot_id"])
    gates = [
        (governance_ok, plan_refs + [item["identity"]["record_revision_id"] for item in authority], "governance_unverified"),
        (plan_authorization is not None and (plan_authorization["record"]["action"],
           plan_authorization["record"]["subject_revision_id"], plan_authorization["record"]["subject_digest"])
         == ("APPROVE_ASSESSMENT_PLAN", plan["plan_revision_id"], plan["plan_digest"]),
         plan_refs + (auth_refs([plan["authorization_record_id"]]) if plan_authorization else []), "plan_unapproved"),
        (coverage, plan_refs, "mandatory_coverage_mismatch"),
        (all_atomic, atomic_refs, "atomic_inventory_mismatch"),
        (app_valid, plan_refs + app_refs + auth_refs([row["authorization_record_id"] for row in approved_app]), "invalid_applicability"),
        (mappings == run.mappings, plan_refs + mapping_refs + app_refs, "mapping_inventory_mismatch"),
        (provenance, credit_refs or atomic_refs, "evidence_provenance_unverified"),
        (all_atomic and not unresolved, plan_refs + atomic_refs, "unresolved_mandatory_questions"),
        (applicable > 0, plan_refs + [graph.rid("REQUIREMENT_ASSESSMENT", row["requirement_assessment_id"])
                                      for key,row in atomic.items() if run.applicability[key].active], "no_applicable_questions"),
        (inventory_exact, atomic_refs + finding_refs, "finding_inventory_mismatch"),
        (disposed == set(expected), (finding_refs + auth_refs([run.req.dispositions[key].authorization_id
                                                                for key in sorted(disposed)])) or atomic_refs,
         "finding_dispositions_missing"),
        (graph_ok, [row["record_revision_id"] for row in graph.rows()], "revision_graph_unverified"),
        (prefix_ok, [row["record_revision_id"] for row in graph.rows()], "trace_prefix_unverified"),
        (destination_ready and destination is not None, [destination] if destination else [], "destination_unverified"),
    ]
    results = [
        dict(gate_id=f"FG{number:02}", status="PASS" if passed else "FAIL",
             reason_code=None if passed else reason, basis_revision_ids=sorted(set(basis)) if passed else [])
        for number,(passed,basis,reason) in enumerate(gates,1)
    ]
    # Invalid digest inputs cannot be represented by a candidate WC05 record.
    if trace_digest is None or inventory_digest is None:
        return None, results
    eligible = all(gate["status"] == "PASS" for gate in results)
    result = dict(
        schema_version="1.0.0", finalization_record_id=run.engine.finalization_record_id,
        assessment_id=plan["assessment_id"], execution_revision_id=prefix["execution_revision_id"],
        approved_plan_revision_id=plan["plan_revision_id"], record_set_digest=inventory_digest,
        trace_prefix_digest=trace_digest, mandatory_question_count=len(question_ids), assessed_question_count=len(atomic),
        applicable_question_count=applicable, not_applicable_question_count=counts["NOT_APPLICABLE"],
        unresolved_question_count=unresolved, unsupported_question_count=counts["UNSUPPORTED"],
        required_finding_count=len(expected), disposed_finding_count=len(disposed & expected.keys()),
        gate_results=results, eligibility="ELIGIBLE" if eligible else "NOT_ELIGIBLE", evaluated_at=run.now,
    )
    verify_identities(FINAL, result)
    return result, results
