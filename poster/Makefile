# Build the A0 poster. The poster reads the paper macros and the generated
# paper figures, so the paper figures must exist first.
MAIN := main
PAPER := ../paper
FIGURES := $(PAPER)/figures/check-survival.pdf \
	$(PAPER)/figures/agent-pass-rates.pdf \
	$(PAPER)/figures/failure-endings.pdf \
	$(PAPER)/figures/dataset-pipeline.pdf \
	$(PAPER)/figures/evaluation-flow.pdf

.PHONY: pdf clean

pdf: $(FIGURES) $(PAPER)/records/results-macros.tex
	latexmk -pdf -interaction=nonstopmode -halt-on-error $(MAIN).tex

$(FIGURES) $(PAPER)/records/results-macros.tex:
	$(MAKE) -C $(PAPER) figures $(PAPER:../%=%)/records/results-macros.tex

clean:
	latexmk -C
