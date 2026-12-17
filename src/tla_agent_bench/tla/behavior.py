from __future__ import annotations

import re
import shutil
import tempfile
import yaml
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Literal, Mapping, Sequence

from pydantic import Field, StrictInt, model_validator

from ..intake import PROMPT_READY_STATUSES, validate_intake_task
from .modules import (
    declared_module_name,
    dependency_closure,
    extends_references,
    module_references,
    strip_comments_and_strings,
)
from .probe import (
    DEFAULT_TIMEOUT_SECONDS,
    _Toolchain,
    _candidate_files as _wrapper_files,
    _copy_flat,
    _imported_module_files,
    _jar_attestation,
    _process_summary,
    _validate_timeout,
)
from ..io import load_model
from ..models import (
    Identifier,
    InterfaceRecord,
    ModuleIdentifier,
    ProcessResult,
    StateIdentifier,
    StrictModel,
    TaskSpec,
)
from ..task_package import (
    SOURCE_ADAPTER,
    TASK_INTERFACE,
    TASK_MANIFEST,
    package_root_from_manifest,
)
from ..scored_profile import SCORED_EVALUATOR_PROFILE
from tla_toolkit.trace_basis import (
    RawGraph,
    parse_dot_graph,
)
from tla_toolkit.semantics import Module, read_module
from tla_toolkit.signatures import parse_module_interface, strip_comments
from tla_toolkit.toolchain import sany_succeeded
from tla_toolkit.trace_inclusion import observable_trace_inclusion


_CFG_DIRECTIVE = re.compile(
    r"^(CONSTANTS?|SPECIFICATION|INIT|NEXT|INVARIANTS?|PROPERT(?:Y|IES)|"
    r"CONSTRAINTS?|ACTION_CONSTRAINTS?|VIEW|SYMMETRY|ALIAS|CHECK_DEADLOCK)\b",
    re.IGNORECASE,
)
_CFG_ASSIGNMENT = re.compile(r"^[A-Za-z][A-Za-z0-9_]*\s*(?:=|<-)")
_SIMPLE_CFG_ASSIGNMENT = re.compile(
    r"^([A-Za-z][A-Za-z0-9_]*)\s*(=|<-)\s*(.*?)\s*$"
)
_BEHAVIOR_VIOLATION = re.compile(
    r"Invariant\s+BehaviorAgreement\s+is\s+violated", re.IGNORECASE
)
#: TLC reports these errors when the candidate cannot match a source step.
_BEHAVIOR_VALUE_MISMATCH = re.compile(
    r"(?:Attempted\s+to\s+(?:check|compare|apply|enumerate)\b|"
    r"In evaluation,\s+the identifier\s+[A-Za-z][A-Za-z0-9_]*\s+"
    r"is either undefined or not an operator\.[\s\S]{0,32768}?"
    r"\b(?:in|of module) Solution\b|"
    r"TLC encountered a non-enumerable quantifier bound[\s\S]{0,32768}?"
    r"\b(?:in|of module) Solution\b)",
    re.IGNORECASE,
)
_JAVA_HEAP_EXHAUSTION = re.compile(
    r"(?:java\.lang\.)?OutOfMemoryError|Java heap space|GC overhead limit exceeded",
    re.IGNORECASE,
)
_GRAPH_STORAGE_EXHAUSTION = re.compile(
    r"No space left on device",
    re.IGNORECASE,
)
_WRAPPER_RESERVED_IDENTIFIERS = {
    "Source",
    "Target",
    "Spec",
    "BehaviorAgreement",
    "BehaviorStateConstraint",
    "BehaviorSymmetry",
    "allVars",
    "observableVars",
    "behaviorViolation",
}
#: Modules that the behavior comparison writes into the work directory beside
#: the candidate modules. A candidate module with one of these names would be
#: overwritten, so submission validation rejects such a name.
_SOURCE_TO_CANDIDATE_WRAPPER = "BehaviorUpstreamToWrapper"
_CANDIDATE_TO_SOURCE_WRAPPER = "BehaviorWrapperToUpstream"
_SOURCE_GRAPH_WRAPPER = "BehaviorUpstreamGraph"
_CANDIDATE_GRAPH_WRAPPER = "BehaviorWrapperGraph"
_CANDIDATE_ALONE_WRAPPER = "BehaviorCandidateAlone"
_SOURCE_ALONE_WRAPPER = "BehaviorSourceAlone"
GENERATED_MODULE_NAMES = frozenset(
    {
        _SOURCE_TO_CANDIDATE_WRAPPER,
        _CANDIDATE_TO_SOURCE_WRAPPER,
        _SOURCE_GRAPH_WRAPPER,
        _CANDIDATE_GRAPH_WRAPPER,
        _CANDIDATE_ALONE_WRAPPER,
        _SOURCE_ALONE_WRAPPER,
    }
)
_OPERATOR_OVERRIDE_BINDING_PREFIX = "BehaviorOverride_"
_SYMBOLIC_CONSTANT_BINDING_PREFIX = "BehaviorSymbol_"
# A TLA+ string literal without a line break. The scorer binds only such a
# literal, because a string names a state label rather than protocol data.
_STRING_LITERAL = re.compile(r'"(?:[^"\\\n]|\\.)*"')
_MAX_GRAPH_BYTES = SCORED_EVALUATOR_PROFILE.max_graph_bytes
#: Exit statuses of TLA+ Tools 1.7.4 (`tlc2.output.EC.ExitStatus`). Status 14
#: (VIOLATION_ASSERT) and status 75 (FAILURE_SPEC_EVAL) report that TLC stopped
#: while it evaluated the specification. Status 150 (parse), 151
#: (configuration), and 153 (system) report a failure outside that evaluation.
#: Status 10 (assumption) does not occur here: TLC does not check an ASSUME of
#: an instantiated module, and every wrapper instantiates the compared module.
_SPECIFICATION_FAULT_EXITS = frozenset({14, 75})
#: Status 255 is the general ERROR status. TLC also uses it when an expression
#: fails during state exploration, and it then prints the expressions that it
#: was evaluating. Only that output makes status 255 a specification fault.
_TLC_GENERAL_ERROR = 255
_TLC_EVALUATION_TRACE = "The error occurred when TLC was evaluating the nested"


def _resource_exhaustion(result: ProcessResult) -> str | None:
    """Name a recognized evaluator resource failure."""

    output = result.stdout + "\n" + result.stderr
    if _JAVA_HEAP_EXHAUSTION.search(output):
        return "java_heap"
    if _GRAPH_STORAGE_EXHAUSTION.search(output):
        return "graph_storage"
    return None


def _copy_behavior_modules(
    source_modules: list[tuple[Path, str]],
    wrapper_modules: list[tuple[Path, str]],
    destination: Path,
) -> dict[str, str]:
    """Copy both module sets and permit only identical shared files."""

    return _copy_flat([*source_modules, *wrapper_modules], destination)


def _operator_override_binding(operator_name: str) -> str:
    return f"{_OPERATOR_OVERRIDE_BINDING_PREFIX}{operator_name}"


def _symbolic_constant_binding(alias: str) -> str:
    return f"{_SYMBOLIC_CONSTANT_BINDING_PREFIX}{alias}"


def derive_symbolic_constant_bindings(
    contract: "ObservableBehaviorContract",
    *,
    source_module: Module,
    candidate_module: Module,
    source_texts: Sequence[str],
    candidate_texts: Sequence[str],
) -> dict[str, str]:
    """Return the interface-named string constants that the candidate defines.

    A prompt names a state label through an alias such as ``O12`` and does not
    state its spelling. The source defines that label as one string literal.
    The candidate must define the alias, but its spelling is not protocol
    content, so the comparison gives the alias the source value.

    The reader binds a name only when SANY resolves a nullary source definition
    and exactly one pinned module text defines it as one string literal. A
    number, a set, or an expression stays the candidate's own definition, so
    the binding cannot hide a protocol difference.

    The candidate must also define the alias as one string literal, so the
    alias is a label in both specifications. A candidate that gives the alias
    another meaning keeps its own definition. A candidate literal that equals
    another source label also keeps its definition, because the two aliases
    may only have swapped names.
    """

    source_nullary = {
        definition.name
        for definition in source_module.definitions
        if definition.arity == 0
    }
    candidate_nullary = {
        definition.name
        for definition in candidate_module.definitions
        if definition.arity == 0
    }
    occupied = {
        *contract.nullary_operator_overrides,
        *contract.module_scoped_operator_overrides,
        *contract.exported_operator_substitutions,
        *contract.config_model_values,
    }

    def literal_definitions(name: str, texts: Sequence[str]) -> list[str]:
        pattern = re.compile(
            rf"^[ \t]*{re.escape(name)}[ \t]*==[ \t]*"
            rf"({_STRING_LITERAL.pattern})[ \t]*(?:\\\*.*)?$",
            re.MULTILINE,
        )
        return [match.group(1) for text in texts for match in pattern.finditer(text)]

    source_values: dict[str, str] = {}
    for source_name, alias in sorted(contract.source_operators.items()):
        values = literal_definitions(source_name, source_texts)
        if len(values) == 1:
            source_values[alias] = values[0]
    labels = set(source_values.values())
    bindings: dict[str, str] = {}
    for source_name, alias in sorted(contract.source_operators.items()):
        if (
            source_name not in source_nullary
            or alias not in candidate_nullary
            or alias in occupied
        ):
            continue
        candidate_values = literal_definitions(alias, candidate_texts)
        if (
            alias in source_values
            and len(candidate_values) == 1
            and candidate_values[0] != source_values[alias]
            and candidate_values[0] not in labels
        ):
            bindings[alias] = source_values[alias]
    return bindings


def _symbolic_constant_definitions(
    contract: "ObservableBehaviorContract",
) -> str:
    return "".join(
        f"{_symbolic_constant_binding(alias)} == {value}\n"
        for alias, value in sorted(contract.symbolic_constant_bindings.items())
    )


def _symbolic_constant_overrides(
    contract: "ObservableBehaviorContract",
    modules: Sequence[str],
    module_names: Mapping[str, ModuleNames] | None,
) -> list[str]:
    return [
        f"  {alias} <- [{module}] {_symbolic_constant_binding(alias)}"
        for alias in sorted(contract.symbolic_constant_bindings)
        for module in _overridden_modules(alias, modules, module_names)
    ]


@dataclass(frozen=True)
class ModuleNames:
    """What one instantiated module declares as a constant or defines.

    The finite configuration writes one model value for a name such as
    ``NoNode``, and it can bind a name such as ``IsDenumerableSet`` to an
    audited operator. TLA+ binds either name in two different ways. A module
    that declares the name as a CONSTANT takes the binding through the
    wrapper's INSTANCE substitution. A module that defines the name takes the
    binding through a module-scoped TLC override. The source module and the
    candidate module may disagree, so the wrapper reads both from SANY instead
    of assuming one shape.
    """

    constants: frozenset[str] = frozenset()
    definitions: frozenset[str] = frozenset()
    nullary_definitions: frozenset[str] = frozenset()
    definition_identities: frozenset[tuple[str, str | None, int]] = frozenset()

    @classmethod
    def of(cls, module: Module) -> "ModuleNames":
        return cls(
            constants=frozenset(module.constants),
            definitions=frozenset(
                definition.name for definition in module.definitions
            ),
            nullary_definitions=frozenset(
                definition.name
                for definition in module.definitions
                if definition.arity == 0
            ),
            definition_identities=frozenset(
                (definition.name, definition.module, definition.arity)
                for definition in module.definitions
            ),
        )


def _instance_substitutions(
    contract: "ObservableBehaviorContract",
    module: str,
    module_names: Mapping[str, ModuleNames] | None,
) -> list[tuple[str, str]]:
    """Return every audited name one module takes as a declared constant.

    A model value and an audited exported operator both reach an instantiated
    module by the same two routes, so one reader decides for both. The result
    pairs each name with the wrapper symbol that binds it. The contract keeps
    these names apart from the declared constants, so no pair repeats an
    identity substitution.
    """

    if module_names is None:
        return []
    names = module_names.get(module)
    if names is None:
        return []
    bindings = {
        name: _operator_override_binding(name)
        for name in contract.nullary_operator_overrides
    }
    bindings.update(contract.exported_operator_substitutions)
    return [
        (name, target)
        for name, target in bindings.items()
        if name in names.constants
    ]


def _overridden_modules(
    operator_name: str,
    modules: Sequence[str],
    module_names: Mapping[str, ModuleNames] | None,
    *,
    any_arity: bool = False,
) -> list[str]:
    """Return the modules whose own definition the TLC override replaces.

    A module that never defines the operator must not appear in the
    configuration. TLC refuses an override for a name that its module does not
    define, and that refusal reads as an infrastructure error rather than as a
    protocol verdict. A model value replaces a nullary definition. An exported
    operator substitution replaces a definition of any arity.
    """

    if module_names is None:
        return list(modules)
    return [
        module
        for module in modules
        if operator_name
        in (
            module_names.get(module, ModuleNames()).definitions
            if any_arity
            else module_names.get(module, ModuleNames()).nullary_definitions
        )
    ]


def _matching_exported_operator_modules(
    operator_name: str,
    modules: Sequence[str],
    module_names: Mapping[str, ModuleNames] | None,
    reference_module: str | None,
) -> list[str]:
    """Keep overrides on definitions that match the source arity.

    The public configuration binds the name, so it also overrides a candidate
    definition of the same arity during execution. The comparison does the
    same. A definition of another arity is a private name with a different
    meaning, and the override skips it.
    """

    if module_names is None or reference_module is None:
        return _overridden_modules(
            operator_name, modules, module_names, any_arity=True
        )

    def arities(module: str) -> set[int]:
        return {
            arity
            for name, _, arity in module_names.get(
                module, ModuleNames()
            ).definition_identities
            if name == operator_name
        }

    reference = arities(reference_module)
    return [module for module in modules if reference & arities(module)]


