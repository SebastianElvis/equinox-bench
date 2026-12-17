from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from tla_dataset_curator.anonymize_scored_interface import (
    _alias_leak_count,
    _config_leak_count,
    alias_config_scope,
    _render_observable_section,
    _replace_code_identifiers,
    _source_name_leak_count,
    _validate_behavior_entry_points,
    _validate_interface_coverage,
    repair,
    validate_public_prompt_interface,
)


def test_replace_code_identifiers_reads_a_multiline_code_span() -> None:
    text = "Required: `SourceOne(x),\nSourceTwo(y)` and \"SourceOne\"."

    assert _replace_code_identifiers(
        text, {"SourceOne": "A1", "SourceTwo": "A2"}
    ) == "Required: `A1(x),\nA2(y)` and \"SourceOne\"."


def test_render_observable_section_supports_the_inline_shape() -> None:
    text = _render_observable_section(
        {
            "variables": [{"name": "V1"}],
            "actions": [{"name": "A1", "parameters": ["n"]}],
            "required_operators": ["Init", "Next"],
        }
    )

    assert "- Constants: none" in text
    assert "- Variables: `V1`" in text
    assert "- Actions: `A1(n)`" in text
    assert "- Operators: `Init`, `Next`" in text


def test_exact_interface_requires_ordered_canonical_agreement() -> None:
    section = """## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Node`
- Variables: `V2`, `V1`
- Actions: `A1(n)`
- Operators: `Init`, `Next`

## Deliverables
"""

    with pytest.raises(ValueError, match="variables"):
        _validate_interface_coverage(
            section,
            {
                "constants": ["Node"],
                "variables": ["V1", "V2"],
                "actions": ["A1(n)"],
                "operators": ["Init", "Next"],
            },
        )


def test_exact_interface_rejects_plain_text_beside_code_spans() -> None:
    section = """## Observable Interface

Expose exactly these required names and signatures.

- Constants: HiddenSourceName and `Node`
- Variables: `V1`
- Actions: none
- Operators: `Init`, `Next`

## Deliverables
"""

    with pytest.raises(ValueError, match="constants list has extra text"):
        _validate_interface_coverage(
            section,
            {
                "constants": ["Node"],
                "variables": ["V1"],
                "actions": [],
                "operators": ["Init", "Next"],
            },
        )


def test_exact_legacy_interface_reads_multiline_code_spans() -> None:
    section = """## Observable Interface

- Constants: `Node`
- Variables: `V1,
  V2`
- Required actions: `A1(n)`
- Required operators: `Init, Next`

Names and parameter order are exact.

## Deliverables
"""

    _validate_interface_coverage(
        section,
        {
            "constants": ["Node"],
            "variables": ["V1", "V2"],
            "actions": ["A1(n)"],
            "operators": ["Init", "Next"],
        },
    )


def test_legacy_interface_requires_every_declared_item_without_exact_word() -> None:
    section = """## Observable Interface

- Variables: `V1`
- Required operators: `Init, Next`

## Deliverables
"""

    with pytest.raises(ValueError, match="1 missing and 0 extra"):
        _validate_interface_coverage(
            section,
            {
                "constants": [],
                "variables": ["V1"],
                "actions": ["A1(n)"],
                "operators": ["Init", "Next"],
            },
        )


def test_legacy_interface_rejects_extra_items() -> None:
    section = """## Observable Interface

- Variables: `V1`
- Required operators: `Init, Next, SourceHelper`

## Deliverables
"""

    with pytest.raises(ValueError, match="0 missing and 1 extra"):
        _validate_interface_coverage(
            section,
            {
                "constants": [],
                "variables": ["V1"],
                "actions": [],
                "operators": ["Init", "Next"],
            },
        )


def test_alias_leak_count_does_not_return_private_names() -> None:
    prompt = "Use `SourceStep(x),\nSourceSafe` and keep `\"SourceStep\"`."

    assert _alias_leak_count(
        prompt, {"SourceStep": "A1", "SourceSafe": "O1"}
    ) == 2


def test_alias_leak_count_ignores_observable_signature_parameters() -> None:
    prompt = "- Operators: `O2(pid, account)`, `SourceSafe(account)`"

    assert _alias_leak_count(
        prompt,
        {"account": "V1", "SourceSafe": "O1"},
        ignore_parameters=True,
    ) == 1


def test_source_name_leak_count_uses_only_private_signature_names() -> None:
    prompt = """Use `SourceStep(self)`, `V1`, and `\"SourceSafe\"`.

## Observable Interface

- Variables: `V1`
- Operators: `Init`, `Next`

## Deliverables
"""

    assert _source_name_leak_count(
        prompt,
        {
            "constants": [],
            "variables": ["V1"],
            "actions": [],
            "operators": ["Init", "Next"],
        },
        frozenset({"SourceStep", "self", "SourceSafe", "V1"}),
    ) == 1


