.PHONY: paper

LATEX_IMAGE := texlive/texlive:TL2025-historic

##@ Report

paper: ## Compiles the report to report/report.pdf
	docker run --rm --volume "$(CURDIR)/report:/report" --workdir /report $(LATEX_IMAGE) latexmk -pdf -interaction=nonstopmode report.tex