class ModuleScopedOperatorOverride(StrictModel):
    """One exact TLC ``Op = [Module] expression`` finite override."""

    module: ModuleIdentifier
    expression: str

    @model_validator(mode="after")
    def safe_single_line_expression(self) -> "ModuleScopedOperatorOverride":
        if (
            not self.expression
            or self.expression != self.expression.strip()
            or "\n" in self.expression
            or "\r" in self.expression
            or any(
                token in self.expression
                for token in ("----", "====", "(*", "\\*")
            )
        ):
            raise ValueError("unsafe module-scoped operator override expression")
        return self


class ObservableBehaviorContract(StrictModel):
    """Projection contract for finite task behavior comparison."""

    source_module: ModuleIdentifier
    wrapper_module: ModuleIdentifier = "Solution"
    constants: list[Identifier] = Field(default_factory=list)
    parameterized_constant_arities: dict[Identifier, StrictInt] = Field(
        default_factory=dict
    )
    variables: list[StateIdentifier] = Field(min_length=1)
    source_variables: dict[StateIdentifier, StateIdentifier] = Field(
        default_factory=dict
    )
    source_actions: dict[Identifier, Identifier] = Field(default_factory=dict)
    source_operators: dict[Identifier, Identifier] = Field(default_factory=dict)
    nullary_operator_overrides: dict[Identifier, str] = Field(
        default_factory=dict
    )
    module_scoped_operator_overrides: dict[
        Identifier, ModuleScopedOperatorOverride
    ] = Field(default_factory=dict)
    config_model_values: dict[Identifier, Identifier] = Field(
        default_factory=dict
    )
    config_scope_constants: list[Identifier] = Field(default_factory=list)
    config_scope_extends: list[Identifier] = Field(default_factory=list)
    config_scope_exported_operators: list[Identifier] = Field(
        default_factory=list
    )
    config_scope_operators: dict[Identifier, str] = Field(default_factory=dict)
    config_scope_operator_parameters: dict[
        Identifier, list[Identifier]
    ] = Field(default_factory=dict)
    config_scope_substitutions: dict[Identifier, Identifier] = Field(
        default_factory=dict
    )
    configured_behavior_substitutions: dict[Identifier, Identifier] = Field(
        default_factory=dict
    )
    exported_operator_substitutions: dict[Identifier, Identifier] = Field(
        default_factory=dict
    )
    exported_constant_substitutions: dict[Identifier, Identifier] = Field(
        default_factory=dict
    )
    config_model_value_substitutions: dict[Identifier, Identifier] = Field(
        default_factory=dict
    )
    init_operator: Identifier = "Init"
    next_operator: Identifier = "Next"
    source_init_operator_path: list[Identifier] = Field(default_factory=list)
    source_next_operator_path: list[Identifier] = Field(default_factory=list)
    source_state_constraints: list[Identifier] = Field(default_factory=list)
    source_action_constraints: list[Identifier] = Field(default_factory=list)
    wrapper_init_operator_path: list[Identifier] = Field(default_factory=list)
    wrapper_next_operator_path: list[Identifier] = Field(default_factory=list)
    wrapper_state_constraints: list[Identifier] = Field(default_factory=list)
    wrapper_action_constraints: list[Identifier] = Field(default_factory=list)
    source_state_constraint: Identifier | None = None
    wrapper_state_constraint: Identifier | None = None
    source_symmetry_operator: Identifier | None = None
    wrapper_symmetry_operator: Identifier | None = None
    shared_scope_module: ModuleIdentifier | None = None
    shared_scope_state_constraint: Identifier | None = None
    allow_stuttering: bool = True
    #: Public operator aliases whose source definition is one string literal.
    #: The scorer derives this map from the pinned source. The candidate's
    #: definition of each alias takes the source value, so an interface-named
    #: state label compares by name, not by its spelling.
    symbolic_constant_bindings: dict[Identifier, str] = Field(
        default_factory=dict
    )

    @model_validator(mode="after")
    def unique_and_disjoint_names(self) -> "ObservableBehaviorContract":
        for label, values in (
            ("constant", self.constants),
            ("variable", self.variables),
            ("config scope EXTENDS module", self.config_scope_extends),
            (
                "config scope exported operator",
                self.config_scope_exported_operators,
            ),
            ("source state constraint", self.source_state_constraints),
            ("source action constraint", self.source_action_constraints),
            ("wrapper state constraint", self.wrapper_state_constraints),
            ("wrapper action constraint", self.wrapper_action_constraints),
        ):
            if len(values) != len(set(values)):
                raise ValueError(f"duplicate {label} name")
        overlap = sorted(set(self.constants).intersection(self.variables))
        if overlap:
            raise ValueError(
                "constants and variables must be disjoint: " + ", ".join(overlap)
            )
        if self.source_variables:
            mapped = list(self.source_variables.values())
            if len(mapped) != len(set(mapped)):
                raise ValueError("source variable aliases must be unique")
            if set(mapped) != set(self.variables):
                raise ValueError(
                    "source variable aliases must map onto every declared "
                    "candidate variable"
                )
            source_overlap = sorted(
                set(self.source_variables).intersection(self.constants)
            )
            if source_overlap:
                raise ValueError(
                    "source variables and constants must be disjoint: "
                    + ", ".join(source_overlap)
                )
        for label, aliases in (
            ("source action", self.source_actions),
            ("source operator", self.source_operators),
        ):
            if len(aliases.values()) != len(set(aliases.values())):
                raise ValueError(f"{label} aliases must be unique")
        parameterized_names = set(self.parameterized_constant_arities)
        undeclared_parameterized = sorted(
            parameterized_names.difference(self.constants)
        )
        if undeclared_parameterized:
            raise ValueError(
                "parameterized constant signatures must name declared constants: "
                + ", ".join(undeclared_parameterized)
            )
        invalid_arities = sorted(
            name
            for name, arity in self.parameterized_constant_arities.items()
            if isinstance(arity, bool) or not isinstance(arity, int) or arity < 1
        )
        if invalid_arities:
            raise ValueError(
                "parameterized constant arities must be positive integers: "
                + ", ".join(invalid_arities)
            )
        unsafe_override_values = sorted(
            name
            for name, value in self.nullary_operator_overrides.items()
            if (
                not value
                or value != value.strip()
                or len(value) > 4096
                or "\n" in value
                or "\r" in value
                or any(
                    token in value
                    for token in ("----", "====", "(*", "\\*")
                )
            )
        )
        if unsafe_override_values:
            raise ValueError(
                "unsafe nullary operator override value: "
                + ", ".join(unsafe_override_values)
            )
        override_names = set(self.nullary_operator_overrides)
        module_scoped_override_names = set(
            self.module_scoped_operator_overrides
        )
        config_model_value_names = set(self.config_model_values)
        scope_constant_names = set(self.config_scope_constants)
        scope_exported_operator_names = set(
            self.config_scope_exported_operators
        )
        scope_operator_names = set(self.config_scope_operators)
        scope_parameter_names = set(self.config_scope_operator_parameters)
        scope_substitution_names = set(self.config_scope_substitutions)
        scope_substitution_targets = set(self.config_scope_substitutions.values())
        behavior_substitution_names = set(
            self.configured_behavior_substitutions
        )
        behavior_substitution_targets = set(
            self.configured_behavior_substitutions.values()
        )
        substitution_names = set(self.exported_operator_substitutions)
        substitution_targets = set(self.exported_operator_substitutions.values())
        constant_substitution_names = set(self.exported_constant_substitutions)
        constant_substitution_targets = set(
            self.exported_constant_substitutions.values()
        )
        model_substitution_names = set(self.config_model_value_substitutions)
        model_substitution_targets = set(
            self.config_model_value_substitutions.values()
        )
        if len(self.config_scope_constants) != len(scope_constant_names):
            raise ValueError("duplicate config scope constant name")
        scope_overlap = sorted(
            scope_constant_names.intersection(
                [*self.constants, *self.variables, *override_names]
            )
        )
        if scope_overlap:
            raise ValueError(
                "config scope constants must be disjoint from constants, "
                "variables, and nullary overrides: " + ", ".join(scope_overlap)
            )
        unknown_parameterized_scope = sorted(
            scope_parameter_names.difference(scope_operator_names)
        )
        if unknown_parameterized_scope:
            raise ValueError(
                "config scope operator parameters must name declared scope "
                "operators: " + ", ".join(unknown_parameterized_scope)
            )
        undeclared_scope_substitutions = sorted(
            scope_substitution_names.difference(self.constants)
        )
        if undeclared_scope_substitutions:
            raise ValueError(
                "config scope substitutions must bind declared constants: "
                + ", ".join(undeclared_scope_substitutions)
            )
        missing_scope_substitution_targets = sorted(
            scope_substitution_targets.difference(
                scope_operator_names.union(scope_exported_operator_names)
            )
        )
        if missing_scope_substitution_targets:
            raise ValueError(
                "config scope substitution targets must name audited scope "
                "operators: " + ", ".join(missing_scope_substitution_targets)
            )
        if scope_exported_operator_names and not self.config_scope_extends:
            raise ValueError(
                "config scope exported operators require an audited EXTENDS "
                "module"
            )
        exported_scope_overlap = sorted(
            scope_exported_operator_names.intersection(
                {
                    *self.constants,
                    *self.variables,
                    *override_names,
                    *scope_constant_names,
                    *scope_operator_names,
                    *_WRAPPER_RESERVED_IDENTIFIERS,
                }
            )
        )
        if exported_scope_overlap:
            raise ValueError(
                "config scope exported operators collide with contract "
                "identifiers: " + ", ".join(exported_scope_overlap)
            )
        unsupported_behavior_substitutions = sorted(
            behavior_substitution_names.difference(
                {self.init_operator, self.next_operator}
            )
        )
        if unsupported_behavior_substitutions:
            raise ValueError(
                "configured behavior substitutions must bind only Init or "
                "Next: " + ", ".join(unsupported_behavior_substitutions)
            )
        if len(behavior_substitution_targets) != len(
            self.configured_behavior_substitutions
        ):
            raise ValueError(
                "configured behavior substitution targets must be unique"
            )
        expected_behavior_paths = {
            self.init_operator: self.source_init_operator_path,
            self.next_operator: self.source_next_operator_path,
        }
        mismatched_behavior_paths = sorted(
            name
            for name, target in self.configured_behavior_substitutions.items()
            if expected_behavior_paths[name] != [target]
        )
        if mismatched_behavior_paths:
            raise ValueError(
                "configured behavior substitutions must match effective "
                "source operator paths: "
                + ", ".join(mismatched_behavior_paths)
            )
        for name, parameters in self.config_scope_operator_parameters.items():
            if not parameters or len(parameters) != len(set(parameters)):
                raise ValueError(
                    f"config scope operator {name} must have nonempty unique "
                    "parameters"
                )
        nullary_scope_names = scope_operator_names.difference(
            scope_parameter_names
        )
        if (scope_constant_names or nullary_scope_names) and (
            scope_constant_names != config_model_value_names
        ):
            raise ValueError(
                "config scope constants must exactly match audited config "
                "model-value declarations"
            )
        operator_overlap = sorted(
            scope_operator_names.intersection(
                {
                    *self.constants,
                    *self.variables,
                    *override_names,
                    *scope_constant_names,
                    *_WRAPPER_RESERVED_IDENTIFIERS,
                }
            )
        )
        if operator_overlap:
            raise ValueError(
                "config scope operators collide with contract identifiers: "
                + ", ".join(operator_overlap)
            )
        substitution_overlap = sorted(
            substitution_names.intersection(
                {
                    *self.constants,
                    *self.variables,
                    *override_names,
                    *scope_constant_names,
                    *scope_operator_names,
                    *_WRAPPER_RESERVED_IDENTIFIERS,
                }
            )
        )
        if substitution_overlap:
            raise ValueError(
                "exported operator substitutions collide with contract "
                "identifiers: " + ", ".join(substitution_overlap)
            )
        missing_substitution_targets = sorted(
            substitution_targets.difference(
                scope_operator_names.union(scope_exported_operator_names)
            )
        )
        if missing_substitution_targets:
            raise ValueError(
                "exported operator substitution targets must name audited "
                "config scope operators or exported operators: "
                + ", ".join(missing_substitution_targets)
            )
        constant_substitution_collisions = sorted(
            constant_substitution_names.intersection(
                {
                    *self.constants,
                    *self.variables,
                    *override_names,
                    *scope_constant_names,
                    *scope_operator_names,
                    *substitution_names,
                    *_WRAPPER_RESERVED_IDENTIFIERS,
                }
            )
        )
        if constant_substitution_collisions:
            raise ValueError(
                "exported constant substitutions collide with contract "
                "identifiers: " + ", ".join(constant_substitution_collisions)
            )
        missing_constant_substitution_targets = sorted(
            constant_substitution_targets.difference(scope_operator_names)
        )
        if missing_constant_substitution_targets:
            raise ValueError(
                "exported constant substitution targets must name audited "
                "config scope operators: "
                + ", ".join(missing_constant_substitution_targets)
            )
        undeclared_model_substitutions = sorted(
            model_substitution_names.difference(self.constants)
        )
        if undeclared_model_substitutions:
            raise ValueError(
                "config model-value substitutions must bind declared constants: "
                + ", ".join(undeclared_model_substitutions)
            )
        model_substitution_collisions = sorted(
            model_substitution_targets.intersection(
                {
                    *self.constants,
                    *self.variables,
                    *override_names,
                    *config_model_value_names,
                    *scope_constant_names,
                    *scope_operator_names,
                    *substitution_names,
                    *substitution_targets,
                    *_WRAPPER_RESERVED_IDENTIFIERS,
                }
            )
        )
        if model_substitution_collisions:
            raise ValueError(
                "config model-value substitution targets collide with contract "
                "identifiers: " + ", ".join(model_substitution_collisions)
            )
        if len(model_substitution_targets) != len(
            self.config_model_value_substitutions
        ):
            raise ValueError(
                "config model-value substitution targets must be unique"
            )
        for name, expression in self.config_scope_operators.items():
            if (
                not expression.strip()
                or expression != expression.strip()
                or "\n" in expression
                or "\r" in expression
                or any(token in expression for token in ("----", "====", "(*", "\\*"))
            ):
                raise ValueError(
                    f"unsafe config scope operator expression for {name}"
                )
        declaration_overlap = sorted(
            override_names.intersection([*self.constants, *self.variables])
        )
        if declaration_overlap:
            raise ValueError(
                "nullary operator overrides must be disjoint from constants "
                "and variables: " + ", ".join(declaration_overlap)
            )
        module_scoped_overlap = sorted(
            module_scoped_override_names.intersection(
                [
                    *self.constants,
                    *self.variables,
                    *override_names,
                    *config_model_value_names,
                    *scope_constant_names,
                    *scope_operator_names,
                    *substitution_names,
                    *constant_substitution_names,
                    *_WRAPPER_RESERVED_IDENTIFIERS,
                ]
            )
        )
        if module_scoped_overlap:
            raise ValueError(
                "module-scoped operator overrides must be disjoint from "
                "contract and generated identifiers: "
                + ", ".join(module_scoped_overlap)
            )
        config_declaration_overlap = sorted(
            config_model_value_names.intersection(
                [*self.constants, *self.variables, *override_names]
            )
        )
        if config_declaration_overlap:
            raise ValueError(
                "config model-value declarations must be disjoint from "
                "constants, variables, and nullary overrides: "
                + ", ".join(config_declaration_overlap)
            )
        unsafe_names = {
            self.init_operator,
            self.next_operator,
            self.source_module,
            self.wrapper_module,
            *(
                [self.source_state_constraint]
                if self.source_state_constraint is not None
                else []
            ),
            *(
                [self.wrapper_state_constraint]
                if self.wrapper_state_constraint is not None
                else []
            ),
            *self.source_state_constraints,
            *self.source_action_constraints,
            *self.wrapper_state_constraints,
            *self.wrapper_action_constraints,
            *(
                [self.shared_scope_module]
                if self.shared_scope_module is not None
                else []
            ),
            *(
                [self.shared_scope_state_constraint]
                if self.shared_scope_state_constraint is not None
                else []
            ),
        }
        for label, path in (
            ("source init", self.source_init_operator_path),
            ("source next", self.source_next_operator_path),
            ("wrapper init", self.wrapper_init_operator_path),
            ("wrapper next", self.wrapper_next_operator_path),
        ):
            if path and (len(path) > 2 or len(path) != len(set(path))):
                raise ValueError(
                    f"{label} operator path must contain one or two unique "
                    "identifiers"
                )
        unsafe_overrides = sorted(
            override_names.intersection(
                _WRAPPER_RESERVED_IDENTIFIERS.union(unsafe_names)
            )
        )
        if unsafe_overrides:
            raise ValueError(
                "unsafe or reserved nullary operator override: "
                + ", ".join(unsafe_overrides)
            )
        unsafe_scoped_overrides = sorted(
            module_scoped_override_names.intersection(
                _WRAPPER_RESERVED_IDENTIFIERS.union(unsafe_names)
            )
        )
        if unsafe_scoped_overrides:
            raise ValueError(
                "unsafe or reserved module-scoped operator override: "
                + ", ".join(unsafe_scoped_overrides)
            )
        unsafe_substitutions = sorted(
            substitution_names.intersection(
                _WRAPPER_RESERVED_IDENTIFIERS.union(unsafe_names)
            )
        )
        if unsafe_substitutions:
            raise ValueError(
                "unsafe or reserved exported operator substitution: "
                + ", ".join(unsafe_substitutions)
            )
        unsafe_config_values = sorted(
            config_model_value_names.intersection(
                _WRAPPER_RESERVED_IDENTIFIERS.union(unsafe_names)
            )
        )
        if unsafe_config_values:
            raise ValueError(
                "unsafe or reserved config model-value declaration: "
                + ", ".join(unsafe_config_values)
            )
        generated_bindings = {
            _operator_override_binding(name) for name in override_names
        }
        binding_collisions = sorted(
            generated_bindings.intersection(
                {
                    *self.constants,
                    *self.variables,
                    *override_names,
                    *config_model_value_names,
                    *scope_operator_names,
                    *model_substitution_targets,
                    *_WRAPPER_RESERVED_IDENTIFIERS,
                }
            )
        )
        if binding_collisions:
            raise ValueError(
                "generated nullary operator override binding collides with "
                "a contract identifier: " + ", ".join(binding_collisions)
            )
        if (self.shared_scope_module is None) != (
            self.shared_scope_state_constraint is None
        ):
            raise ValueError(
                "shared_scope_module and shared_scope_state_constraint "
                "must be declared together"
            )
        if (self.source_symmetry_operator is None) != (
            self.wrapper_symmetry_operator is None
        ):
            raise ValueError(
                "source_symmetry_operator and wrapper_symmetry_operator "
                "must be declared together"
            )
        if (
            self.source_symmetry_operator is not None
            and self.source_operators.get(self.source_symmetry_operator)
            != self.wrapper_symmetry_operator
        ):
            raise ValueError(
                "the symmetry operators must match one source operator alias"
            )
        unaliased_symbols = sorted(
            set(self.symbolic_constant_bindings).difference(
                self.source_operators.values()
            )
        )
        if unaliased_symbols:
            raise ValueError(
                "symbolic constant bindings must name source operator aliases: "
                + ", ".join(unaliased_symbols)
            )
        unsafe_symbols = sorted(
            name
            for name, value in self.symbolic_constant_bindings.items()
            if _STRING_LITERAL.fullmatch(value) is None
        )
        if unsafe_symbols:
            raise ValueError(
                "symbolic constant bindings must be string literals: "
                + ", ".join(unsafe_symbols)
            )
        overlapping_symbols = sorted(
            set(self.symbolic_constant_bindings).intersection(
                {
                    *self.nullary_operator_overrides,
                    *self.module_scoped_operator_overrides,
                    *self.exported_operator_substitutions,
                    *self.config_model_values,
                }
            )
        )
        if overlapping_symbols:
            raise ValueError(
                "symbolic constant bindings must be disjoint from other "
                "overrides: " + ", ".join(overlapping_symbols)
            )
        return self


    def source_variable_names(self) -> list[StateIdentifier]:
        """Return the source names behind the public candidate aliases."""

        return (
            list(self.source_variables)
            if self.source_variables
            else list(self.variables)
        )


