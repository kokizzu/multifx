.PHONY: record-euclidean-checkpoint

record-euclidean-checkpoint:
	python3 scripts/record_euclidean_checkpoint.py

.PHONY: record-prime-drum-machine-checkpoint
record-prime-drum-machine-checkpoint:
	$(PYTHON) scripts/record_euclidean_checkpoint.py prime-drum-machine
.PHONY: research-verify
research-verify:
	$(PYTHON) scripts/validate_research_state.py
## Verify, preview, and apply byte-preserving research-state queue updates.
.PHONY: plan-tremolo-research-queue apply-tremolo-research-queue test-research-queue-item
plan-tremolo-research-queue:
	$(PYTHON) scripts/update_research_queue_item.py plan

apply-tremolo-research-queue:
	$(PYTHON) scripts/update_research_queue_item.py apply

test-research-queue-item:
	$(PYTHON) scripts/test_research_queue_item.py

.PHONY: plan-fender-tremolo-controls publish-fender-tremolo-controls test-fender-tremolo-isolated-publisher
plan-fender-tremolo-controls:
	$(PYTHON) scripts/fender_tremolo_isolated.py plan

publish-fender-tremolo-controls:
	$(PYTHON) scripts/fender_tremolo_isolated.py publish

test-fender-tremolo-isolated-publisher:
	$(PYTHON) scripts/test_fender_tremolo_isolated.py
