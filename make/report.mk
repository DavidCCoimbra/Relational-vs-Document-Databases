.PHONY: paper

LATEX_IMAGE := texlive/texlive:TL2025-historic
REPORTS := reldoc_report.tex reldoc_report_no_appendices.tex

##@ Report

paper: ## Compiles both reports to report/reldoc_report.pdf and report/reldoc_report_no_appendices.pdf
	docker run --rm --volume "$(CURDIR)/report:/report" --workdir /report $(LATEX_IMAGE) sh -c "latexmk -pdf -interaction=nonstopmode $(REPORTS) && latexmk -c $(REPORTS)"