def load_behavior_contract(
    task_root: Path,
    contract_path: Path | None = None,
) -> ObservableBehaviorContract:
    """Load the adapter and derive its public names from the interface."""

    interface = load_model(task_root / TASK_INTERFACE, InterfaceRecord)
    task = load_model(task_root / TASK_MANIFEST, TaskSpec)
    path = contract_path or task_root / SOURCE_ADAPTER
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("source adapter must be a mapping")
    raw.setdefault("source_module", PurePosixPath(task.source_record.root).stem)
    raw.setdefault("constants", interface.constants)
    raw.setdefault("variables", interface.variables)
    return ObservableBehaviorContract.model_validate(raw)


def extract_constant_config(finite_config: str) -> str:
    """Retain only TLC CONSTANT/CONSTANTS blocks from an existing finite cfg."""

    retained: list[str] = []
    collecting = False
    # Blank every comment first. A `CONSTANT` line inside a `(* ... *)` block
    # is not a declaration, and reading it both invents a constant and emits a
    # stray `*)` into the rendered configuration, which TLC then refuses.
    for line in strip_comments(finite_config).splitlines():
        stripped = line.strip()
        # A CONSTANTS block may contain assignments named Init, Next, or
        # another config directive. Distinguish `Init <- ModelInit` from an
        # `INIT Init` section by the assignment token, not by indentation.
        match = _CFG_DIRECTIVE.match(stripped)
        assignment = collecting and _CFG_ASSIGNMENT.match(stripped)
        if match and not assignment:
            collecting = match.group(1).upper() in {"CONSTANT", "CONSTANTS"}
        if collecting:
            retained.append(line)
    return "\n".join(retained).strip()


def extract_symmetry_operator(finite_config: str) -> str | None:
    """Return one simple TLC symmetry operator, or no operator."""

    operators: list[str] = []
    for line in strip_comments(finite_config).splitlines():
        stripped = line.strip()
        directive = _CFG_DIRECTIVE.match(stripped)
        if directive is None or directive.group(1).upper() != "SYMMETRY":
            continue
        match = re.fullmatch(
            r"SYMMETRY\s+([A-Za-z][A-Za-z0-9_]*)",
            stripped,
            re.IGNORECASE,
        )
        if match is None:
            raise ValueError("SYMMETRY must name one simple operator")
        operators.append(match.group(1))
    if len(operators) > 1:
        raise ValueError("finite config must declare SYMMETRY at most once")
    return operators[0] if operators else None


def validate_symmetry_config(
    finite_config: str,
    contract: ObservableBehaviorContract,
) -> None:
    """Bind the public finite symmetry to the audited candidate operator."""

    actual = extract_symmetry_operator(finite_config)
    expected = contract.wrapper_symmetry_operator
    if actual != expected:
        rendered = "none" if actual is None else actual
        required = "none" if expected is None else expected
        raise ValueError(
            f"finite config symmetry is {rendered}; expected {required}"
        )


def extract_config_self_assignments(finite_config: str) -> dict[str, str]:
    """Return simple TLC self-assignments such as ``node1 = node1``."""

    assignments = _simple_config_assignments(
        extract_constant_config(finite_config)
    )
    return {
        name: value
        for name, values in sorted(assignments.items())
        if len(values) == 1
        and values[0][0] == "="
        and (value := values[0][1]) == name
    }


def extract_nullary_operator_overrides(
    finite_config: str,
    *,
    declared_operators: Sequence[str],
) -> dict[str, str]:
    """Return simple config assignments for declared nullary operators."""

    declared = set(declared_operators)
    assignments = _simple_config_assignments(
        extract_constant_config(finite_config)
    )
    return {
        name: values[0][1]
        for name, values in sorted(assignments.items())
        if name in declared
        and len(values) == 1
        and values[0][0] == "="
    }


def extract_config_model_values(
    finite_config: str,
    *,
    declared_constants: Sequence[str],
    declared_operators: Sequence[str] = (),
) -> dict[str, str]:
    """Return config-only model-value declarations.

    TLC uses the same self-assignment syntax for a config model value and for
    a nullary operator override. Source semantics separates them. A name that
    is neither a module constant nor a declared nullary operator is a config
    model value.
    """

    declared = set(declared_constants).union(declared_operators)
    return {
        name: value
        for name, value in extract_config_self_assignments(
            finite_config
        ).items()
        if name not in declared
    }


def render_behavior_config(
    finite_config: str,
    *,
    state_constraint: str | None = None,
    nullary_operator_overrides: dict[str, str] | None = None,
    module_scoped_operator_overrides: dict[
        str, ModuleScopedOperatorOverride
    ]
    | None = None,
    config_model_values: dict[str, str] | None = None,
    declared_constants: Sequence[str] | None = None,
    parameterized_constant_arities: dict[str, int] | None = None,
    instantiated_modules: Sequence[str] | None = None,
    exported_operator_substitutions: dict[str, str] | None = None,
    exported_operator_reference_module: str | None = None,
    exported_constant_substitutions: dict[str, str] | None = None,
    config_model_value_substitutions: dict[str, str] | None = None,
    config_scope_substitutions: dict[str, str] | None = None,
    configured_behavior_substitutions: dict[str, str] | None = None,
    module_names: Mapping[str, ModuleNames] | None = None,
    symmetry_operator: str | None = None,
    symbolic_constant_overrides: Sequence[str] = (),
) -> str:
    constants = extract_constant_config(finite_config)
    overrides = nullary_operator_overrides or {}
    scoped_overrides = module_scoped_operator_overrides or {}
    model_values = config_model_values or {}
    substitutions = exported_operator_substitutions or {}
    constant_substitutions = exported_constant_substitutions or {}
    model_substitutions = config_model_value_substitutions or {}
    scope_substitutions = config_scope_substitutions or {}
    behavior_substitutions = configured_behavior_substitutions or {}
    if behavior_substitutions:
        constants = _remove_configured_behavior_substitutions(
            constants, behavior_substitutions
        )
    validate_nullary_operator_overrides(
        constants,
        overrides,
        module_scoped_operator_overrides=scoped_overrides,
        config_model_values=model_values,
        declared_constants=declared_constants,
        parameterized_constant_arities=parameterized_constant_arities,
    )
    if overrides:
        constants = _rewrite_nullary_operator_assignments(constants, overrides)
        if instantiated_modules is None:
            raise ValueError(
                "instantiated_modules are required for nullary operator overrides"
            )
        modules = list(instantiated_modules)
        if len(modules) != len(set(modules)) or not modules:
            raise ValueError(
                "instantiated_modules for nullary operator overrides must "
                "be nonempty and unique"
            )
        module_overrides = [
            f"  {operator_name} <- [{module}] "
            f"{_operator_override_binding(operator_name)}"
            for module in modules
            for operator_name in overrides
            if module
            in _overridden_modules(operator_name, modules, module_names)
        ]
        if module_overrides:
            constants = "\n".join([constants, *module_overrides])
    if substitutions:
        if instantiated_modules is None:
            raise ValueError(
                "instantiated_modules are required for exported operator "
                "substitutions"
            )
        modules = list(instantiated_modules)
        if len(modules) != len(set(modules)) or not modules:
            raise ValueError(
                "instantiated_modules for exported operator substitutions "
                "must be nonempty and unique"
            )
        constants = _rewrite_exported_operator_substitutions(
            constants,
            substitutions,
            modules=modules,
            module_names=module_names,
            reference_module=exported_operator_reference_module,
        )
    if constant_substitutions:
        constants = _remove_exported_constant_substitutions(
            constants, constant_substitutions
        )
    if model_substitutions:
        constants = _declare_config_substitution_model_values(
            constants,
            model_substitutions,
        )
    if scope_substitutions:
        _validate_config_scope_substitutions(constants, scope_substitutions)
    if symbolic_constant_overrides:
        constants = "\n".join(
            [constants or "CONSTANTS", *symbolic_constant_overrides]
        )
    sections = [constants] if constants else []
    sections.extend(["SPECIFICATION Spec", "INVARIANT BehaviorAgreement"])
    if state_constraint is not None:
        sections.append("CONSTRAINT BehaviorStateConstraint")
    if symmetry_operator is not None:
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", symmetry_operator) is None:
            raise ValueError("symmetry operator must be a simple identifier")
        sections.append(f"SYMMETRY {symmetry_operator}")
    return "\n\n".join(sections) + "\n"


