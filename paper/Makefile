# Build the ARR submission PDF.

MAIN := main
LATEXMK_FLAGS := -pdf -interaction=nonstopmode
EFFECTIVENESS_FIGURE := figures/effectiveness-efficiency.pdf
EFFECTIVENESS_SOURCE := ../scripts/plot-effectiveness-efficiency
EFFECTIVENESS_DATA := records/clean-task-mix-findings.json

.PHONY: pdf watch figures clean

pdf: figures
	latexmk $(LATEXMK_FLAGS) $(MAIN).tex

# Build the PDF one time, then rebuild it after each change to a source file.
# Stop the watcher with Ctrl-C.
watch: figures
	latexmk $(LATEXMK_FLAGS) -pvc -view=none $(MAIN).tex

figures: $(EFFECTIVENESS_FIGURE)

$(EFFECTIVENESS_FIGURE): $(EFFECTIVENESS_SOURCE) $(EFFECTIVENESS_DATA)
	uv run --extra paper python $(EFFECTIVENESS_SOURCE) \
		--findings $(EFFECTIVENESS_DATA) \
		--output $(EFFECTIVENESS_FIGURE)

clean:
	latexmk -C
	rm -f $(MAIN).bbl
