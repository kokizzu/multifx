.PHONY: record-euclidean-checkpoint

record-euclidean-checkpoint:
	python3 scripts/record_euclidean_checkpoint.py

.PHONY: record-prime-drum-machine-checkpoint
record-prime-drum-machine-checkpoint:
	$(PYTHON) scripts/record_euclidean_checkpoint.py prime-drum-machine
.PHONY: research-verify
research-verify:
	$(PYTHON) scripts/validate_research_state.py