def _remove_configured_behavior_substitutions(
    constants_config: str,
    substitutions: dict[str, str],
) -> str:
    """Remove behavior overrides represented by effective source paths."""

    assignments = _simple_config_assignments(constants_config)
    rewritten = constants_config
    for operator_name, target_name in substitutions.items():
        if operator_name not in {"Init", "Next"}:
            raise ValueError(
                "configured behavior substitutions may bind only Init or Next"
            )
        if assignments.get(operator_name, []) != [("<-", target_name)]:
            raise ValueError(
                "finite config must bind configured behavior substitution "
                f"{operator_name} to {target_name} exactly once with '<-'"
            )
        pattern = re.compile(
            rf"^\s*(?:CONSTANTS?\s+)?{re.escape(operator_name)}\s*<-\s*"
            rf"{re.escape(target_name)}\s*$",
            re.IGNORECASE | re.MULTILINE,
        )
        rewritten, count = pattern.subn("", rewritten)
        if count != 1:
            raise ValueError(
                "could not safely remove configured behavior substitution "
                f"{operator_name}"
            )
    return rewritten


def _rewrite_exported_operator_substitutions(
    constants_config: str,
    substitutions: dict[str, str],
    *,
    modules: Sequence[str],
    module_names: Mapping[str, ModuleNames] | None = None,
    reference_module: str | None = None,
) -> str:
    """Qualify audited config overrides for every instantiated module.

    A module that declares the name as a constant takes the binding from its
    wrapper INSTANCE substitution, so it needs no configuration override. When
    no instantiated module defines the name, the whole root binding goes away.
    """

    assignments = _simple_config_assignments(constants_config)
    rewritten = constants_config
    extra_overrides: list[str] = []
    for operator_name, target_name in substitutions.items():
        occurrences = assignments.get(operator_name, [])
        if occurrences != [("<-", target_name)]:
            raise ValueError(
                "finite config must bind exported operator substitution "
                f"{operator_name} to {target_name} exactly once with '<-'"
            )
        overridden = _matching_exported_operator_modules(
            operator_name,
            modules,
            module_names,
            reference_module,
        )
        if not overridden:
            rewritten = _remove_exported_constant_substitutions(
                rewritten, {operator_name: target_name}
            )
            continue
        pattern = re.compile(
            rf"^(?P<prefix>\s*(?:CONSTANTS?\s+)?)"
            rf"{re.escape(operator_name)}\s*<-\s*"
            rf"{re.escape(target_name)}\s*$",
            re.IGNORECASE | re.MULTILINE,
        )
        first_module, *remaining_modules = overridden
        rewritten, count = pattern.subn(
            rf"\g<prefix>{operator_name} <- [{first_module}] {target_name}",
            rewritten,
        )
        if count != 1:
            raise ValueError(
                "could not safely rewrite exported operator substitution "
                f"{operator_name}"
            )
        extra_overrides.extend(
            f"  {operator_name} <- [{module}] {target_name}"
            for module in remaining_modules
        )
    return "\n".join([rewritten, *extra_overrides])


def _remove_exported_constant_substitutions(
    constants_config: str,
    substitutions: dict[str, str],
) -> str:
    """Remove root bindings discharged explicitly by wrapper instances."""

    assignments = _simple_config_assignments(constants_config)
    rewritten = constants_config
    for constant_name, target_name in substitutions.items():
        if assignments.get(constant_name, []) != [("<-", target_name)]:
            raise ValueError(
                "finite config must bind exported constant substitution "
                f"{constant_name} to {target_name} exactly once with '<-'"
            )
        pattern = re.compile(
            rf"^(?P<indent>\s*)(?:(?P<directive>CONSTANTS?)\s+)?"
            rf"{re.escape(constant_name)}\s*<-\s*{re.escape(target_name)}\s*$",
            re.IGNORECASE | re.MULTILINE,
        )
        rewritten, count = pattern.subn(
            lambda match: (
                f"{match.group('indent')}{match.group('directive')}"
                if match.group("directive")
                else ""
            ),
            rewritten,
        )
        if count != 1:
            raise ValueError(
                "could not safely remove exported constant substitution "
                f"{constant_name}"
            )
    return rewritten


def _declare_config_substitution_model_values(
    constants_config: str,
    substitutions: dict[str, str],
) -> str:
    """Declare identifier-only RHS model values used by root constants."""

    assignments = _simple_config_assignments(constants_config)
    targets = list(substitutions.values())
    if len(targets) != len(set(targets)):
        raise ValueError(
            "config model-value substitution targets must be unique"
        )
    for constant_name, target in substitutions.items():
        if assignments.get(constant_name, []) != [("<-", target)]:
            raise ValueError(
                "finite config must bind config model-value substitution "
                f"{constant_name} to {target} exactly once with '<-'"
            )
        if target in assignments:
            raise ValueError(
                "config model-value substitution target already has a finite "
                f"assignment: {target}"
            )
    declarations = [f"  {target} = {target}" for target in targets]
    return "\n".join([constants_config, *declarations])


def _validate_config_scope_substitutions(
    constants_config: str,
    substitutions: dict[str, str],
) -> None:
    """Require exact identifier-only cfg bindings for copied scope operators."""

    assignments = _simple_config_assignments(constants_config)
    for constant_name, target in substitutions.items():
        if assignments.get(constant_name, []) != [("<-", target)]:
            raise ValueError(
                "finite config must bind config scope substitution "
                f"{constant_name} to {target} exactly once with '<-'"
            )


def _rewrite_nullary_operator_assignments(
    constants_config: str,
    overrides: dict[str, str],
) -> str:
    """Rename audited config LHS names to collision-free wrapper constants."""

    rewritten = constants_config
    for operator_name in overrides:
        pattern = re.compile(
            rf"^(\s*(?:CONSTANTS?\s+)?)"
            rf"{re.escape(operator_name)}(\s*=)",
            re.IGNORECASE | re.MULTILINE,
        )
        rewritten, count = pattern.subn(
            rf"\1{_operator_override_binding(operator_name)}\2",
            rewritten,
        )
        if count != 1:
            raise ValueError(
                f"could not safely rewrite nullary operator override "
                f"{operator_name}"
            )
    return rewritten


def _simple_config_assignments(
    constants_config: str,
) -> dict[str, list[tuple[str, str]]]:
    """Parse unqualified assignments from a TLC constants block."""

    assignments: dict[str, list[tuple[str, str]]] = {}
    # Blank every comment before the scan, and keep the string values. A
    # configuration writes `None = "none"`, and a nested `(* ... *)` block can
    # sit inside a multi-line set or tuple value, so a reader that splits on
    # the first `\*` miscounts the braces and drops the assignment.
    lines = strip_comments(constants_config).splitlines()
    line_index = 0
    while line_index < len(lines):
        raw_line = lines[line_index]
        line = raw_line.strip()
        directive = re.match(r"^CONSTANTS?\b(.*)$", line, re.IGNORECASE)
        if directive is not None:
            line = directive.group(1).strip()
            if not line:
                line_index += 1
                continue
        if re.fullmatch(
            r"[A-Za-z][A-Za-z0-9_]*\s*<-\s*"
            r"\[[A-Za-z][A-Za-z0-9_]*\]\s*"
            r"[A-Za-z][A-Za-z0-9_]*",
            line,
        ):
            line_index += 1
            continue
        match = _SIMPLE_CFG_ASSIGNMENT.fullmatch(line)
        if match is None:
            line_index += 1
            continue
        name, operator, value = match.groups()
        if value in {"{", "<<"}:
            pieces = [value]
            balance = 1
            closing = "}" if value == "{" else ">>"
            opening = value
            continuation_index = line_index + 1
            while continuation_index < len(lines) and balance > 0:
                # Comments are already blank, so the line needs no further
                # stripping and the brace count sees only real delimiters.
                continuation = lines[continuation_index].strip()
                if continuation:
                    pieces.append(continuation)
                    balance += continuation.count(opening)
                    balance -= continuation.count(closing)
                continuation_index += 1
            if balance == 0:
                value = " ".join(pieces)
                line_index = continuation_index - 1
        assignments.setdefault(name, []).append((operator, value))
        line_index += 1
    return assignments


def validate_nullary_operator_overrides(
    constants_config: str,
    overrides: dict[str, str],
    *,
    module_scoped_operator_overrides: dict[
        str, ModuleScopedOperatorOverride
    ]
    | None = None,
    config_model_values: dict[str, str] | None = None,
    declared_constants: Sequence[str] | None = None,
    parameterized_constant_arities: dict[str, int] | None = None,
) -> None:
    """Validate audited operator overrides and config-only model values."""

    assignments = _simple_config_assignments(constants_config)
    model_values = config_model_values or {}
    scoped_overrides = module_scoped_operator_overrides or {}
    parameterized_constants = parameterized_constant_arities or {}
    if declared_constants is not None:
        allowed_equals = set(declared_constants).union(
            overrides, scoped_overrides, model_values
        )
        undeclared = sorted(
            name
            for name, values in assignments.items()
            if any(operator == "=" for operator, _ in values)
            and name not in allowed_equals
        )
        if undeclared:
            raise ValueError(
                "undeclared root-level finite operator override: "
                + ", ".join(undeclared)
            )
    for constant_name in parameterized_constants:
        constant_assignments = assignments.get(constant_name, [])
        if len(constant_assignments) != 1:
            raise ValueError(
                "finite config must bind parameterized constant "
                f"{constant_name} exactly once"
            )
        assignment_operator, assigned_operator = constant_assignments[0]
        if assignment_operator != "<-":
            raise ValueError(
                f"parameterized constant {constant_name} must use an "
                "operator '<-' binding"
            )
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", assigned_operator) is None:
            raise ValueError(
                f"parameterized constant {constant_name} must bind to a "
                "simple operator identifier"
            )
    for declaration_name, expected_value in model_values.items():
        declaration_assignments = assignments.get(declaration_name, [])
        if len(declaration_assignments) != 1:
            raise ValueError(
                "finite config must assign config model-value declaration "
                f"{declaration_name} exactly once"
            )
        assignment_operator, actual_value = declaration_assignments[0]
        if assignment_operator != "=":
            raise ValueError(
                f"config model-value declaration {declaration_name} must "
                "use '='"
            )
        if actual_value != expected_value:
            raise ValueError(
                f"config model-value declaration {declaration_name} must "
                f"equal {expected_value}, got {actual_value}"
            )
    for operator_name, override in scoped_overrides.items():
        operator_assignments = assignments.get(operator_name, [])
        if len(operator_assignments) != 1:
            raise ValueError(
                "finite config must assign module-scoped operator override "
                f"{operator_name} exactly once"
            )
        assignment_operator, actual_value = operator_assignments[0]
        if assignment_operator != "=":
            raise ValueError(
                f"module-scoped operator override {operator_name} must use '='"
            )
        expected_value = f"[{override.module}]{override.expression}"
        if actual_value != expected_value:
            raise ValueError(
                f"module-scoped operator override {operator_name} must equal "
                f"{expected_value}, got {actual_value}"
            )
    for operator_name, expected_value in overrides.items():
        operator_assignments = assignments.get(operator_name, [])
        if not operator_assignments:
            raise ValueError(
                f"finite config is missing nullary operator override "
                f"{operator_name}"
            )
        if len(operator_assignments) != 1:
            raise ValueError(
                f"finite config must assign nullary operator override "
                f"{operator_name} exactly once"
            )
        assignment_operator, actual_value = operator_assignments[0]
        if assignment_operator != "=":
            raise ValueError(
                f"nullary operator override {operator_name} must use a "
                "model-value '=' assignment"
            )
        if actual_value != expected_value:
            raise ValueError(
                f"nullary operator override {operator_name} must equal "
                f"{expected_value}, got {actual_value}"
            )


def _instance(
    alias: str,
    module: str,
    contract: ObservableBehaviorContract,
    *,
    state_variables: Sequence[str] | None = None,
    module_names: Mapping[str, ModuleNames] | None = None,
) -> str:
    identity_substitutions = [*contract.constants]
    variable_substitutions: list[tuple[str, str]]
    if state_variables is not None:
        variable_substitutions = [
            (
                name,
                (
                    contract.source_variables.get(name, name)
                    if module == contract.source_module
                    else name
                ),
            )
            for name in state_variables
        ]
    elif module == contract.source_module and contract.source_variables:
        variable_substitutions = list(contract.source_variables.items())
    else:
        variable_substitutions = [(name, name) for name in contract.variables]
    substitutions = [
        *(f"{name} <- {name}" for name in identity_substitutions),
        *(f"{source} <- {target}" for source, target in variable_substitutions),
        *(
            f"{name} <- {target}"
            for name, target in contract.exported_constant_substitutions.items()
        ),
        *(
            f"{name} <- {target}"
            for name, target in _instance_substitutions(
                contract, module, module_names
            )
        ),
    ]
    if not substitutions:
        return f"{alias} == INSTANCE {module}"
    rendered = ",\n        ".join(substitutions)
    return f"{alias} == INSTANCE {module}\n    WITH {rendered}"


