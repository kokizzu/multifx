.PHONY: test-xr1-wow-flutter bench-xr1-wow-flutter windows-xr1-wow-flutter inspect-xr1-wow-flutter

test-xr1-wow-flutter:
	$(PYTHON) scripts/verify_xr1_wow_flutter.py test

bench-xr1-wow-flutter:
	$(PYTHON) scripts/verify_xr1_wow_flutter.py bench

windows-xr1-wow-flutter:
	$(PYTHON) scripts/verify_xr1_wow_flutter.py windows

inspect-xr1-wow-flutter:
	$(PYTHON) scripts/verify_xr1_wow_flutter.py inspect
