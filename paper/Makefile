# Build the ARR submission PDF.

MAIN := main

.PHONY: pdf clean

pdf:
	latexmk -pdf $(MAIN).tex

clean:
	latexmk -C
	rm -f $(MAIN).bbl