def render_source_candidate(contract: ObservableBehaviorContract) -> str:
    """Render a candidate adapter that exposes the exact source behavior.

    Curators use this adapter as a positive evaluator control. The runner never
    gives it to an agent.
    """

    rendered_constants = []
    for name in contract.constants:
        arity = contract.parameterized_constant_arities.get(name)
        rendered_constants.append(
            f"{name}({', '.join('_' for _ in range(arity))})"
            if arity is not None
            else name
        )
    constants = (
        f"CONSTANTS {', '.join(rendered_constants)}\n"
        if rendered_constants
        else ""
    )
    variables = ", ".join(contract.variables)
    init_path = contract.source_init_operator_path or [contract.init_operator]
    next_path = contract.source_next_operator_path or [contract.next_operator]
    init_terms = [
        "!".join(["Source", *init_path]),
        *(f"Source!{name}" for name in contract.source_state_constraints),
    ]
    next_terms = [
        "!".join(["Source", *next_path]),
        *(f"Source!{name}" for name in contract.source_action_constraints),
        *(f"(Source!{name})'" for name in contract.source_state_constraints),
    ]
    init = " /\\ ".join(init_terms)
    next_action = " /\\ ".join(next_terms)
    return (
        "---- MODULE Solution ----\n"
        f"{constants}"
        f"VARIABLES {variables}\n\n"
        f"{_instance('Source', contract.source_module, contract)}\n\n"
        f"Init == {init}\n\n"
        f"Next == {next_action}\n"
        "====\n"
    )


def source_closure_module_texts(
    task: TaskSpec, package_root: Path
) -> list[str]:
    """Return the text of every module the pinned source root reaches.

    The rewriter reads operator arities and instantiated declarations from
    these, because a source root reaches an operator through EXTENDS or through
    an unnamed INSTANCE as readily as it defines one. The pinned source record
    states the module search paths, so the walk resolves each name the way the
    import did.
    """

    checkout = package_root / "upstream"
    root = (checkout / task.source_record.root).resolve()
    return [
        path.read_text(encoding="utf-8")
        for path in dependency_closure(
            checkout,
            task.source_record.root,
            module_search_paths=task.source_record.module_search_paths,
        )
        if path.resolve() != root
    ]


_INSTANCE_REFERENCE = re.compile(r"\bINSTANCE\s+([A-Za-z][A-Za-z0-9_]*)")
_WITH_KEYWORD = re.compile(r"\s*WITH\b")
_SUBSTITUTION_ARROW = re.compile(r"<-")
_TRAILING_IDENTIFIER = re.compile(r"([A-Za-z][A-Za-z0-9_]*)\s*$")


def _instantiable_declarations(
    inherited_modules: Sequence[str],
) -> dict[str, set[str]]:
    """Return the names an instance of each module must substitute.

    An instance substitutes every constant and variable the module declares,
    and a module inherits a declaration through EXTENDS. So this reads the
    EXTENDS closure and not the module text alone. An instantiated module does
    not hand on its own declarations, so the closure follows EXTENDS only.
    """

    own: dict[str, set[str]] = {}
    extended: dict[str, set[str]] = {}
    for inherited in inherited_modules:
        interface = parse_module_interface(inherited.encode("utf-8"))
        name = interface["module_name"]
        if name is None:
            continue
        own.setdefault(name, set()).update(
            interface["constants"], interface["variables"]
        )
        extended.setdefault(name, set()).update(extends_references(inherited))
    declarations: dict[str, set[str]] = {}
    for name in own:
        pending = [name]
        visited: set[str] = set()
        reached: set[str] = set()
        while pending:
            current = pending.pop()
            if current in visited:
                continue
            visited.add(current)
            reached.update(own.get(current, set()))
            pending.extend(extended.get(current, set()))
        declarations[name] = reached
    return declarations


def _substitute_nested_instances(
    module_text: str,
    aliases: dict[str, str],
    inherited_modules: Sequence[str],
) -> str:
    """Carry a variable rename through a nested INSTANCE that declares it.

    A source module can instantiate a second module that declares the same
    state variable. TLA+ substitutes a declaration the WITH clause leaves out
    by its own name, which the enclosing module has in scope. Renaming that
    variable takes the name away, so the implicit substitution no longer
    resolves and SANY rejects the module. This writes the substitution the
    source left implicit.

    The left side of a WITH item names a declaration of the instantiated
    module, so the rename must not reach it. This restores every such name that
    the rename changed. An instance whose module declares no renamed name keeps
    the exact text the source wrote.
    """

    renamed = {name: alias for name, alias in aliases.items() if name != alias}
    if not renamed:
        return module_text
    restore = {alias: name for name, alias in renamed.items()}
    declarations = _instantiable_declarations(inherited_modules)
    if not declarations:
        return module_text
    # `strip_comments_and_strings` keeps every offset, so a match in the
    # blanked copy points at the same character in the module text. No INSTANCE
    # inside a comment or a string is found.
    blanked = strip_comments_and_strings(module_text)
    instances = list(_INSTANCE_REFERENCE.finditer(blanked))
    if not instances:
        return module_text
    # TLA+ writes `<-` only in an instance substitution, so every arrow belongs
    # to the instance that precedes it.
    arrows = [match.start() for match in _SUBSTITUTION_ARROW.finditer(blanked)]
    edits: list[tuple[int, int, str]] = []
    for index, instance in enumerate(instances):
        following = (
            instances[index + 1].start()
            if index + 1 < len(instances)
            else len(blanked)
        )
        declared = declarations.get(instance.group(1), set())
        wanted = {name for name in renamed if name in declared}
        if not wanted:
            continue
        with_clause = _WITH_KEYWORD.match(blanked, instance.end())
        if with_clause is None:
            rendered = ", ".join(
                f"{name} <- {renamed[name]}" for name in sorted(wanted)
            )
            edits.append((instance.end(), instance.end(), f" WITH {rendered}"))
            continue
        stated: set[str] = set()
        for arrow in arrows:
            if not instance.end() <= arrow < following:
                continue
            left = _TRAILING_IDENTIFIER.search(blanked[:arrow])
            if left is None:
                continue
            source_name = restore.get(left.group(1))
            if source_name is not None and source_name in declared:
                edits.append((left.start(1), left.end(1), source_name))
                stated.add(source_name)
            elif left.group(1) in declared:
                stated.add(left.group(1))
        missing = sorted(wanted.difference(stated))
        if missing:
            rendered = ", ".join(f"{name} <- {renamed[name]}" for name in missing)
            edits.append((with_clause.end(), with_clause.end(), f" {rendered},"))
    for start, end, text in sorted(edits, reverse=True):
        module_text = module_text[:start] + text + module_text[end:]
    return module_text


_EXTENDS_STATEMENT = re.compile(
    r"\bEXTENDS\s+[A-Za-z]\w*(?:\s*,\s*[A-Za-z]\w*)*"
)


def _copy_variable_modules(
    source: str, inherited_modules: Sequence[str]
) -> str:
    """Copy each extended source module that declares a variable into the root.

    EXTENDS adds a module's declarations as if the root wrote them. The
    rewriter renames a variable only in the root text, so it copies such a
    module first. Other modules stay extended, so TLC keeps their overrides.
    """

    modules = {declared_module_name(text): text for text in inherited_modules}
    copied: set[str] = set()

    def declares_variables(name: str) -> bool:
        text = modules.get(name)
        return text is not None and (
            re.search(r"\bVARIABLES?\b", strip_comments_and_strings(text))
            is not None
            or any(declares_variables(base) for base in extends_references(text))
        )

    def expand(text: str) -> tuple[int, int, list[str], str]:
        stripped = strip_comments_and_strings(text)
        start = re.search(r"-{4,}\s*MODULE\s+\w+\s*-{4,}", stripped).end()
        end = list(re.finditer(r"(?m)^={4,}\s*$", stripped))[-1].start()
        statement = _EXTENDS_STATEMENT.search(stripped, start, end)
        if statement is None:
            return start, end, [], text[start:end]
        kept: list[str] = []
        bodies: list[str] = []
        for name in re.findall(r"[A-Za-z]\w*", statement.group(0))[1:]:
            if not declares_variables(name):
                kept.append(name)
            elif name not in copied:
                copied.add(name)
                _, _, inherited, body = expand(modules[name])
                kept.extend(inherited)
                bodies.append(body)
        body = "".join(
            [text[start : statement.start()], *bodies, text[statement.end() : end]]
        )
        return start, end, kept, body

    start, end, kept, body = expand(source)
    if not copied:
        return source
    extends = f"\nEXTENDS {', '.join(dict.fromkeys(kept))}" if kept else ""
    return source[:start] + extends + body + source[end:]


def rewrite_source_as_candidate(
    source: str,
    contract: ObservableBehaviorContract,
    *,
    inherited_modules: Sequence[str] = (),
) -> str:
    """Rename one exact-state source root into a positive-control candidate.

    A source root reaches an operator through EXTENDS or through an unnamed
    INSTANCE as readily as it defines one. `inherited_modules` carries the text
    of every module the root reaches that way, so the rewriter can read the
    arity of an inherited operator and the declarations of an instantiated
    module. The root wins on a name that two modules declare, because that is
    the name TLA+ resolves.
    """

    source = _copy_variable_modules(source, inherited_modules)
    operator_arities: dict[str, int] = {}
    for inherited in inherited_modules:
        operator_arities.update(
            parse_module_interface(inherited.encode("utf-8"))["operators"]
        )
    interface = parse_module_interface(source.encode("utf-8"))
    operator_arities.update(interface["operators"])
    header = re.compile(
        rf"(----\s+MODULE\s+){re.escape(contract.source_module)}(\s+----)"
    )
    rewritten, count = header.subn(r"\1Solution\2", source, count=1)
    if count != 1:
        raise ValueError("source candidate rewrite cannot find the module header")
    substitutions = sorted(
        contract.source_variables.items(),
        key=lambda item: (-len(item[0]), item[0]),
    )
    if substitutions:
        aliases = dict(substitutions)
        # A record label is not a variable. `[value |-> value]` names a field
        # on the left and reads a variable on the right, and `record.value`
        # reads a field. Renaming either one changes the shape of the record,
        # which makes the control disagree with the source it came from.
        # Exclude a name that one `.` precedes, or a label that `[` or `,`
        # opens and `|->` closes. `1..v`, `DOMAIN v |->`, `[Next]_v`, and
        # `WF_v` still read the variable.
        identifier = re.compile(
            r"(?:(?<=[\]>]_)|(?<=[WS]F_)|(?<!\w)(?<!(?<!\.)\.))(?:"
            + "|".join(re.escape(name) for name, _ in substitutions)
            + r")\b"
        )
        def rename(match: re.Match[str]) -> str:
            text, start, end = match.string, match.start(), match.end()
            opener = text[max(0, start - 4000) : start].rstrip()[-1:]
            if opener in ("[", ",") and re.match(r"\s*\|->", text[end:]):
                return match.group(0)
            return aliases[match.group(0)]

        # A TLA+ string ends on its line, so a stray quote in a comment does
        # not hide the code that follows it.
        string_literal = re.compile(r'"(?:\\.|[^"\\\n])*"')
        pieces = string_literal.split(rewritten)
        literals = string_literal.findall(rewritten)
        rendered: list[str] = []
        for index, piece in enumerate(pieces):
            rendered.append(
                identifier.sub(rename, piece)
            )
            if index < len(literals):
                rendered.append(literals[index])
        rewritten = "".join(rendered)
        rewritten = _substitute_nested_instances(
            rewritten, aliases, inherited_modules
        )
    additions = []
    for path, name in (
        (contract.source_init_operator_path, contract.init_operator),
        (contract.source_next_operator_path, contract.next_operator),
    ):
        if path and path != [name]:
            # The source may define this name for another behavior. Keep that
            # definition under a reserved name, so the control can bind it.
            if name in operator_arities:
                rewritten = re.sub(
                    rf"(?<![.!\w]){re.escape(name)}\b",
                    f"TlaAgentBenchSource{name}",
                    rewritten,
                )
            additions.append(f"{name} == {'!'.join(path)}")
    endings = list(re.finditer(r"(?m)^={4,}\s*$", rewritten))
    if not endings:
        raise ValueError("source candidate rewrite cannot find the module end")
    end = endings[-1].start()
    public_aliases = dict(
        [
            *contract.source_operators.items(),
            *contract.source_actions.items(),
        ]
    )
    for source_name, alias in public_aliases.items():
        if source_name == alias:
            continue
        arity = operator_arities.get(source_name)
        if arity is None:
            raise ValueError(
                f"source candidate rewrite cannot find operator {source_name}"
            )
        parameters = [f"p{index}" for index in range(1, arity + 1)]
        # An operator parameter such as `Op(_)` keeps its arity in the head.
        head = re.search(
            rf"(?m)^\s*{re.escape(source_name)}\s*\(((?:[^()]|\([^()]*\))*)\)\s*==",
            strip_comments_and_strings("\n".join([rewritten, *inherited_modules])),
        )
        shapes = re.findall(r"\w+\s*(\([^()]*\))?", head.group(1)) if head else []
        signature = (
            f"{alias}({', '.join(map(str.__add__, parameters, shapes or [''] * arity))})"
            if parameters
            else alias
        )
        reference = (
            f"{source_name}({', '.join(parameters)})"
            if parameters
            else source_name
        )
        additions.append(f"{signature} == {reference}")
    if additions:
        rewritten = (
            rewritten[:end].rstrip()
            + "\n\n"
            + "\n\n".join(additions)
            + "\n"
            + rewritten[end:]
        )
    return rewritten


def _symmetry_operator(
    contract: ObservableBehaviorContract,
    module: str,
) -> str | None:
    """Return the audited symmetry operator for one protocol module."""

    if module == contract.source_module:
        return contract.source_symmetry_operator
    if module == contract.wrapper_module:
        return contract.wrapper_symmetry_operator
    raise ValueError("symmetry module is not named by the contract")