def test_behavior_entry_point_gate_fails_stale_interface_then_passes_sync() -> None:
    interface = {
        "constants": [],
        "variables": ["V1"],
        "actions": [],
        "operators": ["O1"],
    }
    contract = {"init_operator": "Init", "next_operator": "Next"}

    with pytest.raises(ValueError, match="2 candidate behavior operator"):
        _validate_behavior_entry_points(interface, contract)

    interface["operators"] = ["Init", "Next", "O1"]
    _validate_behavior_entry_points(interface, contract)


def test_repair_writes_the_derived_interface_into_the_prompt(tmp_path: Path) -> None:
    package = tmp_path / "task"
    (package / "task-input").mkdir(parents=True)
    (package / "hidden-eval-data").mkdir()
    (package / "task-input/interface.yaml").write_text(
        """constants: [Node]
variables: [V1]
actions: [A1(n)]
operators: [Init, Next, O1]
""",
        encoding="utf-8",
    )
    (package / "hidden-eval-data/manifest.yaml").write_text(
        "{}\n",
        encoding="utf-8",
    )
    (package / "hidden-eval-data/source-adapter.yaml").write_text(
        """source_variables:
  source_state: V1
source_actions:
  SourceStep: A1
source_operators:
  SourceSafe: O1
""",
        encoding="utf-8",
    )
    (package / "task-input/prompt.md").write_text(
        """## Transitions

Call `SourceStep(n)` and check `SourceSafe`.

## Observable Interface

- Variables: `source_state`
- Actions: `SourceStep(n)`

## Deliverables

Write the module.
""",
        encoding="utf-8",
    )

    aliases = repair(package)

    prompt = (package / "task-input/prompt.md").read_text(encoding="utf-8")
    assert aliases["actions"] == {"SourceStep": "A1"}
    assert "Call `A1(n)` and check `O1`." in prompt
    assert "- Constants: `Node`" in prompt
    assert "- Variables: `V1`" in prompt
    assert "- Actions: `A1(n)`" in prompt
    assert "- Operators: `Init`, `Next`, `O1`" in prompt
    assert "source_state" not in prompt

    (package / "task-input/prompt.md").write_text(
        prompt.replace("Write the module.", "Use `SourceStep`.\n\nWrite the module."),
        encoding="utf-8",
    )
    with pytest.raises(ValueError) as caught:
        validate_public_prompt_interface(package)
    assert "private alias occurrence" in str(caught.value)
    assert "SourceStep" not in str(caught.value)


def test_repair_canonicalizes_a_task_without_aliases(tmp_path: Path) -> None:
    package = tmp_path / "task"
    (package / "task-input").mkdir(parents=True)
    (package / "hidden-eval-data").mkdir()
    (package / "task-input/interface.yaml").write_text(
        """constants: []
variables: [state]
actions: []
operators: [Init, Next]
""",
        encoding="utf-8",
    )
    (package / "hidden-eval-data/manifest.yaml").write_text(
        "{}\n",
        encoding="utf-8",
    )
    (package / "hidden-eval-data/source-adapter.yaml").write_text(
        "source_variables: {}\nsource_actions: {}\nsource_operators: {}\n",
        encoding="utf-8",
    )
    (package / "task-input/prompt.md").write_text(
        """## Observable Interface

- Variable: `state`

## Deliverables

Write the module.
""",
        encoding="utf-8",
    )

    aliases = repair(package)

    prompt = (package / "task-input/prompt.md").read_text(encoding="utf-8")
    assert aliases == {"variables": {}, "actions": {}, "operators": {}}
    assert "- Variables: `state`" in prompt
    assert "- Operators: `Init`, `Next`" in prompt


def test_alias_config_scope_writes_only_public_names(tmp_path: Path) -> None:
    """The public configuration names a scope operator by its alias."""

    (tmp_path / "hidden-eval-data").mkdir()
    (tmp_path / "task-input/configurations").mkdir(parents=True)
    behavior = tmp_path / "hidden-eval-data/behavior.cfg"
    small = tmp_path / "task-input/configurations/small.cfg"
    behavior.write_text("CONSTANT Proc <- MCProc\n", encoding="utf-8")
    small.write_text("CONSTANT Proc <- MCProc\nNil = Nil\n", encoding="utf-8")
    contract = {
        "source_operators": {"MCProc": "O1", "Nil": "O2"},
        "config_scope_operators": {"MCProc": "{p1, p2}"},
        "exported_constant_substitutions": {"Proc": "MCProc"},
    }
    assert _config_leak_count(tmp_path, contract) == 1

    contract = alias_config_scope(tmp_path, contract)

    assert contract["config_scope_operators"] == {"O1": "{p1, p2}"}
    assert contract["exported_constant_substitutions"] == {"Proc": "O1"}
    assert behavior.read_text(encoding="utf-8") == "CONSTANT Proc <- O1\n"
    # `Nil` is bound on the left, so the candidate must declare that name.
    assert _config_leak_count(tmp_path, contract) == 0
