# Build the NeurIPS 2026 workshop submission PDF.

MAIN := main
LATEXMK_FLAGS := -pdf -interaction=nonstopmode -halt-on-error
EFFECTIVENESS_FIGURE := figures/effectiveness-efficiency.pdf
CHECK_FIGURE := figures/check-survival.pdf
FAMILY_FIGURE := figures/protocol-families.pdf
OVERLAP_FIGURE := figures/task-overlap.pdf
RQ3_FIGURE := figures/rq3-repeat-robustness.pdf
ANALYSIS := $(wildcard ../src/data_analysis/*.py)
EFFECTIVENESS_DATA := records/pass3-codex/evaluation-runs.json
INVENTORY_TABLE := tables/source-inventory.tex
FAMILY_TABLE := tables/task-families.tex
MANIFESTS := $(wildcard ../dataset/tasks/*/hidden-eval-data/manifest.yaml)
DATASET_METADATA := ../dataset/metadata.yaml
PANEL_STYLE := ../docs/assets/figure-style.tex
DATASET_FIGURE := ../docs/assets/dataset-pipeline.pdf
EVALUATION_FIGURE := ../docs/assets/evaluation-flow.pdf
RESULT_MACROS := records/pass3-codex/results-macros.tex
RESULT_SUMMARY := records/pass3-codex/summary.json
TASK_SET := records/pass3-codex/eval-task-set.json

.PHONY: pdf watch figures tables clean

# `make` with no target opens the PDF and then watches the sources.
.DEFAULT_GOAL := watch

pdf: figures tables $(RESULT_MACROS)
	latexmk $(LATEXMK_FLAGS) $(MAIN).tex

# Build the PDF one time, open it in the default viewer, then rebuild it after
# each change to a source file. Stop the watcher with Ctrl-C.
watch: figures tables $(RESULT_MACROS)
	latexmk $(LATEXMK_FLAGS) -pvc -view=pdf $(MAIN).tex

figures: $(EFFECTIVENESS_FIGURE) $(CHECK_FIGURE) $(FAMILY_FIGURE) \
	$(OVERLAP_FIGURE) $(RQ3_FIGURE) $(DATASET_FIGURE) $(EVALUATION_FIGURE)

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
		--draft-claude-placeholders \
		--output $(EFFECTIVENESS_FIGURE)

$(CHECK_FIGURE): $(ANALYSIS) $(EFFECTIVENESS_DATA)
	uv run --extra paper tlaanalysis figure-check-survival \
		--runs $(EFFECTIVENESS_DATA) \
		--draft-claude-placeholders \
		--output $(CHECK_FIGURE)

$(FAMILY_FIGURE): $(ANALYSIS) $(EFFECTIVENESS_DATA)
	uv run --extra paper tlaanalysis figure-families \
		--runs $(EFFECTIVENESS_DATA) \
		--draft-claude-placeholders \
		--output $(FAMILY_FIGURE)

$(OVERLAP_FIGURE): $(ANALYSIS) $(EFFECTIVENESS_DATA)
	uv run --extra paper tlaanalysis figure-overlap \
		--runs $(EFFECTIVENESS_DATA) \
		--draft-claude-placeholders \
		--output $(OVERLAP_FIGURE)

$(RQ3_FIGURE): $(ANALYSIS) $(EFFECTIVENESS_DATA)
	uv run --extra paper tlaanalysis figure-repeat-robustness \
		--runs $(EFFECTIVENESS_DATA) \
		--draft-claude-placeholders \
		--output $(RQ3_FIGURE)

# One command writes both source tables. Make 3.81 has no grouped target, so
# the second table takes the first as its prerequisite.
$(INVENTORY_TABLE): $(ANALYSIS) $(MANIFESTS) $(DATASET_METADATA) $(TASK_SET)
	cd .. && uv run tlaanalysis tables \
		--task-set paper/$(TASK_SET)

$(FAMILY_TABLE): $(INVENTORY_TABLE)

$(RESULT_MACROS): $(ANALYSIS) $(EFFECTIVENESS_DATA) $(TASK_SET)
	cd .. && uv run tlaanalysis pass3-checkpoint \
		--runs paper/$(EFFECTIVENESS_DATA) \
		--task-set paper/$(TASK_SET) \
		--output-summary paper/$(RESULT_SUMMARY) \
		--output-macros paper/$(RESULT_MACROS)

$(RESULT_SUMMARY): $(RESULT_MACROS)

clean:
	latexmk -C
	rm -f $(MAIN).bbl