def render_refinement_wrapper(
    *,
    module_name: str,
    source_module: str,
    target_module: str,
    contract: ObservableBehaviorContract,
    source_state_constraint: str | None = None,
    module_names: Mapping[str, ModuleNames] | None = None,
) -> str:
    """Generate an exhaustive source-to-target action-inclusion checker."""

    wrapper_constants = [
        *contract.constants,
        *contract.config_scope_constants,
        *contract.config_model_value_substitutions.values(),
        *(
            _operator_override_binding(name)
            for name in contract.nullary_operator_overrides
        ),
    ]
    rendered_wrapper_constants = []
    for name in wrapper_constants:
        arity = contract.parameterized_constant_arities.get(name)
        rendered_wrapper_constants.append(
            f"{name}({', '.join('_' for _ in range(arity))})"
            if arity is not None
            else name
        )
    constants = (
        f"CONSTANTS {', '.join(rendered_wrapper_constants)}\n"
        if wrapper_constants
        else ""
    )
    variables = ", ".join([*contract.variables, "behaviorViolation"])
    rendered_scope_operators = []
    for name, expression in contract.config_scope_operators.items():
        parameters = contract.config_scope_operator_parameters.get(name, [])
        signature = f"{name}({', '.join(parameters)})" if parameters else name
        rendered_scope_operators.append(f"{signature} == {expression}\n")
    scope_operators = "".join(rendered_scope_operators)
    scope_separator = "\n" if scope_operators else ""
    # Based on the source finite scope expressions commonly use the Naturals
    # interval operator (for example, ``0 .. MaxNat``).  The wrapper owns
    # these helper definitions, so it must import their standard operators
    # independently of either instantiated protocol module.
    extended_modules = list(
        dict.fromkeys(["TLC", "Naturals", *contract.config_scope_extends])
    )
    has_scope_exports = bool(contract.config_scope_exported_operators)
    scope_extends = (
        f"EXTENDS {', '.join(extended_modules)}\n"
        if scope_operators or has_scope_exports
        else ""
    )
    observable = ", ".join(contract.variables)
    def operator_reference(alias: str, module: str, *, init: bool) -> str:
        if module == contract.source_module:
            configured = (
                contract.source_init_operator_path
                if init
                else contract.source_next_operator_path
            )
        else:
            configured = (
                contract.wrapper_init_operator_path
                if init
                else contract.wrapper_next_operator_path
            )
        path = configured or [
            contract.init_operator if init else contract.next_operator
        ]
        return "!".join([alias, *map(str, path)])

    source_init = operator_reference("Source", source_module, init=True)
    target_init = operator_reference("Target", target_module, init=True)
    source_next = operator_reference("Source", source_module, init=False)
    target_next = operator_reference("Target", target_module, init=False)

    def module_constraints(
        alias: str,
        module: str,
        source_names: Sequence[str],
        wrapper_names: Sequence[str],
        *,
        primed: bool = False,
    ) -> list[str]:
        if module == contract.source_module:
            names = source_names
        elif module == contract.wrapper_module:
            names = wrapper_names
        else:
            return []
        return [
            f"({alias}!{name})'" if primed else f"{alias}!{name}"
            for name in names
        ]

    def conjunction(terms: Sequence[str]) -> str:
        if len(terms) == 1:
            return terms[0]
        return "(" + " /\\ ".join(terms) + ")"

    source_init = conjunction(
        [
            source_init,
            *module_constraints(
                "Source",
                source_module,
                contract.source_state_constraints,
                contract.wrapper_state_constraints,
            ),
        ]
    )
    target_init = conjunction(
        [
            target_init,
            *module_constraints(
                "Target",
                target_module,
                contract.source_state_constraints,
                contract.wrapper_state_constraints,
            ),
        ]
    )
    if contract.allow_stuttering:
        source_next = f"({source_next} \\/ UNCHANGED observableVars)"
        target_next = f"({target_next} \\/ UNCHANGED observableVars)"
    source_next = conjunction(
        [
            source_next,
            *module_constraints(
                "Source",
                source_module,
                contract.source_action_constraints,
                contract.wrapper_action_constraints,
            ),
            *module_constraints(
                "Source",
                source_module,
                contract.source_state_constraints,
                contract.wrapper_state_constraints,
                primed=True,
            ),
        ]
    )
    target_next = conjunction(
        [
            target_next,
            *module_constraints(
                "Target",
                target_module,
                contract.source_action_constraints,
                contract.wrapper_action_constraints,
            ),
            *module_constraints(
                "Target",
                target_module,
                contract.source_state_constraints,
                contract.wrapper_state_constraints,
                primed=True,
            ),
        ]
    )
    constraint = ""
    if contract.shared_scope_module is not None:
        constraint = (
            f"\nINSTANCE {contract.shared_scope_module}\n"
            f"    WITH "
            + ",\n        ".join(
                f"{name} <- {name}"
                for name in [
                    *contract.constants,
                    *contract.variables,
                ]
            )
            + "\n\n"
            f"BehaviorStateConstraint == "
            f"{contract.shared_scope_state_constraint}\n"
        )
    elif source_state_constraint is not None:
        constraint = f"\nBehaviorStateConstraint == Source!{source_state_constraint}\n"
    symmetry_name = _symmetry_operator(contract, source_module)
    symmetry = (
        f"\nBehaviorSymmetry == Source!{symmetry_name}\n"
        if symmetry_name is not None
        else ""
    )
    return (
        f"---- MODULE {module_name} ----\n"
        f"{scope_extends}"
        f"{constants}"
        f"VARIABLES {variables}\n\n"
        f"{scope_operators}"
        f"{scope_separator}"
        f"{_symbolic_constant_definitions(contract)}"
        f"observableVars == <<{observable}>>\n"
        f"allVars == <<{observable}, behaviorViolation>>\n\n"
        f"{_instance('Source', source_module, contract, module_names=module_names)}\n\n"
        f"{_instance('Target', target_module, contract, module_names=module_names)}\n\n"
        f"{symmetry}"
        f"Init ==\n"
        f"    /\\ {source_init}\n"
        f"    /\\ behaviorViolation = ~{target_init}\n\n"
        f"Next ==\n"
        f"    /\\ {source_next}\n"
        f"    /\\ behaviorViolation' = "
        f"(behaviorViolation \\/ ~{target_next})\n\n"
        f"Spec == Init /\\ [][Next]_allVars\n\n"
        f"BehaviorAgreement == ~behaviorViolation\n"
        f"{constraint}"
        f"====\n"
    )


def _resolved_root_module(
    path: Path,
    *,
    available_modules: Sequence[Path] = (),
) -> Module:
    """Return what SANY resolved for one module root.

    SANY resolves EXTENDS, INSTANCE substitution, and definition scope, so
    every reader follows the language rather than the shape of the module text.

    SANY resolves a module name through the search path and would silently
    prefer one file when two declare the same module. This reader refuses that
    case first, because picking one is a guess about which source is pinned.
    """

    root = path.resolve()
    candidates = [root, *(item.resolve() for item in available_modules)]
    by_name: dict[str, set[Path]] = {}
    for item in candidates:
        by_name.setdefault(item.stem, set()).add(item)
    ambiguous_modules = sorted(
        name
        for name, owners in by_name.items()
        if len({owner.read_bytes() for owner in owners}) != 1
    )
    if ambiguous_modules:
        for name in ambiguous_modules:
            rendered = ", ".join(sorted(str(item) for item in by_name[name]))
            raise ValueError(f"ambiguous reachable module {name}: {rendered}")

    search_paths = tuple(dict.fromkeys(item.parent for item in candidates))
    return read_module(root, search_paths=search_paths).root_module()


def _state_variables(module: Module, required: Sequence[str], path: Path) -> list[str]:
    """Return the complete source-reachable state-variable declaration set.

    A module that declares a variable and instantiates a module declaring the
    same name reports one variable, because the instance substitutes them.
    """

    variables = sorted(module.variables)
    missing = sorted(set(required).difference(variables))
    if missing:
        raise ValueError(
            f"module {path.name} closure omits observable variables: "
            + ", ".join(missing)
        )
    if not variables:
        raise ValueError(f"module {path.name} closure has no state variables")
    return variables


def _module_state_variables(
    path: Path,
    required: Sequence[str],
    *,
    available_modules: Sequence[Path] = (),
) -> list[str]:
    """Return the state variables that one module root reaches."""

    module = _resolved_root_module(path, available_modules=available_modules)
    return _state_variables(module, required, path)


def render_graph_wrapper(
    *,
    module_name: str,
    protocol_module: str,
    state_variables: Sequence[str],
    contract: ObservableBehaviorContract,
    state_constraint: str | None,
    module_names: Mapping[str, ModuleNames] | None = None,
) -> str:
    """Render one full-state graph wrapper for observable trace comparison."""

    wrapper_constants = [
        *contract.constants,
        *contract.config_scope_constants,
        *contract.config_model_value_substitutions.values(),
        *(
            _operator_override_binding(name)
            for name in contract.nullary_operator_overrides
        ),
    ]
    rendered_constants = []
    for name in wrapper_constants:
        arity = contract.parameterized_constant_arities.get(name)
        rendered_constants.append(
            f"{name}({', '.join('_' for _ in range(arity))})"
            if arity is not None
            else name
        )
    constants = (
        f"CONSTANTS {', '.join(rendered_constants)}\n"
        if rendered_constants
        else ""
    )
    rendered_scope_operators = []
    for name, expression in contract.config_scope_operators.items():
        parameters = contract.config_scope_operator_parameters.get(name, [])
        signature = f"{name}({', '.join(parameters)})" if parameters else name
        rendered_scope_operators.append(f"{signature} == {expression}\n")
    scope_operators = "".join(rendered_scope_operators)
    extended_modules = list(
        dict.fromkeys(["TLC", "Naturals", *contract.config_scope_extends])
    )
    scope_extends = (
        f"EXTENDS {', '.join(extended_modules)}\n"
        if scope_operators or contract.config_scope_exported_operators
        else ""
    )
    if protocol_module == contract.source_module:
        init_path = contract.source_init_operator_path
        next_path = contract.source_next_operator_path
        state_constraints = contract.source_state_constraints
        action_constraints = contract.source_action_constraints
    elif protocol_module == contract.wrapper_module:
        init_path = contract.wrapper_init_operator_path
        next_path = contract.wrapper_next_operator_path
        state_constraints = contract.wrapper_state_constraints
        action_constraints = contract.wrapper_action_constraints
    else:
        raise ValueError("graph wrapper module is not named by the contract")
    graph_variables = [
        (
            contract.source_variables.get(name, name)
            if protocol_module == contract.source_module
            else name
        )
        for name in state_variables
    ]
    if len(graph_variables) != len(set(graph_variables)):
        raise ValueError("graph state-variable aliases must be unique")
    init_ref = "!".join(["Model", *(init_path or [contract.init_operator])])
    next_ref = "!".join(["Model", *(next_path or [contract.next_operator])])
    init_terms = [init_ref, *(f"Model!{name}" for name in state_constraints)]
    next_terms = [
        next_ref,
        *(f"Model!{name}" for name in action_constraints),
        *(f"(Model!{name})'" for name in state_constraints),
    ]
    init = init_terms[0] if len(init_terms) == 1 else " /\\ ".join(init_terms)
    next_action = (
        next_terms[0] if len(next_terms) == 1 else " /\\ ".join(next_terms)
    )
    constraint = ""
    if contract.shared_scope_module is not None:
        constraint = (
            f"\nINSTANCE {contract.shared_scope_module}\n"
            f"    WITH "
            + ",\n        ".join(
                f"{name} <- {name}"
                for name in [*contract.constants, *contract.variables]
            )
            + f"\n\nBehaviorStateConstraint == "
            f"{contract.shared_scope_state_constraint}\n"
        )
    elif state_constraint is not None:
        constraint = f"\nBehaviorStateConstraint == Model!{state_constraint}\n"
    symmetry_name = _symmetry_operator(contract, protocol_module)
    symmetry = (
        f"\nBehaviorSymmetry == Model!{symmetry_name}\n"
        if symmetry_name is not None
        else ""
    )
    all_variables = ", ".join(graph_variables)
    return (
        f"---- MODULE {module_name} ----\n"
        f"{scope_extends}{constants}"
        f"VARIABLES {all_variables}\n\n"
        f"{scope_operators}"
        f"{_symbolic_constant_definitions(contract)}"
        f"graphVars == <<{all_variables}>>\n\n"
        f"{_instance('Model', protocol_module, contract, state_variables=state_variables, module_names=module_names)}\n\n"
        f"{symmetry}"
        f"GraphInit == {init}\n\n"
        f"GraphNext == {next_action}\n"
        f"{constraint}"
        f"====\n"
    )


def render_graph_config(
    finite_config: str,
    *,
    contract: ObservableBehaviorContract,
    protocol_module: str,
    state_constraint: str | None,
    module_names: Mapping[str, ModuleNames] | None = None,
) -> str:
    base = render_behavior_config(
        finite_config,
        state_constraint=(
            contract.shared_scope_state_constraint or state_constraint
        ),
        nullary_operator_overrides=contract.nullary_operator_overrides,
        module_scoped_operator_overrides=contract.module_scoped_operator_overrides,
        config_model_values=contract.config_model_values,
        declared_constants=contract.constants,
        parameterized_constant_arities=contract.parameterized_constant_arities,
        instantiated_modules=(protocol_module,),
        exported_operator_substitutions=contract.exported_operator_substitutions,
        exported_operator_reference_module=contract.source_module,
        exported_constant_substitutions=contract.exported_constant_substitutions,
        config_model_value_substitutions=contract.config_model_value_substitutions,
        config_scope_substitutions=contract.config_scope_substitutions,
        configured_behavior_substitutions=contract.configured_behavior_substitutions,
        module_names=module_names,
        symmetry_operator=(
            "BehaviorSymmetry"
            if _symmetry_operator(contract, protocol_module) is not None
            else None
        ),
        symbolic_constant_overrides=_symbolic_constant_overrides(
            contract, (protocol_module,), module_names
        ),
    )
    lines = base.splitlines()
    if lines.count("SPECIFICATION Spec") != 1 or lines.count(
        "INVARIANT BehaviorAgreement"
    ) != 1:
        raise ValueError("behavior config template changed unexpectedly")
    lines = [
        line
        for line in lines
        if line not in {"SPECIFICATION Spec", "INVARIANT BehaviorAgreement"}
    ]
    while lines and not lines[-1].strip():
        lines.pop()
    lines.extend(["", "INIT GraphInit", "NEXT GraphNext", "CHECK_DEADLOCK FALSE"])
    return "\n".join(lines) + "\n"


_CACHE = "TlaAgentBenchCache"
#: The cache writes a renamed copy of each instantiated module beside the
#: candidate modules. Submission validation reserves every name with this suffix.
GENERATED_MODULE_SUFFIX = _CACHE


