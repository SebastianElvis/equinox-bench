from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = (
    ROOT
    / "registry/declared-surface-gold-probe-smallest10.json"
)
EXPECTED = [
    "reusable-thread-barrier-core",
    "ewd426-self-stabilizing-token-ring",
    "synchronous-termination-abstraction",
    "kayadb-wal-crash-recovery",
    "split-waitset-blocking-queue",
    "btree-key-value-store-core",
    "auxiliary-variable-lock",
    "asyncio-lock-cancel-holder-bug",
    "spanning-tree-all-topologies",
    "chameneos-concurrency-game",
]


def probe_module():
    spec = importlib.util.spec_from_file_location("declared_surface_probe", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_root_operator_parser_accepts_underscore_parameters() -> None:
    definitions = probe_module()._root_operator_definitions(
        """---- MODULE Sample ----
AreNeutralOrMarked(slots, _rho, _theta) == TRUE
====
"""
    )

    assert definitions["AreNeutralOrMarked"] == [
        {
            "line": 2,
            "text": "AreNeutralOrMarked(slots, _rho, _theta) == TRUE",
            "arity": 3,
        }
    ]


def test_root_operator_parser_accepts_infix_operator_formal() -> None:
    module = probe_module()
    source = r"""---- MODULE Sample ----
OpToRel(_\prec_, S) == {pair \in S \X S : pair[1] \prec pair[2]}
Init == TRUE
====
"""

    definitions = module._root_operator_definitions(source)

    assert definitions["OpToRel"] == [
        {
            "line": 2,
            "text": (
                r"OpToRel(_\prec_, S) == "
                r"{pair \in S \X S : pair[1] \prec pair[2]}"
            ),
            "arity": 2,
        }
    ]
    assert definitions["Init"] == [
        {"line": 3, "text": "Init == TRUE", "arity": 0}
    ]


def test_infix_formal_is_not_copied_as_identifier_only_scope_helper() -> None:
    module = probe_module()
    source = r"""---- MODULE Sample ----
OpToRel(_\prec_, S) == {pair \in S \X S : pair[1] \prec pair[2]}
====
"""

    with pytest.raises(
        ValueError, match="unsupported parameterized operator formals: OpToRel"
    ):
        module._root_parameterized_operator_expression(source, "OpToRel", 2)


def test_root_operator_parser_rejects_malformed_infix_formal() -> None:
    module = probe_module()
    source = r"""---- MODULE Sample ----
OpToRel(_\prec, S) == TRUE
====
"""

    with pytest.raises(
        ValueError, match="unsupported parameterized root operator definition"
    ):
        module._root_operator_definitions(source)


@pytest.mark.parametrize("expression", ['"none"', "-1", "<<1, \"v\">>"])
def test_finite_expression_accepts_scalar_and_tuple_literals(
    expression: str,
) -> None:
    assert probe_module()._toolbox_finite_expression(expression) is True


def test_frozen_report_selection_is_unique_and_ordered() -> None:
    module = probe_module()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    module.validate_report(report)
    tasks = report["tasks"]

    assert [task["task_id"] for task in tasks] == EXPECTED
    assert [(task["source_bytes"], task["task_id"]) for task in tasks] == (
        sorted((task["source_bytes"], task["task_id"]) for task in tasks)
    )


def test_report_validation_accepts_an_explicit_final_partial_batch() -> None:
    module = probe_module()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    report["tasks"] = report["tasks"][:7]
    report["selection"]["count"] = 7
    report["summary"]["tasks"] = 7
    report["summary"]["by_classification"] = {"pass": 7}

    module.validate_report(report)


def test_report_validation_rejects_task_count_drift() -> None:
    module = probe_module()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    report["selection"]["count"] = 7

    with pytest.raises(ValueError, match="task count must match"):
        module.validate_report(report)


def test_frozen_probe_inputs_support_an_exact_ordered_subset() -> None:
    module = probe_module()
    selected = module.frozen_probe_inputs(
        REPORT,
        [EXPECTED[1], EXPECTED[4], EXPECTED[8]],
    )

    assert [item["task_id"] for item in selected] == [
        EXPECTED[1],
        EXPECTED[4],
        EXPECTED[8],
    ]
    with pytest.raises(ValueError, match="absent from input"):
        module.frozen_probe_inputs(REPORT, ["not-a-task"])


def test_report_validation_rejects_frozen_input_hash_drift() -> None:
    module = probe_module()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    report["selection"]["frozen_input"] = REPORT.relative_to(ROOT).as_posix()
    report["selection"]["frozen_input_sha256"] = "0" * 64

    with pytest.raises(ValueError, match="frozen input path/hash metadata drift"):
        module.validate_report(report)


def test_current_selector_advances_past_promoted_frozen_batch() -> None:
    module = probe_module()
    probes, _ = module.select_probes()

    assert set(EXPECTED).isdisjoint(probe["task_id"] for probe in probes)
    assert all(
        not (
            ROOT
            / probe["package_path"]
            / "semantic-contract.yaml"
        ).exists()
        for probe in probes
    )
    assert [(probe["source_bytes"], probe["task_id"]) for probe in probes] == (
        sorted((probe["source_bytes"], probe["task_id"]) for probe in probes)
    )


def test_selector_supports_an_exact_audited_task_subset() -> None:
    module = probe_module()
    requested = {
        "asynchronous-byzantine-agreement",
        "asynchronous-termination-abstraction",
    }
    probes, _ = module.select_probes(
        count=2,
        include_task_ids=requested,
    )

    assert {probe["task_id"] for probe in probes} == requested
    assert [(probe["source_bytes"], probe["task_id"]) for probe in probes] == (
        sorted((probe["source_bytes"], probe["task_id"]) for probe in probes)
    )


def test_selector_rejects_an_ineligible_explicit_task() -> None:
    module = probe_module()
    probes, _ = module.select_probes(
        count=1,
        include_task_ids={"auxiliary-variable-lock"},
    )

    assert probes == []


def test_explicit_selector_excludes_a_promoted_configured_wrapper() -> None:
    module = probe_module()
    probes, _ = module.select_probes(
        count=1,
        include_task_ids={"phantom-read-copy-update-memory-safety"},
        configured_spec_alias_preflight=True,
    )

    assert probes == []


def test_candidate_generation_is_a_reversible_header_only_rename() -> None:
    module = probe_module()
    report = json.loads(REPORT.read_text(encoding="utf-8"))

    for probe in report["tasks"]:
        source = (ROOT / probe["source_path"]).read_bytes()
        candidate, evidence = module.verified_header_rename(
            source, probe["module_name"]
        )
        assert evidence["reversible_header_only"] is True
        assert evidence["source_sha256"] == module.sha256(source)
        assert candidate != source
        assert len(candidate) - len(source) == len("Solution") - len(
            probe["module_name"]
        )


def test_numeric_prefix_module_header_is_exactly_supported() -> None:
    module = probe_module()
    source = b"---- MODULE 2PCwithBTM ----\nInit == TRUE\nNext == FALSE\n====\n"

    candidate, evidence = module.verified_header_rename(source, "2PCwithBTM")

    assert candidate == b"---- MODULE Solution ----\nInit == TRUE\nNext == FALSE\n====\n"
    assert evidence["reversible_header_only"] is True
    assert module._outer_module_text(source.decode()) == source.decode()


def test_finite_configs_retain_only_imported_constant_blocks() -> None:
    module = probe_module()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    directive = re.compile(
        r"(?m)^(SPECIFICATION|INIT|NEXT|INVARIANTS?|PROPERT(?:Y|IES)|"
        r"CONSTRAINTS?|CHECK_DEADLOCK|SYMMETRY|ALIAS|VIEW)\b"
    )

    for probe in report["tasks"]:
        config = (
            ROOT / probe["package_path"] / probe["config_local_path"]
        ).read_text(encoding="utf-8")
        constants = module.constants_only(config)
        assert directive.search(constants) is None


def test_probe_report_is_diagnostic_and_matches_current_selection() -> None:
    module = probe_module()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    module.validate_report(report)

    assert report["diagnostic_only"] is True
    assert report["official_pass"] is None
    assert report["execution"]["sequential"] is True
    assert report["execution"]["network"] == "none"
    assert report["execution"]["timeout_seconds_per_direction"] == 60
    assert report["summary"] == {
        "tasks": 10,
        "by_classification": {"infrastructure_error": 1, "pass": 9},
    }
    assert [task["task_id"] for task in report["tasks"]] == EXPECTED
    assert all(task["official_pass"] is None for task in report["tasks"])

    chameneos = report["tasks"][-1]
    assert chameneos["classification"] == "infrastructure_error"
    assert all(
        "unbounded CHOOSE"
        in direction["diagnostic"]["tlc_stdout_tail"]
        for direction in chameneos["directions"].values()
    )


def test_default_report_rejects_unrequested_override_evidence() -> None:
    module = probe_module()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    report["tasks"][0]["nullary_operator_override_evidence"] = {
        "mode": module.NULLARY_OVERRIDE_RETRY_MODE,
        "assignments": [],
    }

    with pytest.raises(ValueError, match="requires explicit retry"):
        module.validate_report(report)


def _override_fixture(
    tmp_path: Path,
    *,
    definition: str = "NoVal == CHOOSE x : TRUE",
    assignment: str = "NoVal = NoVal",
    constants: list[str] | None = None,
) -> dict:
    package = tmp_path / "breadth-tasks/example"
    imported = package / "upstream/spec"
    imported.mkdir(parents=True)
    source = (
        "---- MODULE Example ----\n"
        + ("CONSTANTS " + ", ".join(constants) + "\n" if constants else "")
        + "VARIABLE state\n"
        + definition
        + "\nInit == state = 0\n"
        + "Next == state' = state\n"
        + "====\n"
    ).encode()
    config = ("CONSTANTS\n  " + assignment + "\n").encode()
    source_path = imported / "Example.tla"
    config_path = imported / "Example.cfg"
    source_path.write_bytes(source)
    config_path.write_bytes(config)
    module = probe_module()
    return {
        "task_id": "example",
        "package_path": "breadth-tasks/example",
        "source_path": "breadth-tasks/example/upstream/spec/Example.tla",
        "source_sha256": module.sha256(source),
        "module_name": "Example",
        "constants": constants or [],
        "variables": ["state"],
        "config_local_path": "upstream/spec/Example.cfg",
        "config_sha256": module.sha256(config),
    }


def test_audited_retry_infers_exact_root_nullary_self_assignment(
    tmp_path: Path,
) -> None:
    module = probe_module()
    probe = _override_fixture(tmp_path)

    overrides, evidence = module.infer_audited_nullary_self_overrides(
        probe, root=tmp_path
    )

    assert overrides == {"NoVal": "NoVal"}
    assert evidence["mode"] == module.NULLARY_OVERRIDE_RETRY_MODE
    assert evidence["source_sha256"] == probe["source_sha256"]
    assert evidence["config_sha256"] == probe["config_sha256"]
    assert evidence["assignments"] == [
        {
            "operator": "NoVal",
            "assigned_value": "NoVal",
            "config_line": 2,
            "config_text": "NoVal = NoVal",
            "source_line": 3,
            "source_text": "NoVal == CHOOSE x : TRUE",
            "root_level": True,
            "nullary": True,
            "self_assignment": True,
        }
    ]
    enriched = {**probe, "nullary_operator_overrides": overrides}
    assert module.semantic_contract(enriched)["nullary_operator_overrides"] == {
        "NoVal": "NoVal"
    }
    assert "nullary_operator_overrides" not in module.semantic_contract(probe)


def test_audited_retry_infers_exact_root_nullary_model_value_assignments() -> None:
    module = probe_module()
    frozen = json.loads(
        (ROOT / "registry/declared-surface-gold-probe-smallest10-v3.json")
        .read_text(encoding="utf-8")
    )
    task = next(
        item for item in frozen["tasks"]
        if item["task_id"] == "bounded-btree-operations"
    )

    overrides, evidence = module.infer_audited_nullary_model_value_overrides(task)

    assert overrides == {"MISSING": "missing", "NIL": "nil"}
    assert evidence["mode"] == module.NULLARY_MODEL_VALUE_OVERRIDE_RETRY_MODE
    assert evidence["source_sha256"] == task["source_sha256"]
    assert evidence["config_sha256"] == task["config_sha256"]
    assert [entry["config_text"] for entry in evidence["assignments"]] == [
        "MISSING = missing",
        "NIL = nil",
    ]
    assert all(
        entry["root_level"]
        and entry["nullary"]
        and entry["rhs_simple_identifier"]
        and entry["rhs_absent_from_local_source_names"]
        and entry["rhs_absent_from_other_config_assignments"]
        and entry["self_assignment"] is False
        for entry in evidence["assignments"]
    )


@pytest.mark.parametrize(
    ("assignment", "message"),
    [
        ("NoVal = NoVal", "non-self identifier"),
        ("NoVal = {missing}", "non-self identifier"),
        ("NoVal = state", "collides with local source identifier"),
    ],
)
def test_audited_nullary_model_value_retry_fails_closed(
    tmp_path: Path,
    assignment: str,
    message: str,
) -> None:
    module = probe_module()
    probe = _override_fixture(tmp_path, assignment=assignment)

    with pytest.raises(ValueError, match=message):
        module.infer_audited_nullary_model_value_overrides(
            probe, root=tmp_path
        )


def test_nullary_model_value_retry_composes_with_configured_spec_alias(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = probe_module()
    probe = _override_fixture(tmp_path, assignment="NoVal = missing")
    infer_model_value = module.infer_audited_nullary_model_value_overrides
    monkeypatch.setattr(
        module,
        "frozen_probe_inputs",
        lambda path, task_ids: [dict(probe)],
    )
    monkeypatch.setattr(
        module,
        "infer_audited_nullary_model_value_overrides",
        lambda item: infer_model_value(item, root=tmp_path),
    )
    alias_evidence = {
        "mode": module.CONFIGURED_SPEC_ALIAS_MODE,
        "specification_definition": {
            "mode": module.CONFIGURED_SPEC_ALIAS_MODE,
        },
    }
    monkeypatch.setattr(
        module,
        "infer_audited_configured_spec_aliases",
        lambda item, root=tmp_path, include_configured_semantics=False: (
            {
                "oracle_init_operator_path": ["Configured", "Init"],
                "oracle_next_operator_path": ["Configured", "Next"],
            },
            alias_evidence,
        ),
    )
    monkeypatch.setattr(
        module,
        "run_one",
        lambda item, **kwargs: {
            **item,
            "classification": "pass",
            "source_bytes": 1,
        },
    )

    report = module.build_report(
        image="test",
        timeout_seconds=1,
        frozen_input=REPORT,
        probe_count=1,
        audited_nullary_model_value_override_retry=True,
        audited_configured_spec_alias_retry=True,
    )

    task = report["tasks"][0]
    assert task["nullary_operator_overrides"] == {"NoVal": "missing"}
    assert task["oracle_init_operator_path"] == ["Configured", "Init"]
    assert task["candidate_init_operator_path"] == ["Configured", "Init"]
    assert task["configured_spec_alias_evidence"] == alias_evidence
    assert report["execution"][
        "audited_nullary_model_value_override_retry"
    ] is True
    assert report["execution"]["audited_configured_spec_alias_retry"] is True
    assert (
        report["execution"]["nullary_operator_override_policy"]
        == module.NULLARY_MODEL_VALUE_OVERRIDE_RETRY_MODE
    )


def test_config_without_same_stem_module_keeps_the_full_source_closure() -> None:
    module = probe_module()
    report = json.loads(
        (
            ROOT
            / "registry/declared-surface-practical-smr-multipaxos-exact-config-v1.json"
        ).read_text(encoding="utf-8")
    )

    inventory = module._imported_module_inventory(report["tasks"][0])

    assert {item["module"] for item in inventory} == {
        "MultiPaxos",
        "MultiPaxos_MC",
    }


def test_active_config_keeps_reachable_module_with_another_config_stem() -> None:
    module = probe_module()
    report = json.loads(
        (
            ROOT / "registry/declared-surface-phantom-rcu-pluscal-v1.json"
        ).read_text(encoding="utf-8")
    )

    inventory = module._imported_module_inventory(report["tasks"][0])

    assert {item["module"] for item in inventory} == {
        "MCReadCopyUpdate_MemorySafety",
        "ReadCopyUpdate_MemorySafety",
    }


def test_audited_config_binding_retry_classifies_v6_failures() -> None:
    module = probe_module()
    report = json.loads(
        (
            ROOT
            / "registry/declared-surface-gold-probe-smallest7-v6.json"
        ).read_text(encoding="utf-8")
    )
    tasks = {task["task_id"]: task for task in report["tasks"]}

    inventory = module._imported_module_inventory(
        tasks["pingcap-distributed-transaction"]
    )
    assert {item["module"] for item in inventory} == {
        "DistributedTransaction",
        "Test1",
    }

    pingcap, pingcap_evidence = module.infer_audited_config_bindings(
        tasks["pingcap-distributed-transaction"]
    )
    assert pingcap["config_model_values"] == {
        "c1": "c1",
        "c2": "c2",
        "c3": "c3",
        "k1": "k1",
        "k2": "k2",
    }
    assert pingcap["inherited_constant_bindings"] == {}
    assert pingcap["inherited_variable_bindings"] == {}
    assert pingcap["config_scope_constants"] == ["c1", "c2", "c3", "k1", "k2"]
    assert pingcap["config_scope_operators"] == {
        "ClientPrimary": "c1 :> k1 @@ c2 :> k1 @@ c3 :> k2",
        "ClientReadKeys": "c1 :> {} @@ c2 :> {} @@ c3 :> {k1, k2}",
        "ClientWriteKeys": "c1 :> {k1, k2} @@ c2 :> {k1} @@ c3 :> {k1, k2}",
        "Keys": "{k1, k2}",
        "OptimistiicClient": "{c3}",
        "PessimisticClient": "{c1, c2}",
    }
    assert pingcap_evidence["config_operator_scope"] == {
        "module": "Test1",
        "source_path": (
            "breadth-tasks/pingcap-distributed-transaction/"
            "upstream/DistributedTransaction/Test1.tla"
        ),
        "source_sha256": (
            "b20e6b4f545ad276c10bd932f561bdaafb8254411dca04147fa90b51d7cd3f49"
        ),
            "directly_extends_oracle": True,
            "extends": ["DistributedTransaction", "TLC"],
            "stateless": True,
        "operators": [
            {
                "constant": item["constant"],
                "operator": item["operator"],
                "config_line": item["config_line"],
                "config_text": item["config_text"],
                "source_line": item["source_line"],
                "source_text": item["source_text"],
                "single_line": True,
                "nullary": True,
            }
            for item in pingcap_evidence["config_operator_scope"]["operators"]
        ],
    }
    assert [
        (item["constant"], item["operator"], item["source_line"])
        for item in pingcap_evidence["config_operator_scope"]["operators"]
    ] == [
        ("CLIENT_PRIMARY", "ClientPrimary", 12),
        ("CLIENT_READ_KEY", "ClientReadKeys", 10),
        ("CLIENT_WRITE_KEY", "ClientWriteKeys", 11),
        ("KEY", "Keys", 7),
        ("OPTIMISTIC_CLIENT", "OptimistiicClient", 8),
        ("PESSIMISTIC_CLIENT", "PessimisticClient", 9),
    ]
    pingcap_contract = module.semantic_contract(
        {**tasks["pingcap-distributed-transaction"], **pingcap}
    )
    assert pingcap_contract["config_scope_constants"] == [
        "c1", "c2", "c3", "k1", "k2"
    ]
    assert pingcap_contract["config_scope_operators"]["Keys"] == "{k1, k2}"

    bookkeeper, evidence = module.infer_audited_config_bindings(
        tasks["bookkeeper-ledger-recovery"]
    )
    message_constants = {
        "AddEntryRequestMessage",
        "AddEntryResponseMessage",
        "FenceRequestMessage",
        "FenceResponseMessage",
        "ReadRequestMessage",
        "ReadResponseMessage",
    }
    assert set(bookkeeper["inherited_constant_bindings"]) == message_constants
    assert message_constants.issubset(bookkeeper["constants"])
    assert bookkeeper["inherited_variable_bindings"] == {"messages": "messages"}
    assert bookkeeper["variables"][-1] == "messages"
    message_variable = next(
        item
        for item in evidence["assignments"]
        if item["kind"] == "directly_extended_variable"
    )
    assert message_variable == {
        "kind": "directly_extended_variable",
        "name": "messages",
        "assigned_value": "messages",
        "declaration_module": "MessagePassing",
        "declaration_path": (
            "breadth-tasks/bookkeeper-ledger-recovery/"
            "upstream/MessagePassing.tla"
        ),
        "declaration_line": 11,
        "declaration_text": "VARIABLES messages",
    }
    message_module = next(
        item
        for item in evidence["direct_local_modules"]
        if item["module"] == "MessagePassing"
    )
    assert message_module == {
        "module": "MessagePassing",
        "source_path": (
            "breadth-tasks/bookkeeper-ledger-recovery/"
            "upstream/MessagePassing.tla"
        ),
        "source_sha256": (
            "640d7f5eba85b3f4afd952024f307679f87776fed31ea51b0eaa6e76f728e3cb"
        ),
    }
    scanned_paths = [
        item["source_path"] for item in evidence["scanned_local_modules"]
    ]
    assert scanned_paths == sorted(scanned_paths)
    assert (
        "breadth-tasks/bookkeeper-ledger-recovery/"
        "upstream/BookKeeperProtocol.tla"
    ) in scanned_paths
    assert (
        "breadth-tasks/bookkeeper-ledger-recovery/"
        "upstream/MessagePassing.tla"
    ) in scanned_paths

    ckbtc, ckbtc_evidence = module.infer_audited_config_bindings(
        tasks["dfinity-ckbtc"]
    )
    assert ckbtc["config_model_values"] == {
        "INGEST_BTC_STATE_PROCESS_ID": "PID_INGEST",
        "USER_CK_BTC_TRANSFER_PROCESS_ID": "PID_CK_BTC_XFER",
    }
    assert ckbtc["inherited_constant_bindings"] == {}
    assert ckbtc["inherited_variable_bindings"] == {}
    assert ckbtc["parameterized_constant_arities"] == {
        "BTC_TO_WITHDRAWAL": 1
    }
    assert ckbtc["config_scope_operators"] == {
        "BTC_To_W": (
            "[owner |-> MINTER_PRINCIPAL, subaccount |-> btc_addr]"
        )
    }
    assert ckbtc["config_scope_operator_parameters"] == {
        "BTC_To_W": ["btc_addr"]
    }
    environment = ckbtc_evidence["root_operator_environment"]
    assert {
        key: value
        for key, value in environment.items()
        if key != "external_extends"
    } == {
        "module": "Ck_BTC",
        "source_path": tasks["dfinity-ckbtc"]["source_path"],
        "source_sha256": tasks["dfinity-ckbtc"]["source_sha256"],
        "operators": [
            {
                "name": "BTC_To_W",
                "parameters": ["btc_addr"],
                "expression": (
                    "[owner |-> MINTER_PRINCIPAL, "
                    "subaccount |-> btc_addr]"
                ),
            }
        ],
    }
    assert [item["module"] for item in environment["external_extends"]] == [
        "Sequences",
        "Integers",
        "FiniteSets",
    ]
    ckbtc_contract = module.semantic_contract(
        {**tasks["dfinity-ckbtc"], **ckbtc}
    )
    assert ckbtc_contract["config_scope_operator_parameters"] == {
        "BTC_To_W": ["btc_addr"]
    }


def test_audited_retry_recovers_exact_apalache_rhs_operator_scopes() -> None:
    module = probe_module()
    report = json.loads(
        (
            ROOT
            / "registry/declared-surface-sany-export-next8-v2.json"
        ).read_text(encoding="utf-8")
    )
    expected = {
        "cigarette-smokers-synchronization": {
            "Ingredients": "IngredientsVal",
            "Offers": "OffersVal",
        },
        "distributed-spanning-tree": {
            "NoPrnt": "NoPrntVal",
            "Proc": "ProcVal",
            "nbrs": "nbrsVal",
            "root": "rootVal",
        },
        "parallel-misra-reachability": {
            "Nodes": "NodesVal",
            "Procs": "ProcsVal",
            "Root": "RootVal",
            "Succ": "SuccVal",
        },
        "disruptor-spmc-apalache": {
            "Readers": "ReadersVal",
            "Writers": "WritersVal",
        },
        "one-communication-step-consensus": {
            "Bottom": "BottomVal",
            "Values": "ValuesVal",
        },
        "disruptor-mpmc-apalache": {
            "Readers": "ReadersVal",
            "Writers": "WritersVal",
        },
    }

    recovered = {}
    for task in report["tasks"]:
        bindings, evidence = module.infer_audited_config_bindings(task)
        substitutions = bindings["config_scope_substitutions"]
        if substitutions:
            recovered[task["task_id"]] = substitutions
            entries = [
                item
                for item in evidence["assignments"]
                if item["kind"] == "root_constant_scope_operator"
            ]
            assert {item["name"] for item in entries} == set(substitutions)
            assert all(item["rhs_simple_identifier"] is True for item in entries)
            assert all(
                item["rhs_exact_source_operator"] is True for item in entries
            )
    assert recovered == expected

    spanning = next(
        task
        for task in report["tasks"]
        if task["task_id"] == "distributed-spanning-tree"
    )
    bindings, _ = module.infer_audited_config_bindings(spanning)
    assert bindings["config_scope_operators"]["nbrsVal"] == (
        '{ <<"p1_OF_PROC", "p2_OF_PROC">>, '
        '<<"p2_OF_PROC", "p1_OF_PROC">>, '
        '<<"p2_OF_PROC", "p3_OF_PROC">>, '
        '<<"p3_OF_PROC", "p2_OF_PROC">> }'
    )


def test_audited_retry_recovers_reachable_exported_scope_operator() -> None:
    module = probe_module()
    report = json.loads(
        (
            ROOT / "registry/declared-surface-zcash-exact-config-v1.json"
        ).read_text(encoding="utf-8")
    )
    probe = report["tasks"][0]
    aliases, alias_evidence = module.infer_audited_configured_spec_aliases(
        probe,
        include_configured_semantics=True,
    )
    probe = {
        **probe,
        **aliases,
        "configured_spec_alias_evidence": alias_evidence,
    }

    bindings, evidence = module.infer_audited_config_bindings(probe)

    assert bindings["config_scope_substitutions"] == {
        "RunningBlockchain": "Blockchain7"
    }
    assert bindings["config_scope_extends"] == ["Blockchain"]
    assert bindings["config_scope_exported_operators"] == ["Blockchain7"]
    entry = next(
        item
        for item in evidence["assignments"]
        if item["name"] == "RunningBlockchain"
    )
    assert entry["kind"] == "root_constant_reachable_exported_operator"
    assert entry["target_module"] == "Blockchain"
    assert entry["rhs_exact_reachable_export"] is True


def test_audited_retry_accepts_unique_exported_constant_substitutions() -> None:
    module = probe_module()
    cases = {
        "registry/declared-surface-broad-spanning-unbound-v1.json": (
            "spanning-algorithm-checker",
            {"nbrs": "Neighbors"},
        ),
        "registry/declared-surface-broad-readers-unbound-v1.json": (
            "readers-writers-lock",
            {"NumActors": "n"},
        ),
        "registry/declared-surface-broad-multipaxos-unbound-v1.json": (
            "practical-smr-multipaxos",
            {"MaxBallot": "ConstMaxBallot"},
        ),
    }
    for report_path, (task_id, expected) in cases.items():
        report = json.loads((ROOT / report_path).read_text(encoding="utf-8"))
        task = next(item for item in report["tasks"] if item["task_id"] == task_id)
        bindings, evidence = module.infer_audited_config_bindings(task)
        assert bindings["exported_constant_substitutions"] == expected
        entries = [
            item
            for item in evidence["assignments"]
            if item["kind"] == "exported_constant_substitution"
        ]
        assert len(entries) == 1
        assert entries[0]["lhs_resolution"]["kind"] == (
            "reachable_constant_declaration"
        )
        assert entries[0]["lhs_resolution"]["public_extends_closure"] is True


def test_config_binding_accepts_inherited_nullary_literal_override() -> None:
    module = probe_module()
    report = json.loads(
        (ROOT / "registry/declared-surface-spire-two-v1.json").read_text(
            encoding="utf-8"
        )
    )
    task = next(
        item
        for item in report["tasks"]
        if item["task_id"] == "spire-single-value-safety"
    )
    bindings, evidence = module.infer_audited_config_bindings(task)

    assert bindings["nullary_operator_overrides"]["None"] == '"none"'
    entry = next(
        item
        for item in evidence["assignments"]
        if item["name"] == "None"
    )
    assert entry["kind"] == "exported_nullary_operator_literal_override"


def test_audited_retry_separates_root_and_named_instance_assignments() -> None:
    module = probe_module()
    report = json.loads(
        (ROOT / "registry/declared-surface-broad-paxos-unbound-v1.json").read_text(
            encoding="utf-8"
        )
    )
    task = next(
        item for item in report["tasks"] if item["task_id"] == "paxos-model-checker"
    )
    bindings, evidence = module.infer_audited_config_bindings(task)
    assert bindings["exported_constant_substitutions"] == {
        "Acceptor": "MCAcceptor",
        "Quorum": "MCQuorum",
        "Value": "MCValue",
    }
    assert bindings["exported_operator_substitutions"] == {
        "Ballot": "MCBallot"
    }
    assert bindings["config_scope_operators"] == {
        "MCAcceptor": "{a1}",
        "MCBallot": "0..MCMaxBallot",
        "MCMaxBallot": "1",
        "MCQuorum": "{{a1}}",
        "MCValue": "{v1}",
    }
    assert list(bindings["config_scope_operators"]) == [
        "MCAcceptor",
        "MCMaxBallot",
        "MCBallot",
        "MCQuorum",
        "MCValue",
    ]
    comment_entries = {
        item["assigned_operator"]: item
        for item in evidence["assignments"]
        if item.get("inline_comment_ignored")
    }
    assert set(comment_entries) == {"MCAcceptor", "MCQuorum", "MCValue"}
    qualified = evidence["qualified_config_assignments"]
    assert len(qualified) == 1
    assert qualified[0]["text"] == "Ballot <-[Voting] MCBallot"
    assert qualified[0]["named_instance"]["source_text"] == (
        "V == INSTANCE Voting"
    )


def test_constant_declaration_signatures_preserve_exact_arities() -> None:
    module = probe_module()
    assert module._constant_declaration_signatures(
        " Node, Lookup(_),\n Combine(_, _, _)"
    ) == [("Node", 0), ("Lookup", 1), ("Combine", 3)]


@pytest.mark.parametrize(
    "declaration",
    ["Lookup(x)", "Lookup(_, value)", "Lookup(_); Node", "Lookup(_) Node"],
)
def test_constant_declaration_signatures_reject_unsupported_syntax(
    declaration: str,
) -> None:
    module = probe_module()
    with pytest.raises(ValueError, match="unsupported constant declaration"):
        module._constant_declaration_signatures(declaration)


def test_root_constants_accept_toolbox_unindented_continuation() -> None:
    module = probe_module()
    source = (
        "---- MODULE MC ----\n"
        "CONSTANTS \\* generated model values\n"
        "p1, p2, Lookup(_)\n"
        "====\n"
    )
    assert module._root_constant_declarations(source) == {
        "p1": {
            "line": 2,
            "text": "CONSTANTS \\* generated model values",
            "arity": 0,
        },
        "p2": {
            "line": 2,
            "text": "CONSTANTS \\* generated model values",
            "arity": 0,
        },
        "Lookup": {
            "line": 2,
            "text": "CONSTANTS \\* generated model values",
            "arity": 1,
        },
    }


@pytest.mark.parametrize(
    "continuation",
    ["", "Init == TRUE", "Lookup(x)", "p1,", "VARIABLE state"],
)
def test_root_constants_reject_empty_or_unsupported_unindented_continuation(
    continuation: str,
) -> None:
    module = probe_module()
    source = (
        "---- MODULE MC ----\n"
        "CONSTANTS \\* generated model values\n"
        f"{continuation}\n"
        "====\n"
    )
    with pytest.raises(ValueError):
        module._root_constant_declarations(source)


def test_tracked_toolbox_constants_recover_exact_symbols() -> None:
    module = probe_module()
    expected = {
        ROOT
        / "breadth-tasks/dijkstra-mutex-four-processors/upstream/specifications/"
        "dijkstra-mutex/DijkstraMutex.toolbox/Safety-4-processors/MC.tla": {
            "p1",
            "p2",
            "p3",
            "p4",
        },
        ROOT
        / "breadth-tasks/dijkstra-mutual-exclusion/upstream/specifications/"
        "dijkstra-mutex/DijkstraMutex.toolbox/LSpec-model/MC.tla": {
            "p1",
            "p2",
            "p3",
        },
        ROOT
        / "breadth-tasks/ewd687a-diffusing-termination/upstream/"
        "specifications/ewd687a/MCEWD687a.tla": {"L", "P1", "P2", "P3"},
    }
    for path, names in expected.items():
        declarations = module._root_constant_declarations(
            path.read_text(encoding="utf-8")
        )
        assert set(declarations) == names
        assert all(item["arity"] == 0 for item in declarations.values())


def test_root_expressions_accept_only_toolbox_finite_continuations() -> None:
    module = probe_module()
    source = (
        "---- MODULE MC ----\n"
        "Value ==\n"
        "{p1, <<p1, p2>>, -1}\n"
        "StringValues ==\n"
        "{\"left\", \"right\\\\lane\"}\n"
        "Alias ==\n"
        "p1\n"
        "Local ==\n"
        "LET Hidden == p1 IN Hidden\n"
        "Parameterized(x) == x\n"
        "====\n"
    )
    assert module._root_nullary_operator_expressions(source) == {
        "Value": "{p1, <<p1, p2>>, -1}",
        "StringValues": "{\"left\", \"right\\\\lane\"}",
        "Alias": "p1",
    }


@pytest.mark.parametrize(
    "expression",
    [
        "LET Hidden == p1 IN Hidden",
        "CHOOSE x \\in Proc : TRUE",
        "INSTANCE Other",
        "{p1 \\cup p2}",
        "{<<p1, p2>}",
        "Value(x) == x",
    ],
)
def test_toolbox_finite_expression_rejects_nonliteral_bodies(
    expression: str,
) -> None:
    module = probe_module()
    assert module._toolbox_finite_expression(expression) is False


def test_root_expressions_exclude_ambiguous_nullary_definitions() -> None:
    module = probe_module()
    source = (
        "---- MODULE MC ----\n"
        "Value ==\n"
        "{p1}\n"
        "Value ==\n"
        "{p2}\n"
        "====\n"
    )
    assert "Value" not in module._root_nullary_operator_expressions(source)


def test_tracked_toolbox_binding_retries_reach_next_audited_gap() -> None:
    module = probe_module()
    retry = json.loads(
        (
            ROOT
            / "registry/declared-surface-broad-empty-constant-binding-retry-v1.json"
        ).read_text(encoding="utf-8")
    )
    assert retry["summary"] == {
        "tasks": 3,
        "by_classification": {"infrastructure_error": 3},
    }
    frozen_results = {item["task_id"]: item for item in retry["tasks"]}
    cases = {
        (
            "registry/declared-surface-broad-empty-constant-unbound-v1.json",
            "dijkstra-mutex-four-processors",
        ): "const_1293897507996435000",
        (
            "registry/declared-surface-broad-empty-constant2-unbound-v1.json",
            "dijkstra-mutual-exclusion",
        ): "const_1293897152927428000",
        (
            "registry/declared-surface-broad-empty-constant3-unbound-v1.json",
            "ewd687a-diffusing-termination",
        ): "const_1633116534008311000",
    }
    for (report_path, task_id), helper in cases.items():
        frozen = frozen_results[task_id]
        assert frozen["frozen_report"] == report_path
        assert frozen["sany_export_preflight_passed"] is True
        assert frozen["semantic_equivalence_assessed"] is False
        report = json.loads((ROOT / report_path).read_text(encoding="utf-8"))
        task = next(item for item in report["tasks"] if item["task_id"] == task_id)
        assert module.sha256((ROOT / report_path).read_bytes()) == frozen[
            "frozen_report_sha256"
        ]
        assert task["source_sha256"] == frozen["source_sha256"]
        assert task["config_sha256"] == frozen["config_sha256"]
        assert task["init_next_operator_evidence"]["passed"] is True
        declarations = module._root_constant_declarations(
            (ROOT / task["source_path"]).read_text(encoding="utf-8")
        )
        assert [list(item) for item in declarations.items()] != []
        assert [
            [name, declaration["arity"]]
            for name, declaration in declarations.items()
        ] == frozen["recovered_constant_signatures"]
        assert frozen["next_blocker"] == (
            "exported operator substitution target must be one single-line "
            f"definition: {helper}"
        )


def test_tracked_toolbox_bindings_accept_exact_finite_helpers() -> None:
    module = probe_module()
    cases = {
        (
            "registry/declared-surface-broad-empty-constant-unbound-v1.json",
            "dijkstra-mutex-four-processors",
        ): {"Proc": "const_1293897507996435000"},
        (
            "registry/declared-surface-broad-empty-constant2-unbound-v1.json",
            "dijkstra-mutual-exclusion",
        ): {"Proc": "const_1293897152927428000"},
        (
            "registry/declared-surface-broad-empty-constant3-unbound-v1.json",
            "ewd687a-diffusing-termination",
        ): {
            "Edges": "const_1633116534008311000",
            "Leader": "const_1633116534008312000",
            "Procs": "const_1633116534008310000",
        },
    }
    for (report_path, task_id), expected in cases.items():
        report = json.loads((ROOT / report_path).read_text(encoding="utf-8"))
        task = next(item for item in report["tasks"] if item["task_id"] == task_id)
        bindings, evidence = module.infer_audited_config_bindings(task)
        assert bindings["exported_constant_substitutions"] == expected
        entries = [
            item
            for item in evidence["assignments"]
            if item["kind"] == "exported_constant_substitution"
        ]
        assert {item["name"] for item in entries} == set(expected)
        assert all(item["single_line"] is False for item in entries)
        assert all(
            module._toolbox_finite_expression(item["target_expression"])
            for item in entries
        )


def test_toolbox_string_sets_are_exact_finite_exported_bindings() -> None:
    module = probe_module()
    report = json.loads(
        (
            ROOT / "registry/declared-surface-broad-bridge-unbound-v1.json"
        ).read_text(encoding="utf-8")
    )
    task = report["tasks"][0]
    assert task["task_id"] == "single-lane-bridge-coordination"
    bindings, evidence = module.infer_audited_config_bindings(task)
    assert bindings["exported_constant_substitutions"] == {
        "Bridge": "const_1615720459299213000",
        "CarsLeft": "const_1615720459299212000",
        "CarsRight": "const_1615720459299211000",
        "Positions": "const_1615720459299214000",
    }
    substitutions = [
        item
        for item in evidence["assignments"]
        if item["kind"] == "exported_constant_substitution"
    ]
    assert len(substitutions) == 4
    assert all(item["lhs_resolution"]["public_extends_closure"] for item in substitutions)
    assert all(item["target_module"] == "MC" for item in substitutions)
    assert all(
        module._toolbox_finite_expression(item["target_expression"])
        for item in substitutions
    )


def test_tracked_toolbox_semantic_retry_reports() -> None:
    module = probe_module()
    expected = {
        "registry/declared-surface-broad-empty-constant-retry-v2.json": (
            "dijkstra-mutex-four-processors",
            "timeout",
            None,
        ),
        "registry/declared-surface-broad-empty-constant2-retry-v2.json": (
            "dijkstra-mutual-exclusion",
            "pass",
            (373692, 90882, 54),
        ),
        "registry/declared-surface-broad-empty-constant3-retry-v2.json": (
            "ewd687a-diffusing-termination",
            "timeout",
            None,
        ),
    }
    for report_path, (task_id, classification, counts) in expected.items():
        report = json.loads((ROOT / report_path).read_text(encoding="utf-8"))
        module.validate_report(report)
        assert report["official_pass"] is None
        assert report["summary"] == {
            "tasks": 1,
            "by_classification": {classification: 1},
        }
        task = report["tasks"][0]
        assert task["task_id"] == task_id
        assert task["classification"] == classification
        if counts is not None:
            assert task["semantic_pass"] is True
            for direction in task["directions"].values():
                assert (
                    direction["states_generated"],
                    direction["distinct_states"],
                    direction["depth"],
                ) == counts
        else:
            assert task["semantic_equivalence_assessed"] is False
            assert all(
                direction["duration_seconds"] >= 60
                for direction in task["directions"].values()
            )


def test_audited_config_binding_retry_rejects_unknown_compound_value(
    tmp_path: Path,
) -> None:
    module = probe_module()
    probe = _override_fixture(
        tmp_path,
        definition="Known == 1",
        assignment="Typo = {v1, v2}",
    )
    with pytest.raises(ValueError, match="not a simple identifier"):
        module.infer_audited_config_bindings(probe, root=tmp_path)


def test_audited_config_binding_retry_rejects_transitive_local_collision(
    tmp_path: Path,
) -> None:
    module = probe_module()
    package = tmp_path / "breadth-tasks/example"
    imported = package / "upstream/spec"
    imported.mkdir(parents=True)
    source = (
        "---- MODULE Example ----\n"
        "EXTENDS Bridge\n"
        "VARIABLE state\n"
        "Init == state = 0\n"
        "Next == state' = state\n"
        "====\n"
    ).encode()
    bridge = (
        "---- MODULE Bridge ----\n"
        "EXTENDS Hidden\n"
        "BridgeValue == 1\n"
        "====\n"
    ).encode()
    hidden = (
        "---- MODULE Hidden ----\n"
        "CONSTANT Typo\n"
        "====\n"
    ).encode()
    config = b"CONSTANT Typo = Typo\n"
    (imported / "Example.tla").write_bytes(source)
    (imported / "Bridge.tla").write_bytes(bridge)
    (imported / "Hidden.tla").write_bytes(hidden)
    (imported / "Example.cfg").write_bytes(config)
    probe = {
        "task_id": "example",
        "package_path": "breadth-tasks/example",
        "source_path": "breadth-tasks/example/upstream/spec/Example.tla",
        "source_sha256": module.sha256(source),
        "module_name": "Example",
        "constants": [],
        "variables": ["state"],
        "config_local_path": "upstream/spec/Example.cfg",
        "config_sha256": module.sha256(config),
    }

    with pytest.raises(
        ValueError,
        match="config-only model-value name exists in another local module",
    ):
        module.infer_audited_config_bindings(probe, root=tmp_path)


@pytest.mark.parametrize(
    ("definition", "assignment", "constants", "error"),
    [
        (
            "NoVal == CHOOSE x : TRUE",
            "NoVal = Other",
            [],
            "not an exact self assignment",
        ),
        (
            "NoVal == CHOOSE x : TRUE",
            "NoVal = 1",
            [],
            "not an exact self assignment",
        ),
        (
            "NoVal == CHOOSE x : TRUE",
            "NoVal <- NoVal",
            [],
            "not an exact self assignment",
        ),
        (
            "NoVal == CHOOSE x : TRUE",
            "NoVal = NoVal\n  NoVal = NoVal",
            [],
            "ambiguous config assignment",
        ),
        (
            "NoVal == CHOOSE x : TRUE",
            "NoVal = NoVal",
            ["NoVal"],
            "declared constant",
        ),
        (
            "NoVal(x) == x",
            "NoVal = NoVal",
            [],
            "not one unambiguous root-level nullary operator",
        ),
        (
            "NoVal == 1\nNoVal == 2",
            "NoVal = NoVal",
            [],
            "not one unambiguous root-level nullary operator",
        ),
        (
            "  NoVal == CHOOSE x : TRUE",
            "NoVal = NoVal",
            [],
            "not one unambiguous root-level nullary operator",
        ),
        (
            "Spec == TRUE",
            "Spec = Spec",
            [],
            "unsafe nullary operator collision",
        ),
        (
            "NoVal == CHOOSE x : TRUE",
            "NoVal = NoVal",
            ["SemanticOverride_NoVal"],
            "generated nullary operator binding collision",
        ),
    ],
)
def test_audited_retry_rejects_unsafe_or_ambiguous_assignments(
    tmp_path: Path,
    definition: str,
    assignment: str,
    constants: list[str],
    error: str,
) -> None:
    module = probe_module()
    probe = _override_fixture(
        tmp_path,
        definition=definition,
        assignment=assignment,
        constants=constants,
    )

    with pytest.raises(ValueError, match=error):
        module.infer_audited_nullary_self_overrides(probe, root=tmp_path)
