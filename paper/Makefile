# Build the ICLR 2027 submission PDF.
# The NeurIPS 2026 workshop version is frozen at the git tag
# `neurips-workshop-paper`.

MAIN := main
LATEXMK_FLAGS := -pdf -interaction=nonstopmode -halt-on-error
EFFECTIVENESS_FIGURE := figures/agent-pass-rates.pdf
FAILURE_FIGURE := figures/failure-endings.pdf
CHECK_FIGURE := figures/check-survival.pdf
FAMILY_FIGURE := figures/protocol-families.pdf
OVERLAP_FIGURE := figures/task-overlap.pdf
CONFIRMATION_FIGURE := figures/confirmation.pdf
CONFIRMATION_RESULTS := records/rq3-repeat-results.json
ANALYSIS := $(wildcard ../src/data_analysis/*.py)
RUN_RECORD := records/clean-evaluation-runs.json
GLM_RUN_RECORD := records/glm53/evaluation-runs.json
INVENTORY_TABLE := tables/source-inventory.tex
FAMILY_TABLE := tables/task-families.tex
MANIFESTS := $(wildcard ../dataset/tasks/*/hidden-eval-data/manifest.yaml)
DATASET_METADATA := ../dataset/metadata.yaml
PANEL_STYLE := ../docs/assets/figure-style.tex
DATASET_FIGURE := ../docs/assets/dataset-pipeline.pdf
EVALUATION_FIGURE := ../docs/assets/evaluation-flow.pdf
RESULT_MACROS := records/results-macros.tex
TASK_SET := records/eval-task-set.json
MACRO_INPUTS := records/clean-evaluation-audit.json \
	records/clean-task-mix-findings.json \
	records/clean-agent-behavior-insights.json \
	$(RUN_RECORD) \
	$(GLM_RUN_RECORD) \
	records/clean-agent-process.json \
	records/clean-candidate-structure.json \
	records/reference-calibration.json \
	records/behavior-control-calibration.json \
	records/rq3-repeat-results.json

.PHONY: pdf watch figures tables clean

# `make` with no target opens the PDF and then watches the sources.
.DEFAULT_GOAL := watch

pdf: figures tables $(RESULT_MACROS)
	latexmk $(LATEXMK_FLAGS) $(MAIN).tex

# Build the PDF one time, open it in the default viewer, then rebuild it after
# each change to a source file. Stop the watcher with Ctrl-C.
watch: figures tables $(RESULT_MACROS)
	latexmk $(LATEXMK_FLAGS) -pvc -view=pdf $(MAIN).tex

# The two panel copies keep paper/ self-contained for a submission archive.
# ICLR wants one PDF with the appendix after the references.
DATASET_FIGURE_COPY := figures/dataset-pipeline.pdf
EVALUATION_FIGURE_COPY := figures/evaluation-flow.pdf

figures: $(EFFECTIVENESS_FIGURE) $(FAILURE_FIGURE) $(CHECK_FIGURE) $(FAMILY_FIGURE) \
	$(OVERLAP_FIGURE) $(CONFIRMATION_FIGURE) $(DATASET_FIGURE_COPY) \
	$(EVALUATION_FIGURE_COPY)

$(DATASET_FIGURE_COPY): $(DATASET_FIGURE)
	cp $< $@

$(EVALUATION_FIGURE_COPY): $(EVALUATION_FIGURE)
	cp $< $@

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

$(EFFECTIVENESS_FIGURE): $(ANALYSIS) $(RUN_RECORD) $(GLM_RUN_RECORD)
	uv run --extra paper tlaanalysis figure-effectiveness \
		--runs $(RUN_RECORD) \
		--supplemental-runs $(GLM_RUN_RECORD) \
		--output $(EFFECTIVENESS_FIGURE)

$(FAILURE_FIGURE): $(ANALYSIS) $(RUN_RECORD) $(GLM_RUN_RECORD)
	uv run --extra paper tlaanalysis figure-failure-endings \
		--runs $(RUN_RECORD) \
		--supplemental-runs $(GLM_RUN_RECORD) \
		--output $(FAILURE_FIGURE)

$(CHECK_FIGURE): $(ANALYSIS) $(RUN_RECORD) $(GLM_RUN_RECORD)
	uv run --extra paper tlaanalysis figure-check-survival \
		--runs $(RUN_RECORD) \
		--supplemental-runs $(GLM_RUN_RECORD) \
		--output $(CHECK_FIGURE)

$(FAMILY_FIGURE): $(ANALYSIS) $(RUN_RECORD) $(GLM_RUN_RECORD)
	uv run --extra paper tlaanalysis figure-families \
		--runs $(RUN_RECORD) \
		--supplemental-runs $(GLM_RUN_RECORD) \
		--output $(FAMILY_FIGURE)

$(OVERLAP_FIGURE): $(ANALYSIS) $(RUN_RECORD) $(GLM_RUN_RECORD)
	uv run --extra paper tlaanalysis figure-overlap \
		--runs $(RUN_RECORD) \
		--supplemental-runs $(GLM_RUN_RECORD) \
		--output $(OVERLAP_FIGURE)

$(CONFIRMATION_FIGURE): $(ANALYSIS) $(CONFIRMATION_RESULTS)
	uv run --extra paper tlaanalysis figure-confirmation \
		--results $(CONFIRMATION_RESULTS) \
		--output $(CONFIRMATION_FIGURE)

# One command writes both source tables. Make 3.81 has no grouped target, so
# the second table takes the first as its prerequisite.
$(INVENTORY_TABLE): $(ANALYSIS) $(MANIFESTS) $(DATASET_METADATA) $(TASK_SET)
	cd .. && uv run tlaanalysis tables \
		--task-set paper/$(TASK_SET)

$(FAMILY_TABLE): $(INVENTORY_TABLE)

$(RESULT_MACROS): $(ANALYSIS) $(MACRO_INPUTS)
	cd .. && uv run tlaanalysis macros

clean:
	latexmk -C
	rm -f $(MAIN).bbl