def _cache_constant_definitions(work: Path, wrapper: Path, config: Path) -> None:
    """Make TLC evaluate each constant definition of an instance only once.

    TLC evaluates a constant definition once in the root module and in each
    module that the root extends. Through INSTANCE, TLC evaluates it at each
    use, so one comparison ran far slower than a direct run. A renamed copy of
    each instantiated module computes the values once at the wrapper root. A
    module-scoped override then gives each value to the original module.
    """

    files = {path.stem: path for path in work.glob("*.tla")}
    extends = {
        name: extends_references(path.read_text(encoding="utf-8")) & files.keys()
        for name, path in files.items()
    }

    def reach(name: str) -> set[str]:
        found = {name}
        for base in extends.get(name, ()):
            found |= reach(base)
        return found

    text = wrapper.read_text(encoding="utf-8")
    settings = config.read_text(encoding="utf-8")
    # TLC refuses a name on both sides of `<-`, so skip any configured name.
    bound = set(re.findall(r"\w+", strip_comments(settings)))
    definitions: list[str] = []
    overrides: dict[tuple[str, str], str] = {}
    for alias, module, substitutions in re.findall(
        r"(?ms)^(\w+) == INSTANCE (\w+)\b(.*?)(?=\n\s*\n|\n====)", text
    ):
        if module not in files or module.endswith(_CACHE):
            continue
        closure = reach(module)
        cached = [
            item
            for item in read_module(files[module], search_paths=(work,))
            .root_module()
            .definitions
            if item.arity == 0
            and item.level == 0
            and not item.local
            and item.module in closure
            and item.name.isidentifier()
            and item.name not in bound
        ]
        owners = {item.module for item in cached}
        if not owners:
            continue
        copied = {name for name in closure if reach(name) & owners}
        for name in copied:
            source = files[name].read_text(encoding="utf-8")
            body = strip_comments_and_strings(source)
            header = re.search(rf"MODULE\s+{name}\b", body)
            statement = _EXTENDS_STATEMENT.search(body)
            pieces = [source[: header.start()], f"MODULE {name}{_CACHE}"]
            if statement is None:
                pieces.append(source[header.end() :])
            else:
                pieces += [
                    source[header.end() : statement.start()],
                    re.sub(
                        r"\w+",
                        lambda word: word.group(0) + _CACHE
                        if word.group(0) in copied
                        else word.group(0),
                        source[statement.start() : statement.end()],
                    ),
                    source[statement.end() :],
                ]
            (work / f"{name}{_CACHE}.tla").write_text("".join(pieces), encoding="utf-8")
        definitions.append(f"{_CACHE}{alias} == INSTANCE {module}{_CACHE}{substitutions}")
        for item in cached:
            value = f"{_CACHE}{alias}_{item.name}"
            if overrides.setdefault((str(item.module), item.name), value) == value:
                definitions.append(f"{value} == {_CACHE}{alias}!{item.name}")
        for name, owner, target in re.findall(
            r"(\w+)\s*<-\s*\[(\w+)\]\s*(\w+)", strip_comments(settings)
        ):
            if owner in copied:
                overrides[(owner + _CACHE, name)] = target
    if not definitions:
        return
    end = list(re.finditer(r"(?m)^={4,}\s*$", text))[-1].start()
    wrapper.write_text(
        text[:end] + "\n" + "\n\n".join(definitions) + "\n" + text[end:],
        encoding="utf-8",
    )
    config.write_text(
        settings.rstrip("\n")
        + "\n\nCONSTANTS\n"
        + "".join(
            f"    {name} <- [{owner}] {value}\n"
            for (owner, name), value in sorted(overrides.items())
        ),
        encoding="utf-8",
    )


def _extract_full_graph(
    *,
    toolchain: _Toolchain,
    work: Path,
    module_name: str,
    protocol_module: str,
    state_variables: Sequence[str],
    contract: ObservableBehaviorContract,
    finite_config: str,
    state_constraint: str | None,
    timeout_seconds: int,
    workers: int,
    module_names: Mapping[str, ModuleNames] | None = None,
    states_only: bool = False,
) -> tuple[RawGraph | None, dict[str, Any]]:
    wrapper = work / f"{module_name}.tla"
    config = work / f"{module_name}.cfg"
    graph_name = f"{module_name}.{'dump' if states_only else 'dot'}"
    wrapper.write_text(
        render_graph_wrapper(
            module_name=module_name,
            protocol_module=protocol_module,
            state_variables=state_variables,
            contract=contract,
            state_constraint=state_constraint,
            module_names=module_names,
        ),
        encoding="utf-8",
    )
    config.write_text(
        render_graph_config(
            finite_config,
            contract=contract,
            protocol_module=protocol_module,
            state_constraint=state_constraint,
            module_names=module_names,
        ),
        encoding="utf-8",
    )
    _cache_constant_definitions(work, wrapper, config)
    sany = toolchain.sany(wrapper.name, work, timeout=min(60, timeout_seconds))
    sany_ok = sany_succeeded(sany)
    summary: dict[str, Any] = {
        "sany": _process_summary(sany, passed=sany_ok, work=work),
        "tlc": None,
        "verdict": "infrastructure_error",
    }
    if not sany_ok:
        return None, summary
    tlc = toolchain.tlc(
        wrapper.name,
        work,
        config.name,
        timeout_seconds,
        workers=workers,
        check_deadlocks=False,
        dump_graph=None if states_only else graph_name,
        dump_states=graph_name if states_only else None,
    )
    tlc_ok = tlc.exit_code == 0 and not tlc.timed_out
    summary["tlc"] = _process_summary(tlc, passed=tlc_ok, work=work)
    if not tlc_ok:
        resource_limit = (
            "timeout_seconds" if tlc.timed_out else _resource_exhaustion(tlc)
        )
        summary["verdict"] = (
            "resource_limit"
            if resource_limit is not None
            else "infrastructure_error"
        )
        if resource_limit is not None:
            summary["resource_limit"] = resource_limit
        return None, summary
    graph_path = work / graph_name
    if not graph_path.is_file():
        summary["verdict"] = "infrastructure_error"
        return None, summary
    if states_only:
        # A curator check reads only the reachable states, so it takes the
        # plain state dump, which has no edges and no size cap. The caller
        # streams the file while the work directory exists.
        summary["verdict"] = "pass"
        summary["state_dump"] = graph_path
        return None, summary
    graph_bytes = graph_path.stat().st_size
    if graph_bytes > _MAX_GRAPH_BYTES:
        summary["verdict"] = "resource_limit"
        summary["resource_limit"] = "max_graph_bytes"
        summary["graph_bytes"] = graph_bytes
        summary["max_graph_bytes"] = _MAX_GRAPH_BYTES
        return None, summary
    try:
        graph = parse_dot_graph(graph_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        summary["verdict"] = "infrastructure_error"
        return None, summary
    if tlc.distinct_states is not None and len(graph.states) != tlc.distinct_states:
        summary["verdict"] = "infrastructure_error"
        return None, summary
    summary["verdict"] = "pass"
    summary["graph"] = {
        "states": len(graph.states),
        "initial_states": len(graph.initial),
        "edges": len(graph.edges),
        "state_variables": list(state_variables),
    }
    return graph, summary


def _classify_tlc(
    result: ProcessResult,
) -> Literal[
    "pass", "behavior_mismatch", "resource_limit", "infrastructure_error"
]:
    if result.timed_out:
        return "resource_limit"
    if _resource_exhaustion(result) is not None:
        return "resource_limit"
    if result.exit_code == 0:
        return "pass"
    output = result.stdout + "\n" + result.stderr
    if _BEHAVIOR_VIOLATION.search(output) or _BEHAVIOR_VALUE_MISMATCH.search(
        output
    ):
        return "behavior_mismatch"
    return "infrastructure_error"


def _check_summary(result: ProcessResult, work: Path) -> dict[str, Any]:
    verdict = _classify_tlc(result)
    summary = {
        "verdict": verdict,
        **_process_summary(result, passed=verdict == "pass", work=work),
    }
    resource_limit = (
        "timeout_seconds" if result.timed_out else _resource_exhaustion(result)
    )
    if resource_limit is not None:
        summary["resource_limit"] = resource_limit
    return summary


def _trace_inclusion_verdict(
    inclusion: Mapping[str, Any],
) -> Literal[
    "pass", "behavior_mismatch", "resource_limit", "infrastructure_error"
]:
    """Convert one trace-inclusion result to a behavior verdict."""

    if inclusion.get("complete") is True:
        return "pass" if inclusion.get("included") is True else "behavior_mismatch"
    if inclusion.get("resource_limit") is not None:
        return "resource_limit"
    return "infrastructure_error"


def _isolated_run(
    *,
    toolchain: _Toolchain,
    work: Path,
    module_name: str,
    protocol_module: str,
    state_variables: Sequence[str],
    contract: ObservableBehaviorContract,
    finite_config: str,
    state_constraint: str | None,
    timeout_seconds: int,
    workers: int,
    module_names: Mapping[str, ModuleNames] | None,
) -> dict[str, Any]:
    """Run one compared module alone in a graph wrapper.

    The run uses the contract's initial predicate and next-state action for
    this module, the finite configuration of the comparison, and the state
    constraint, symmetry operator, and bindings that the contract gives for
    this module. It checks no property.
    """

    try:
        wrapper = render_graph_wrapper(
            module_name=module_name,
            protocol_module=protocol_module,
            state_variables=state_variables,
            contract=contract,
            state_constraint=state_constraint,
            module_names=module_names,
        )
        config = render_graph_config(
            finite_config,
            contract=contract,
            protocol_module=protocol_module,
            state_constraint=state_constraint,
            module_names=module_names,
        )
    except ValueError:
        return {"outcome": "not_run"}
    wrapper_path = work / f"{module_name}.tla"
    config_path = work / f"{module_name}.cfg"
    wrapper_path.write_text(wrapper, encoding="utf-8")
    config_path.write_text(config, encoding="utf-8")
    # The comparison caches constant definitions this way, so the isolated
    # run evaluates the module under the same TLC cost.
    try:
        _cache_constant_definitions(work, wrapper_path, config_path)
    except (OSError, ValueError):
        return {"outcome": "not_run"}
    sany = toolchain.sany(
        f"{module_name}.tla", work, timeout=min(60, timeout_seconds)
    )
    if not sany_succeeded(sany):
        return {
            "outcome": "not_run",
            "sany": _process_summary(sany, passed=False, work=work),
        }
    tlc = toolchain.tlc(
        f"{module_name}.tla",
        work,
        f"{module_name}.cfg",
        timeout_seconds,
        workers=workers,
        check_deadlocks=False,
    )
    shutil.rmtree(work / "states", ignore_errors=True)
    if tlc.timed_out or _resource_exhaustion(tlc) is not None:
        outcome = "resource_limit"
    elif tlc.exit_code == 0:
        outcome = "pass"
    elif tlc.exit_code in _SPECIFICATION_FAULT_EXITS or (
        tlc.exit_code == _TLC_GENERAL_ERROR
        and _TLC_EVALUATION_TRACE in tlc.stdout + "\n" + tlc.stderr
    ):
        outcome = "specification_fault"
    else:
        outcome = "tool_failure"
    return {
        "outcome": outcome,
        "tlc": _process_summary(tlc, passed=outcome == "pass", work=work),
    }


def _isolate_failure(
    *,
    toolchain: _Toolchain,
    work: Path,
    contract: ObservableBehaviorContract,
    finite_config: str,
    source_variables: Sequence[str],
    wrapper_variables: Sequence[str],
    timeout_seconds: int,
    workers: int,
    module_names: Mapping[str, ModuleNames] | None,
) -> dict[str, Any]:
    """Decide whether an unrecognized comparison failure belongs to the candidate.

    The candidate runs alone first. Only when that run stops with a
    specification fault does the source run alone in the same kind of
    wrapper. If the source run passes, the candidate fails on its own under
    the comparison scope, and the failure counts against the candidate. Any
    other result leaves the cause open, and the comparison stays an
    infrastructure error.

    The isolated runs do not reproduce the comparison failure. Each run also
    uses the state constraint, symmetry operator, and bindings that the
    contract gives for its own module, so the two runs can differ in more
    than the protocol module.
    """

    common = dict(
        toolchain=toolchain,
        work=work,
        contract=contract,
        finite_config=finite_config,
        timeout_seconds=timeout_seconds,
        workers=workers,
        module_names=module_names,
    )
    # The comparison binds a candidate state-label alias to the source
    # literal. That rewrite belongs to the evaluator, so the candidate runs
    # alone as written, without it.
    candidate_contract = contract
    if getattr(contract, "symbolic_constant_bindings", None):
        candidate_contract = contract.model_copy(
            update={"symbolic_constant_bindings": {}}
        )
    candidate = _isolated_run(
        module_name=_CANDIDATE_ALONE_WRAPPER,
        protocol_module=contract.wrapper_module,
        state_variables=wrapper_variables,
        state_constraint=contract.wrapper_state_constraint,
        **{**common, "contract": candidate_contract},
    )
    source: dict[str, Any] | None = None
    responsible: str | None = None
    if candidate["outcome"] == "specification_fault":
        source = _isolated_run(
            module_name=_SOURCE_ALONE_WRAPPER,
            protocol_module=contract.source_module,
            state_variables=source_variables,
            state_constraint=contract.source_state_constraint,
            **common,
        )
        if source["outcome"] == "pass":
            responsible = "candidate"
    return {
        "method": "isolated_module_runs",
        "candidate_alone": candidate,
        "source_alone": source,
        "responsible": responsible,
    }


def _safe_package_file(path: Path, root: Path, *, label: str) -> Path:
    wrapper = path if path.is_absolute() else root / path
    if wrapper.is_symlink():
        raise ValueError(f"{label} must be a regular, non-symlink file")
    resolved = wrapper.resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"{label} must be inside the task package") from exc
    if not resolved.is_file():
        raise ValueError(f"{label} must be a regular, non-symlink file")
    return resolved


