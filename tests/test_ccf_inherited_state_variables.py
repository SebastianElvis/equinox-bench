import hashlib
import json
import re
from pathlib import Path, PurePosixPath

from tla_agent_bench.breadth import validate_breadth_task
from tla_agent_bench.breadth_eval import _imported_module_files
from tla_agent_bench.breadth_semantic import _module_state_variables


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "breadth-tasks/ccf-multi-node-consistency"
REPORT = ROOT / "registry/declared-surface-ccf-multi-node-exact-config-v1.json"


def test_ccf_exact_candidate_inherits_full_state_from_pinned_closure(
    tmp_path: Path,
) -> None:
    task, _ = validate_breadth_task(PACKAGE / "breadth-task.yaml", package_root=PACKAGE)
    modules = _imported_module_files(task, PACKAGE)
    module_paths = [path for path, _ in modules]
    oracle_matches = [
        path for path, relative in modules
        if PurePosixPath(relative).name == "MCMultiNode.tla"
    ]
    assert len(oracle_matches) == 1
    oracle = oracle_matches[0]

    report = json.loads(REPORT.read_text(encoding="utf-8"))
    records = [item for item in report["tasks"] if item["task_id"] == task.task_id]
    assert len(records) == 1
    rename = records[0]["header_rename"]
    source = oracle.read_bytes()
    candidate = re.sub(
        rb"(?m)^(-+ MODULE )MCMultiNode( -+)$",
        rb"\1Solution\2",
        source,
        count=1,
    )
    assert hashlib.sha256(candidate).hexdigest() == rename["candidate_sha256"]
    solution = tmp_path / "Solution.tla"
    solution.write_bytes(candidate)

    expected = ["history", "ledgerBranches"]
    assert _module_state_variables(
        oracle, expected, available_modules=module_paths
    ) == expected
    assert _module_state_variables(
        solution, expected, available_modules=[solution, *module_paths]
    ) == expected
