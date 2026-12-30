SCRATCH_PATH ?=
SCRATCH_SIZE ?=
SCRATCH_SHA256 ?=
REVIEWED_SCRATCH_PATH ?=
REVIEWED_SCRATCH_SIZE ?=
REVIEWED_SCRATCH_SHA256 ?=

.PHONY: plan-mark-reviewed-scratch apply-mark-reviewed-scratch plan-reviewed-scratch apply-reviewed-scratch test-reviewed-scratch
plan-mark-reviewed-scratch:
	$(PYTHON) scripts/mark_reviewed_scratch.py plan "$(REVIEWED_SCRATCH_PATH)"

apply-mark-reviewed-scratch:
	$(PYTHON) scripts/mark_reviewed_scratch.py apply "$(REVIEWED_SCRATCH_PATH)" --expected-size "$(REVIEWED_SCRATCH_SIZE)" --expected-sha256 "$(REVIEWED_SCRATCH_SHA256)"

plan-reviewed-scratch:
	$(PYTHON) scripts/cleanup_reviewed_scratch.py plan "$(SCRATCH_PATH)"

apply-reviewed-scratch:
	$(PYTHON) scripts/cleanup_reviewed_scratch.py apply "$(SCRATCH_PATH)" --expected-size "$(SCRATCH_SIZE)" --expected-sha256 "$(SCRATCH_SHA256)"

test-reviewed-scratch:
	$(PYTHON) -m unittest discover -s tests -p 'test_*reviewed_scratch.py'
