# Build the ARR submission PDF.

MAIN := main
LATEXMK_FLAGS := -pdf -interaction=nonstopmode
EFFECTIVENESS_FIGURE := figures/effectiveness-efficiency.pdf
EFFECTIVENESS_SOURCE := ../scripts/plot-effectiveness-efficiency
EFFECTIVENESS_DATA := records/clean-task-mix-findings.json
EFFECTIVENESS_LEGACY_DATA := records/clean-evaluation-summary.json
CHECK_FIGURE := ../docs/assets/check-results.pdf
CHECK_SOURCE := ../docs/assets/check-results.tex
PANEL_STYLE := ../docs/assets/figure-style.tex
DATASET_FIGURE := ../docs/assets/dataset-pipeline.pdf
EVALUATION_FIGURE := ../docs/assets/evaluation-flow.pdf
RESULT_MACROS := records/results-macros.tex
RESULT_MACRO_SOURCE := ../scripts/generate-paper-macros
RESULT_MACRO_DATA := records/clean-evaluation-audit.json \
	records/clean-evaluation-summary.json \
	records/clean-task-mix-findings.json \
	records/clean-agent-behavior-insights.json \
	records/reference-calibration.json \
	records/behavior-control-calibration.json

.PHONY: pdf watch figures clean

pdf: figures
	latexmk $(LATEXMK_FLAGS) $(MAIN).tex

# Build the PDF one time, then rebuild it after each change to a source file.
# Stop the watcher with Ctrl-C.
watch: figures
	latexmk $(LATEXMK_FLAGS) -pvc -view=none $(MAIN).tex

figures: $(EFFECTIVENESS_FIGURE) $(CHECK_FIGURE) $(DATASET_FIGURE) \
	$(EVALUATION_FIGURE)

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

$(EFFECTIVENESS_FIGURE): $(EFFECTIVENESS_SOURCE) $(EFFECTIVENESS_DATA) $(EFFECTIVENESS_LEGACY_DATA)
	uv run --extra paper python $(EFFECTIVENESS_SOURCE) \
		--findings $(EFFECTIVENESS_DATA) \
		--legacy-summary $(EFFECTIVENESS_LEGACY_DATA) \
		--output $(EFFECTIVENESS_FIGURE)

$(RESULT_MACROS): $(RESULT_MACRO_SOURCE) $(RESULT_MACRO_DATA)
	cd .. && uv run python scripts/generate-paper-macros || \
		uv run python scripts/generate-paper-macros --preview

$(CHECK_FIGURE): $(CHECK_SOURCE) $(RESULT_MACROS)
	cd .. && pdflatex -interaction=nonstopmode -halt-on-error \
		-output-directory=docs/assets docs/assets/check-results.tex
	rm -f ../docs/assets/check-results.aux ../docs/assets/check-results.log

clean:
	latexmk -C
	rm -f $(MAIN).bbl
