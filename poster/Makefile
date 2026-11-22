# Build the workshop poster. The poster reads the paper macros. Its figures
# folder holds the poster pipeline figure and copies of the paper charts.
MAIN := main
PAPER := ../paper
CHARTS := check-survival failure-endings
FIGURES := figures/pipeline.pdf $(CHARTS:%=figures/%.pdf)

.PHONY: pdf clean

pdf: $(FIGURES) $(PAPER)/records/results-macros.tex
	latexmk -pdf -interaction=nonstopmode -halt-on-error $(MAIN).tex

# The pipeline joins paper Figure 1(a) and 1(b) and uses their style.
figures/pipeline.pdf: figures/pipeline.tex ../docs/assets/figure-style.tex
	cd figures && pdflatex -interaction=nonstopmode -halt-on-error pipeline.tex
	rm -f figures/pipeline.aux figures/pipeline.log

# Copy each generated paper chart, so the poster folder holds every figure.
figures/%.pdf: $(PAPER)/figures/%.pdf
	cp $< $@

$(CHARTS:%=$(PAPER)/figures/%.pdf) $(PAPER)/records/results-macros.tex:
	$(MAKE) -C $(PAPER) figures records/results-macros.tex

clean:
	latexmk -C
	rm -f $(FIGURES)
