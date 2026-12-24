SCRATCH_PATH ?=
SCRATCH_SIZE ?=
SCRATCH_SHA256 ?=

.PHONY: plan-reviewed-scratch apply-reviewed-scratch test-reviewed-scratch
plan-reviewed-scratch:
	$(PYTHON) scripts/cleanup_reviewed_scratch.py plan "$(SCRATCH_PATH)"

apply-reviewed-scratch:
	$(PYTHON) scripts/cleanup_reviewed_scratch.py apply "$(SCRATCH_PATH)" --expected-size "$(SCRATCH_SIZE)" --expected-sha256 "$(SCRATCH_SHA256)"

test-reviewed-scratch:
	$(PYTHON) -m unittest discover -s tests -p 'test_cleanup_reviewed_scratch.py'
