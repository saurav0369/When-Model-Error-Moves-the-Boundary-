.PHONY: reproduce test rule figures

reproduce:   ## check every number in the paper
	python reproduce.py

test:        ## hand-checkable cases
	python -m unittest discover tests

rule:        ## failure rule and drain sweep
	python analysis/failure_rule.py

figures:     ## redraw the README figure
	python figures/make_figures.py
