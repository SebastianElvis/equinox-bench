# Build the A0 poster. The poster reads the paper macros and the generated
# paper figures, so the paper figures must exist first.
MAIN := main
PAPER := ../paper
FIGURES := $(PAPER)/figures/check-survival.pdf \
	$(PAPER)/figures/agent-pass-rates.pdf \
	$(PAPER)/figures/failure-endings.pdf

.PHONY: pdf clean

pdf: pipeline.pdf $(FIGURES) $(PAPER)/records/results-macros.tex
	latexmk -pdf -interaction=nonstopmode -halt-on-error $(MAIN).tex

$(FIGURES) $(PAPER)/records/results-macros.tex:
	$(MAKE) -C $(PAPER) figures $(PAPER:../%=%)/records/results-macros.tex

# The whole pipeline joins paper Figure 1(a) and 1(b) and uses their style.
pipeline.pdf: pipeline.tex ../docs/assets/figure-style.tex
	pdflatex -interaction=nonstopmode -halt-on-error pipeline.tex

clean:
	latexmk -C
