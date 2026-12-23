# Optional DeFormer adapter and loopback API tests. No model, checkpoint, or dependency download.
PYTHON ?= python3

.PHONY: test-deformer-practice-adapter test-deformer-practice-service test-deformer-practice

test-deformer-practice-adapter:
	PYTHONPATH=scripts $(PYTHON) -m unittest -v test_deformer_practice

test-deformer-practice-service:
	PYTHONPATH=scripts $(PYTHON) -m unittest -v test_deformer_web_server

test-deformer-practice: test-deformer-practice-adapter test-deformer-practice-service
