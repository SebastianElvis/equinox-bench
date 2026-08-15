# Build the NeurIPS 2026 workshop submission PDF.

MAIN := main
LATEXMK_FLAGS := -pdf -interaction=nonstopmode -halt-on-error
EFFECTIVENESS_FIGURE := figures/effectiveness-efficiency.pdf
ANALYSIS := $(wildcard ../src/data_analysis/*.py)
EFFECTIVENESS_DATA := records/clean-evaluation-runs.json
SUBMISSION_DATA := records/clean-agent-submissions.json
STRUCTURE_DATA := records/clean-candidate-structure.json
FAMILY_FIGURE := figures/protocol-families.pdf
OVERLAP_FIGURE := figures/task-overlap.pdf
RQ3_FIGURE := figures/rq3-budget-and-checks.pdf
INVENTORY_TABLE := tables/source-inventory.tex
FAMILY_TABLE := tables/task-families.tex
MANIFESTS := $(wildcard ../dataset/tasks/*/hidden-eval-data/manifest.yaml)
INTERFACES := $(wildcard ../dataset/tasks/*/task-input/interface.yaml)
DATASET_METADATA := ../dataset/metadata.yaml
CHECK_FIGURE := ../docs/assets/check-results.pdf
CHECK_SOURCE := ../docs/assets/check-results.tex
PANEL_STYLE := ../docs/assets/figure-style.tex
DATASET_FIGURE := ../docs/assets/dataset-pipeline.pdf
EVALUATION_FIGURE := ../docs/assets/evaluation-flow.pdf
RESULT_MACROS := records/results-macros.tex
RESULT_MACRO_DATA := records/clean-evaluation-audit.json \
	records/clean-evaluation-summary.json \
	records/clean-evaluation-runs.json \
	records/clean-task-mix-findings.json \
	records/clean-agent-behavior-insights.json \
	records/clean-agent-process.json \
	$(STRUCTURE_DATA) \
	records/reference-calibration.json \
	records/behavior-control-calibration.json

.PHONY: pdf watch figures tables clean

# `make` with no target opens the PDF and then watches the sources.
.DEFAULT_GOAL := watch

pdf: figures tables
	latexmk $(LATEXMK_FLAGS) $(MAIN).tex

# Build the PDF one time, open it in the default viewer, then rebuild it after
# each change to a source file. Stop the watcher with Ctrl-C.
watch: figures tables
	latexmk $(LATEXMK_FLAGS) -pvc -view=pdf $(MAIN).tex

figures: $(EFFECTIVENESS_FIGURE) $(FAMILY_FIGURE) $(OVERLAP_FIGURE) \
	$(RQ3_FIGURE) $(CHECK_FIGURE) $(DATASET_FIGURE) $(EVALUATION_FIGURE)

tables: $(INVENTORY_TABLE) $(FAMILY_TABLE)

# Both Figure 1 panels input figure-style.tex by name, so pdflatex must run
# inside docs/assets.
$(DATASET_FIGURE): ../docs/assets/dataset-pipeline.tex $(PANEL_STYLE)
	cd ../docs/assets && pdflatex -interaction=nonstopmode -halt-on-error \
		dataset-pipeline.tex
	rm -f ../docs/assets/dataset-pipeline.aux ../docs/assets/dataset-pipeline.log

$(EVALUATION_FIGURE): ../docs/assets/evaluation-flow.tex $(PANEL_STYLE)
	cd ../docs/assets && pdflatex -interaction=nonstopmode -halt-on-error \
		evaluation-flow.tex
	rm -f ../docs/assets/evaluation-flow.aux ../docs/assets/evaluation-flow.log

$(EFFECTIVENESS_FIGURE): $(ANALYSIS) $(EFFECTIVENESS_DATA)
	uv run --extra paper tlaanalysis figure-effectiveness \
		--runs $(EFFECTIVENESS_DATA) \
		--output $(EFFECTIVENESS_FIGURE)

$(FAMILY_FIGURE): $(ANALYSIS) $(EFFECTIVENESS_DATA)
	uv run --extra paper tlaanalysis figure-families \
		--runs $(EFFECTIVENESS_DATA) \
		--output $(FAMILY_FIGURE)

$(OVERLAP_FIGURE): $(ANALYSIS) $(EFFECTIVENESS_DATA)
	uv run --extra paper tlaanalysis figure-overlap \
		--runs $(EFFECTIVENESS_DATA) \
		--output $(OVERLAP_FIGURE)

$(RQ3_FIGURE): $(ANALYSIS) $(EFFECTIVENESS_DATA)
	uv run --extra paper tlaanalysis figure-rq3 \
		--runs $(EFFECTIVENESS_DATA) \
		--output $(RQ3_FIGURE)

# One command writes both source tables. Make 3.81 has no grouped target, so
# the second table takes the first as its prerequisite.
$(INVENTORY_TABLE): $(ANALYSIS) $(MANIFESTS) $(DATASET_METADATA)
	cd .. && uv run tlaanalysis tables

$(FAMILY_TABLE): $(INVENTORY_TABLE)

$(STRUCTURE_DATA): $(ANALYSIS) $(SUBMISSION_DATA) $(EFFECTIVENESS_DATA) \
	$(INTERFACES)
	cd .. && uv run tlaanalysis candidate-structure \
		paper/$(SUBMISSION_DATA) paper/$(EFFECTIVENESS_DATA) \
		--task-root dataset/tasks \
		--output paper/$(STRUCTURE_DATA)

$(RESULT_MACROS): $(ANALYSIS) $(RESULT_MACRO_DATA)
	cd .. && uv run tlaanalysis macros

$(CHECK_FIGURE): $(CHECK_SOURCE) $(RESULT_MACROS)
	cd .. && pdflatex -interaction=nonstopmode -halt-on-error \
		-output-directory=docs/assets docs/assets/check-results.tex
	rm -f ../docs/assets/check-results.aux ../docs/assets/check-results.log

clean:
	latexmk -C
	rm -f $(MAIN).bbl