def evaluate_task_behavior(
    manifest_path: Path,
    wrapper_root: Path,
    contract_path: Path,
    finite_config_path: Path,
    toolchain: _Toolchain,
    *,
    package_root: Path | None = None,
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
    workers: int = 1,
    graph_sink: Callable[[str, Path | None], None] | None = None,
) -> dict[str, Any]:
    """Compare finite source and wrapper behavior in both directions.

    This prototype establishes equality of the complete contract state vector
    under a finite TLC configuration. It intentionally does not issue an
    official benchmark verdict.

    A curator check can pass ``graph_sink`` to read the reachable source
    states. The call then writes only a plain TLC state dump of the source,
    gives the dump path to the sink under the name ``source`` while the file
    exists, and returns without a comparison verdict.
    """

    _validate_timeout(timeout_seconds)
    if workers < 1:
        raise ValueError("workers must be positive")
    root = (package_root or package_root_from_manifest(manifest_path)).resolve()
    task, _ = validate_intake_task(manifest_path, package_root=root)
    if task.curator_status not in PROMPT_READY_STATUSES:
        raise ValueError("behavior comparison requires a prompt-ready task")
    attestation = _jar_attestation(toolchain)
    contract_file = _safe_package_file(contract_path, root, label="contract")
    config_file = _safe_package_file(finite_config_path, root, label="finite config")
    contract = load_behavior_contract(root, contract_file)
    validate_symmetry_config(
        config_file.read_text(encoding="utf-8"),
        contract,
    )
    small_configurations = [
        configuration
        for configuration in task.configurations
        if configuration.kind == "small"
    ]
    if len(small_configurations) > 1:
        raise ValueError("behavior comparison requires one small configuration")
    if small_configurations:
        public_config_file = _safe_package_file(
            root / small_configurations[0].config,
            root,
            label="public finite config",
        )
        validate_symmetry_config(
            public_config_file.read_text(encoding="utf-8"),
            contract,
        )
    elif contract.wrapper_symmetry_operator is not None:
        raise ValueError("behavior symmetry requires one small configuration")
    scope_file: Path | None = None
    if contract.shared_scope_module is not None:
        scope_file = _safe_package_file(
            contract_file.parent / f"{contract.shared_scope_module}.tla",
            root,
            label="shared scope module",
        )

    wrapper_root = wrapper_root.resolve()
    wrapper_files = _wrapper_files(wrapper_root)
    expected_solution = wrapper_root / f"{contract.wrapper_module}.tla"
    solutions = [
        path
        for path in wrapper_files
        if path.name == f"{contract.wrapper_module}.tla"
    ]
    if len(solutions) != 1 or solutions[0] != expected_solution:
        raise ValueError(
            f"wrapper must contain exactly one top-level "
            f"{contract.wrapper_module}.tla"
        )

    module_files = _imported_module_files(task, root)
    source_matches = [
        path
        for path, relative in module_files
        if PurePosixPath(relative).name == f"{contract.source_module}.tla"
    ]
    if len(source_matches) != 1:
        raise ValueError("source module must resolve to exactly one source file")
    wrapper_modules = [
        (path, path.relative_to(wrapper_root).as_posix())
        for path in wrapper_files
        if path.suffix == ".tla"
    ]
    imported_paths = [path for path, _ in module_files]
    wrapper_paths = [path for path, _ in wrapper_modules]
    source_variable_names = contract.source_variable_names()
    source_root = _resolved_root_module(
        source_matches[0], available_modules=imported_paths
    )
    wrapper_root_module = _resolved_root_module(
        expected_solution,
        available_modules=[*wrapper_paths, *imported_paths],
    )
    source_variables = _state_variables(
        source_root, source_variable_names, source_matches[0]
    )
    wrapper_variables = _state_variables(
        wrapper_root_module, contract.variables, expected_solution
    )
    # The source and the candidate may bind one model-valued name in different
    # ways. Read both, so a declared constant takes an INSTANCE substitution
    # and a defined operator takes a module-scoped TLC override.
    module_names = {
        contract.source_module: ModuleNames.of(source_root),
        contract.wrapper_module: ModuleNames.of(wrapper_root_module),
    }
    symbolic_bindings = derive_symbolic_constant_bindings(
        contract,
        source_module=source_root,
        candidate_module=wrapper_root_module,
        source_texts=[
            path.read_text(encoding="utf-8") for path, _ in module_files
        ],
        candidate_texts=[
            path.read_text(encoding="utf-8") for path, _ in wrapper_modules
        ],
    )
    if symbolic_bindings:
        contract = ObservableBehaviorContract.model_validate(
            {
                **contract.model_dump(mode="json"),
                "symbolic_constant_bindings": symbolic_bindings,
            }
        )
    auxiliary_projection = graph_sink is not None or (
        set(source_variables) != set(source_variable_names)
        or set(wrapper_variables) != set(contract.variables)
    )
    directions = (
        (
            "source_behavior_in_candidate",
            _SOURCE_TO_CANDIDATE_WRAPPER,
            contract.source_module,
            contract.wrapper_module,
            contract.source_state_constraint,
        ),
        (
            "candidate_behavior_in_source",
            _CANDIDATE_TO_SOURCE_WRAPPER,
            contract.wrapper_module,
            contract.source_module,
            contract.wrapper_state_constraint,
        ),
    )
    checks: dict[str, dict[str, Any]] = {}
    finite_config = config_file.read_text(encoding="utf-8")

    with tempfile.TemporaryDirectory(
        prefix=f"tlabench-behavior-{task.task_id}-"
    ) as raw:
        work = Path(raw)
        # A candidate can include a task-supplied public dependency. The flat
        # copy skips a duplicate only when its bytes match the imported file.
        # It rejects a changed copy as an ambiguous module.
        copied = _copy_behavior_modules(module_files, wrapper_modules, work)
        wrapper_names = {
            PurePosixPath(relative).name for _, relative in wrapper_modules
        }
        if scope_file is not None:
            if scope_file.name in copied or scope_file.name in wrapper_names:
                raise ValueError(
                    "shared scope module collides with an imported or wrapper "
                    f"module: {scope_file.name}"
                )
            _copy_flat([(scope_file, scope_file.name)], work)
        source_filename = f"{contract.source_module}.tla"
        if source_filename not in copied:
            raise ValueError(
                f"source module is not present in imported files: {source_filename}"
            )

        if auxiliary_projection:
            source_graph, source_graph_result = _extract_full_graph(
                states_only=graph_sink is not None,
                toolchain=toolchain,
                work=work,
                module_name=_SOURCE_GRAPH_WRAPPER,
                protocol_module=contract.source_module,
                state_variables=source_variables,
                contract=contract,
                finite_config=finite_config,
                state_constraint=contract.source_state_constraint,
                timeout_seconds=timeout_seconds,
                workers=workers,
                module_names=module_names,
            )
            if graph_sink is not None:
                graph_sink("source", source_graph_result.pop("state_dump", None))
                return {
                    "schema_version": "1.0",
                    "kind": "source_observable_graph",
                    "task_id": task.task_id,
                    "source_graph": source_graph_result,
                }
            wrapper_graph, wrapper_graph_result = _extract_full_graph(
                toolchain=toolchain,
                work=work,
                module_name=_CANDIDATE_GRAPH_WRAPPER,
                protocol_module=contract.wrapper_module,
                state_variables=wrapper_variables,
                contract=contract,
                finite_config=finite_config,
                state_constraint=contract.wrapper_state_constraint,
                timeout_seconds=timeout_seconds,
                workers=workers,
                module_names=module_names,
            )
            graph_pairs = (
                (
                    "source_behavior_in_candidate",
                    source_graph,
                    wrapper_graph,
                    source_graph_result,
                    wrapper_graph_result,
                ),
                (
                    "candidate_behavior_in_source",
                    wrapper_graph,
                    source_graph,
                    wrapper_graph_result,
                    source_graph_result,
                ),
            )
            for check_name, source_graph, target_graph, source_result, target_result in graph_pairs:
                check: dict[str, Any] = {
                    "method": "finite_observable_trace_language_inclusion",
                    "source_graph": source_result,
                    "target_graph": target_result,
                    "verdict": "infrastructure_error",
                    "passed": False,
                }
                if source_graph is not None and target_graph is not None:
                    inclusion = observable_trace_inclusion(
                        source_graph,
                        target_graph,
                        contract.variables,
                        allow_stuttering=contract.allow_stuttering,
                        max_product_states=(
                            SCORED_EVALUATOR_PROFILE.max_product_states
                        ),
                    )
                    check["trace_inclusion"] = inclusion
                    check["verdict"] = _trace_inclusion_verdict(inclusion)
                    check["passed"] = check["verdict"] == "pass"
                elif "resource_limit" in {
                    source_result.get("verdict"),
                    target_result.get("verdict"),
                }:
                    check["verdict"] = "resource_limit"
                checks[check_name] = check
        else:
            for check_name, wrapper_name, source, target, constraint in directions:
                wrapper_file = work / f"{wrapper_name}.tla"
                wrapper_file.write_text(
                    render_refinement_wrapper(
                        module_name=wrapper_name,
                        source_module=source,
                        target_module=target,
                        contract=contract,
                        source_state_constraint=constraint,
                        module_names=module_names,
                    ),
                    encoding="utf-8",
                )
                cfg_name = f"{wrapper_name}.cfg"
                (work / cfg_name).write_text(
                    render_behavior_config(
                        finite_config,
                        state_constraint=(
                            contract.shared_scope_state_constraint or constraint
                        ),
                        nullary_operator_overrides=(
                            contract.nullary_operator_overrides
                        ),
                        module_scoped_operator_overrides=(
                            contract.module_scoped_operator_overrides
                        ),
                        config_model_values=contract.config_model_values,
                        declared_constants=contract.constants,
                        parameterized_constant_arities=(
                            contract.parameterized_constant_arities
                        ),
                        instantiated_modules=(
                            contract.source_module,
                            contract.wrapper_module,
                        ),
                        exported_operator_substitutions=(
                            contract.exported_operator_substitutions
                        ),
                        exported_operator_reference_module=(
                            contract.source_module
                        ),
                        exported_constant_substitutions=(
                            contract.exported_constant_substitutions
                        ),
                        config_model_value_substitutions=(
                            contract.config_model_value_substitutions
                        ),
                        config_scope_substitutions=(
                            contract.config_scope_substitutions
                        ),
                        configured_behavior_substitutions=(
                            contract.configured_behavior_substitutions
                        ),
                        module_names=module_names,
                        symmetry_operator=(
                            "BehaviorSymmetry"
                            if _symmetry_operator(contract, source) is not None
                            else None
                        ),
                        symbolic_constant_overrides=(
                            _symbolic_constant_overrides(
                                contract,
                                (contract.source_module, contract.wrapper_module),
                                module_names,
                            )
                        ),
                    ),
                    encoding="utf-8",
                )
                _cache_constant_definitions(work, wrapper_file, work / cfg_name)
                sany = toolchain.sany(
                    wrapper_file.name, work, timeout=min(60, timeout_seconds)
                )
                sany_ok = sany_succeeded(sany)
                check = {
                    "sany": _process_summary(sany, passed=sany_ok, work=work),
                    "tlc": None,
                    "verdict": "infrastructure_error",
                    "passed": False,
                }
                if sany_ok:
                    tlc = toolchain.tlc(
                        wrapper_file.name,
                        work,
                        cfg_name,
                        timeout_seconds,
                        workers=workers,
                        check_deadlocks=False,
                    )
                    check["tlc"] = _check_summary(tlc, work)
                    check["verdict"] = check["tlc"]["verdict"]
                    check["passed"] = check["verdict"] == "pass"
                    # TLC keeps its state queue in `states/`. A direction that
                    # stops at a limit can leave it large enough to fill the
                    # container's temporary space before the next direction.
                    shutil.rmtree(work / "states", ignore_errors=True)
                checks[check_name] = check

        # A failure that the classifier does not recognize does not name the
        # module that caused it. `_isolate_failure` decides whether the
        # candidate fails on its own. Otherwise the comparison stays an
        # infrastructure error.
        unresolved = [
            name
            for name, check in checks.items()
            if check["verdict"] == "infrastructure_error"
        ]
        if unresolved:
            attribution = _isolate_failure(
                toolchain=toolchain,
                work=work,
                contract=contract,
                finite_config=finite_config,
                source_variables=source_variables,
                wrapper_variables=wrapper_variables,
                timeout_seconds=timeout_seconds,
                workers=workers,
                module_names=module_names,
            )
            for name in unresolved:
                checks[name]["attribution"] = attribution
                if attribution["responsible"] == "candidate":
                    checks[name]["verdict"] = "candidate_fault"
                    checks[name]["passed"] = False

    behavior_pass = all(check["passed"] for check in checks.values())
    behavior_comparison_succeeded = all(
        check["verdict"] in {"pass", "behavior_mismatch"} for check in checks.values()
    )
    return {
        "schema_version": "1.0",
        "kind": "bounded_bidirectional_behavior_refinement_prototype",
        "diagnostic_only": True,
        "official_pass": None,
        "behavior_pass": behavior_pass if behavior_comparison_succeeded else None,
        "behavior_equivalence_assessed": behavior_comparison_succeeded,
        "task_id": task.task_id,
        "contract": contract.model_dump(mode="json"),
        "toolchain": attestation,
        "finite_config": config_file.relative_to(root).as_posix(),
        "comparison_method": (
            "finite_observable_trace_language_inclusion"
            if auxiliary_projection
            else "shared_complete_state_monitor"
        ),
        "state_variables": {
            "source": source_variables,
            "wrapper": wrapper_variables,
            "observable": contract.variables,
        },
        "checks": checks,
        "limitations": [
            "Auxiliary state is supported by finite full-graph exhaustion and exact powerset trace inclusion over the declared observable projection.",
            "The verdict covers only finite, exhaustive safety behavior under the supplied TLC constants and optional source state constraints.",
            "Liveness, fairness sensitivity, and additional configurations remain outside this comparison.",
            "A behavior pass from this prototype is a required record. It is not an official benchmark pass.",
        ],
    }
