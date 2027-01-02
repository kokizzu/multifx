.PHONY: web-test-three-band-drive web-smoke-three-band-drive
web-test-three-band-drive: test-three-band-drive web-build
	$(PYTHON) scripts/web.py test-three-band-drive

web-smoke-three-band-drive:
	$(PYTHON) scripts/web.py test-three-band-drive

.PHONY: web-test-three-band-drive-cabinet-ir web-smoke-three-band-drive-cabinet-ir
web-test-three-band-drive-cabinet-ir: test-three-band-drive web-build
	TABLETFX_THREE_BAND_DRIVE_CABINET_IR_ONLY=1 $(PYTHON) scripts/web.py test-three-band-drive

web-smoke-three-band-drive-cabinet-ir:
	TABLETFX_THREE_BAND_DRIVE_CABINET_IR_ONLY=1 $(PYTHON) scripts/web.py test-three-band-drive

# Validate the bounded, local-only custom cabinet WAV decoder.
.PHONY: web-test-custom-cabinet-ir-import
web-test-custom-cabinet-ir-import:
	$(NODE) --check web/custom_cabinet_ir_import.mjs
	$(NODE) --test web/custom_cabinet_ir_import_test.mjs

NODE ?= node

# Capture one local UI review viewport outside the repository.
UI_REVIEW_URL ?= http://127.0.0.1:8000/web/
UI_REVIEW_OUTPUT ?= /tmp/multifx-ui-review-pending.png
UI_REVIEW_WIDTH ?= 1365
UI_REVIEW_HEIGHT ?= 900
UI_REVIEW_MOBILE ?= false
UI_REVIEW_INPUT ?= /tmp/multifx-ui-review-pending.png
UI_REVIEW_SELECTOR ?=
UI_REVIEW_DISMISS_SELECTOR ?=
UI_REVIEW_WAIT_SELECTOR ?=

.PHONY: web-capture-ui-review web-mark-ui-artifact-reviewed test-ui-review-artifact web-test-ui-workspace web-test-active-rig-switch web-test-preset-navigation
web-capture-ui-review:
	$(PYTHON) scripts/web.py capture-ui-review --review-url "$(UI_REVIEW_URL)" --review-output "$(UI_REVIEW_OUTPUT)" --review-width "$(UI_REVIEW_WIDTH)" --review-height "$(UI_REVIEW_HEIGHT)" --review-mobile "$(UI_REVIEW_MOBILE)" --review-selector "$(UI_REVIEW_SELECTOR)" --review-dismiss-selector "$(UI_REVIEW_DISMISS_SELECTOR)" --review-wait-selector "$(UI_REVIEW_WAIT_SELECTOR)"

.PHONY: web-test-source-stereo
web-test-source-stereo: web-js-check
	$(PYTHON) scripts/web.py test-source-stereo

.PHONY: web-test-source-level
web-test-source-level: web-js-check
	$(PYTHON) scripts/web.py test-source-level

.PHONY: web-test-source-keys
web-test-source-keys:
	$(PYTHON) scripts/web.py test-source-keys --review-output "$(UI_REVIEW_OUTPUT)" --review-width "$(UI_REVIEW_WIDTH)" --review-height "$(UI_REVIEW_HEIGHT)" --review-mobile "$(UI_REVIEW_MOBILE)"

# Review compact source/play controls through the real browser accessibility tree.
UI14F60_SOURCE_ACCESSIBILITY_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f60-source-accessibility-review
.PHONY: web-test-ui14f60-source-accessibility-review
web-test-ui14f60-source-accessibility-review: web-js-check
	mkdir -p "$(UI14F60_SOURCE_ACCESSIBILITY_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-source-keys --review-output "$(UI14F60_SOURCE_ACCESSIBILITY_REVIEW_OUTPUT_DIR)/source-controls-320x700.png" --review-width 320 --review-height 700 --review-mobile true

# Review source-picker names/help and playback control states in the real browser accessibility tree.
UI14F61_SOURCE_CONTROLS_ACCESSIBILITY_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f61-source-controls-accessibility-review
.PHONY: web-test-ui14f61-source-controls-accessibility-review
web-test-ui14f61-source-controls-accessibility-review: web-js-check
	mkdir -p "$(UI14F61_SOURCE_CONTROLS_ACCESSIBILITY_REVIEW_OUTPUT_DIR)"
	UI14F61_SOURCE_CONTROL_ACCESSIBILITY_REVIEW=1 $(PYTHON) scripts/web.py test-source-keys --review-output "$(UI14F61_SOURCE_CONTROLS_ACCESSIBILITY_REVIEW_OUTPUT_DIR)/source-controls-320x700.png" --review-width 320 --review-height 700 --review-mobile true

# Review local source, output level, Play/Stop/resume, and nav focus at phone width.
UI14F48_LOCAL_SOURCE_OUTPUT_PLAY_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f48-local-source-output-play-review
.PHONY: web-test-ui14f48-local-source-output-play-review
web-test-ui14f48-local-source-output-play-review: web-js-check
	mkdir -p "$(UI14F48_LOCAL_SOURCE_OUTPUT_PLAY_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-source-keys --review-output "$(UI14F48_LOCAL_SOURCE_OUTPUT_PLAY_REVIEW_OUTPUT_DIR)/source-output-play-320x700.png" --review-width 320 --review-height 700 --review-mobile true

# Review compact effect discovery, category/search, mapped editor, and rig return.
UI14F49_COMPACT_DISCOVERY_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f49-compact-discovery-review
.PHONY: web-test-ui14f49-compact-discovery-review
web-test-ui14f49-compact-discovery-review: web-js-check
	mkdir -p "$(UI14F49_COMPACT_DISCOVERY_REVIEW_OUTPUT_DIR)"
	RIG_CHAIN_FIRST_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F49_COMPACT_DISCOVERY_REVIEW_OUTPUT_DIR)/discovery-editor-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#rig-editor" test-rig-handoff
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F49_COMPACT_DISCOVERY_REVIEW_OUTPUT_DIR)/discovery-results-320x700.png" --review-width 320 --review-height 700 --review-mobile true test-rig-handoff

web-mark-ui-artifact-reviewed:
	$(PYTHON) scripts/mark_ui_reviewed_artifact.py "$(UI_REVIEW_INPUT)"

test-ui-review-artifact:
	$(PYTHON) -m unittest discover -s tests -p 'test_mark_ui_reviewed_artifact.py'

web-test-ui-workspace:
	$(PYTHON) scripts/web.py test-ui-workspace

.PHONY: web-test-rig-rotary
web-test-rig-rotary: web-js-check
	$(PYTHON) scripts/web.py test-rig-rotary

.PHONY: web-test-rig-ring
web-test-rig-ring: web-js-check
	$(PYTHON) scripts/web.py test-rig-ring

.PHONY: web-test-rig-slicer
web-test-rig-slicer: web-js-check
	$(PYTHON) scripts/web.py test-rig-slicer

.PHONY: web-test-rig-step-filter
web-test-rig-step-filter: web-js-check
	$(PYTHON) scripts/web.py test-rig-step-filter

.PHONY: web-test-rig-notch
web-test-rig-notch: web-js-check
	$(PYTHON) scripts/web.py test-rig-notch

.PHONY: web-test-rig-spectral
web-test-rig-spectral: web-js-check
	$(PYTHON) scripts/web.py test-rig-spectral

.PHONY: web-test-rig-chamber
web-test-rig-chamber: web-js-check
	$(PYTHON) scripts/web.py test-rig-chamber

.PHONY: web-test-rig-dattorro
web-test-rig-dattorro: web-js-check
	$(PYTHON) scripts/web.py test-rig-dattorro

.PHONY: web-test-rig-formant
web-test-rig-formant: web-js-check
	$(PYTHON) scripts/web.py test-rig-formant

.PHONY: web-test-rig-resonator
web-test-rig-resonator: web-js-check
	$(PYTHON) scripts/web.py test-rig-resonator

.PHONY: web-test-rig-crusher
web-test-rig-crusher: web-js-check
	$(PYTHON) scripts/web.py test-rig-crusher

.PHONY: web-test-rig-mbc
web-test-rig-mbc: web-js-check
	$(PYTHON) scripts/web.py test-rig-mbc

.PHONY: web-test-rig-reverse
web-test-rig-reverse: web-js-check
	$(PYTHON) scripts/web.py test-rig-reverse

.PHONY: web-test-rig-ducking
web-test-rig-ducking: web-js-check
	$(PYTHON) scripts/web.py test-rig-ducking

.PHONY: web-test-rig-modulated
web-test-rig-modulated: web-js-check
	$(PYTHON) scripts/web.py test-rig-modulated

.PHONY: web-test-rig-memory
web-test-rig-memory: web-js-check
	$(PYTHON) scripts/web.py test-rig-memory

.PHONY: web-test-rig-small-hall
web-test-rig-small-hall: web-js-check
	$(PYTHON) scripts/web.py test-rig-small-hall

.PHONY: web-test-rig-large-hall
web-test-rig-large-hall: web-js-check
	$(PYTHON) scripts/web.py test-rig-large-hall

.PHONY: web-test-rig-phaser
web-test-rig-phaser: web-js-check
	$(PYTHON) scripts/web.py test-rig-phaser

.PHONY: web-test-rig-vibrato
web-test-rig-vibrato: web-js-check
	$(PYTHON) scripts/web.py test-rig-vibrato

.PHONY: web-test-rig-peq
web-test-rig-peq: web-js-check
	$(PYTHON) scripts/web.py test-rig-peq

.PHONY: web-test-rig-digital-delay
web-test-rig-digital-delay: web-js-check
	$(PYTHON) scripts/web.py test-rig-digital-delay

.PHONY: web-test-rig-poly-pitch
web-test-rig-poly-pitch: web-js-check
	$(PYTHON) scripts/web.py test-rig-poly-pitch

.PHONY: web-test-rig-guitar-eq
web-test-rig-guitar-eq: web-js-check
	$(PYTHON) scripts/web.py test-rig-guitar-eq

.PHONY: web-test-rig-bass-eq
web-test-rig-bass-eq: web-js-check
	$(PYTHON) scripts/web.py test-rig-bass-eq

.PHONY: web-test-rig-shelf-tilt
web-test-rig-shelf-tilt: web-js-check
	$(PYTHON) scripts/web.py test-rig-shelf-tilt
	$(PYTHON) scripts/web.py test-tone-tilt-switch

.PHONY: web-test-rig-room
web-test-rig-room: web-js-check
	$(PYTHON) scripts/web.py test-rig-room

.PHONY: web-test-rig-hall-reverb
web-test-rig-hall-reverb: web-js-check
	$(PYTHON) scripts/web.py test-rig-hall-reverb

.PHONY: web-test-rig-plate
web-test-rig-plate: web-js-check
	$(PYTHON) scripts/web.py test-rig-plate

.PHONY: web-test-rig-spring
web-test-rig-spring: web-js-check
	$(PYTHON) scripts/web.py test-rig-spring

.PHONY: web-test-rig-filtered
web-test-rig-filtered: web-js-check
	$(PYTHON) scripts/web.py test-rig-filtered

.PHONY: web-test-rig-sweep
web-test-rig-sweep: web-js-check
	$(PYTHON) scripts/web.py test-rig-sweep

.PHONY: web-test-rig-dimension
web-test-rig-dimension: web-js-check
	$(PYTHON) scripts/web.py test-rig-dimension

.PHONY: web-test-rig-triple
web-test-rig-triple: web-js-check
	$(PYTHON) scripts/web.py test-rig-triple

.PHONY: web-test-rig-fourband
web-test-rig-fourband: web-js-check
	$(PYTHON) scripts/web.py test-rig-fourband

.PHONY: web-test-rig-diatonic
web-test-rig-diatonic: web-js-check
	$(PYTHON) scripts/web.py test-rig-diatonic

.PHONY: web-test-rig-arp
web-test-rig-arp: web-js-check
	$(PYTHON) scripts/web.py test-rig-arp

.PHONY: web-test-rig-monosynth web-test-rig-monosynth-review
web-test-rig-monosynth: web-js-check
	$(PYTHON) scripts/web.py test-rig-monosynth

# Run the tested Mono Guitar Synth UI state and capture its selected editor viewport.
web-test-rig-monosynth-review: web-js-check
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI_REVIEW_OUTPUT)" --review-width "$(UI_REVIEW_WIDTH)" --review-height "$(UI_REVIEW_HEIGHT)" --review-mobile "$(UI_REVIEW_MOBILE)" --review-selector "$(UI_REVIEW_SELECTOR)" test-rig-monosynth

# Review real keyboard entry into the live Four-op FM editor during local guitar playback.
UI14F76_MONOSYNTH_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f76-monosynth-keyboard-review
.PHONY: web-test-ui14f76-monosynth-keyboard-review
web-test-ui14f76-monosynth-keyboard-review: web-js-check
	mkdir -p "$(UI14F76_MONOSYNTH_REVIEW_OUTPUT_DIR)"
	RIG_MONOSYNTH_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F76_MONOSYNTH_REVIEW_OUTPUT_DIR)/fm-editor-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#mono-guitar-synth-fm-index" --review-tab-start-selector "#mono-guitar-synth-fm-controls > summary" --review-tab-count 2 --review-focus-selector "#mono-guitar-synth-fm-index" test-rig-monosynth
	RIG_MONOSYNTH_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F76_MONOSYNTH_REVIEW_OUTPUT_DIR)/fm-editor-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#mono-guitar-synth-fm-index" --review-tab-start-selector "#mono-guitar-synth-fm-controls > summary" --review-tab-count 2 --review-focus-selector "#mono-guitar-synth-fm-index" test-rig-monosynth

# Review keyboard navigation between the Mono Guitar Synth Voice and Track pages during local-guitar playback.
UI14F77_MONOSYNTH_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f77-monosynth-page-keyboard-review
.PHONY: web-test-ui14f77-monosynth-page-keyboard-review
web-test-ui14f77-monosynth-page-keyboard-review: web-js-check
	mkdir -p "$(UI14F77_MONOSYNTH_REVIEW_OUTPUT_DIR)"
	RIG_MONOSYNTH_PAGE_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F77_MONOSYNTH_REVIEW_OUTPUT_DIR)/voice-to-track-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-guitar-synth-gate-threshold-db" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-voice"]' --review-tab-count 1 --review-focus-selector '#mono-editor .editor-pages button[aria-controls="mono-track"]' test-rig-monosynth
	RIG_MONOSYNTH_PAGE_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F77_MONOSYNTH_REVIEW_OUTPUT_DIR)/voice-to-track-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-guitar-synth-gate-threshold-db" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-voice"]' --review-tab-count 1 --review-focus-selector '#mono-editor .editor-pages button[aria-controls="mono-track"]' test-rig-monosynth

# Review keyboard navigation from the Mono Guitar Synth Track page to its optional Arp page during Play.
UI14F78_MONOSYNTH_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f78-monosynth-arp-keyboard-review
.PHONY: web-test-ui14f78-monosynth-arp-keyboard-review
web-test-ui14f78-monosynth-arp-keyboard-review: web-js-check
	mkdir -p "$(UI14F78_MONOSYNTH_REVIEW_OUTPUT_DIR)"
	RIG_MONOSYNTH_ARP_PAGE_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F78_MONOSYNTH_REVIEW_OUTPUT_DIR)/track-to-arp-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-guitar-synth-arp-enabled" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-track"]' --review-tab-count 1 --review-focus-selector '#mono-editor .editor-pages button[aria-controls="mono-arp"]' test-rig-monosynth
	RIG_MONOSYNTH_ARP_PAGE_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F78_MONOSYNTH_REVIEW_OUTPUT_DIR)/track-to-arp-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-guitar-synth-arp-enabled" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-track"]' --review-tab-count 1 --review-focus-selector '#mono-editor .editor-pages button[aria-controls="mono-arp"]' test-rig-monosynth

# Review keyboard navigation from the enabled Mono Guitar Synth Arp page to its Steps bank during Play.
UI14F79_MONOSYNTH_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f79-monosynth-steps-keyboard-review
.PHONY: web-test-ui14f79-monosynth-steps-keyboard-review
web-test-ui14f79-monosynth-steps-keyboard-review: web-js-check
	mkdir -p "$(UI14F79_MONOSYNTH_REVIEW_OUTPUT_DIR)"
	RIG_MONOSYNTH_STEPS_PAGE_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F79_MONOSYNTH_REVIEW_OUTPUT_DIR)/arp-to-steps-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-arp"]' --review-tab-count 1 --review-focus-selector '#mono-editor .editor-pages button[aria-controls="mono-steps"]' test-rig-monosynth
	RIG_MONOSYNTH_STEPS_PAGE_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F79_MONOSYNTH_REVIEW_OUTPUT_DIR)/arp-to-steps-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-arp"]' --review-tab-count 1 --review-focus-selector '#mono-editor .editor-pages button[aria-controls="mono-steps"]' test-rig-monosynth

# Review keyboard access across Mono Guitar Synth step banks and a step-value edit during Play.
UI14F80_MONOSYNTH_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f80-monosynth-step-controls-review
.PHONY: web-test-ui14f80-monosynth-step-controls-review
web-test-ui14f80-monosynth-step-controls-review: web-js-check
	mkdir -p "$(UI14F80_MONOSYNTH_REVIEW_OUTPUT_DIR)"
	RIG_MONOSYNTH_STEPS_BANK_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F80_MONOSYNTH_REVIEW_OUTPUT_DIR)/bank-5-8-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-0"]' --review-tab-count 1 --review-focus-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-1"]' test-rig-monosynth
	RIG_MONOSYNTH_STEPS_BANK_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F80_MONOSYNTH_REVIEW_OUTPUT_DIR)/bank-5-8-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-0"]' --review-tab-count 1 --review-focus-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-1"]' test-rig-monosynth
	RIG_MONOSYNTH_STEPS_VALUE_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F80_MONOSYNTH_REVIEW_OUTPUT_DIR)/step-5-value-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-guitar-synth-arp-step-5" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-1"]' --review-tab-count 1 --review-focus-selector "#mono-guitar-synth-arp-step-5" test-rig-monosynth
	RIG_MONOSYNTH_STEPS_VALUE_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F80_MONOSYNTH_REVIEW_OUTPUT_DIR)/step-5-value-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-guitar-synth-arp-step-5" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-1"]' --review-tab-count 1 --review-focus-selector "#mono-guitar-synth-arp-step-5" test-rig-monosynth

# Review keyboard access to the 9–12 and 13–16 step banks and a high final-step value during Play.
UI14F81_MONOSYNTH_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f81-monosynth-upper-step-banks-review
.PHONY: web-test-ui14f81-monosynth-upper-step-banks-review web-test-ui14f81-monosynth-banks-review web-test-ui14f81-monosynth-step16-high-review
web-test-ui14f81-monosynth-upper-step-banks-review: web-test-ui14f81-monosynth-banks-review web-test-ui14f81-monosynth-step16-high-review

web-test-ui14f81-monosynth-banks-review: web-js-check
	mkdir -p "$(UI14F81_MONOSYNTH_REVIEW_OUTPUT_DIR)"
	RIG_MONOSYNTH_STEPS_UPPER_BANK_KEYBOARD_REVIEW=bank-9-12 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F81_MONOSYNTH_REVIEW_OUTPUT_DIR)/bank-9-12-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-0"]' --review-tab-count 2 --review-focus-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-2"]' test-rig-monosynth
	RIG_MONOSYNTH_STEPS_UPPER_BANK_KEYBOARD_REVIEW=bank-9-12 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F81_MONOSYNTH_REVIEW_OUTPUT_DIR)/bank-9-12-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-0"]' --review-tab-count 2 --review-focus-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-2"]' test-rig-monosynth
	RIG_MONOSYNTH_STEPS_UPPER_BANK_KEYBOARD_REVIEW=bank-13-16 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F81_MONOSYNTH_REVIEW_OUTPUT_DIR)/bank-13-16-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-0"]' --review-tab-count 3 --review-focus-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-3"]' test-rig-monosynth
	RIG_MONOSYNTH_STEPS_UPPER_BANK_KEYBOARD_REVIEW=bank-13-16 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F81_MONOSYNTH_REVIEW_OUTPUT_DIR)/bank-13-16-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-0"]' --review-tab-count 3 --review-focus-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-3"]' test-rig-monosynth

web-test-ui14f81-monosynth-step16-high-review: web-js-check
	mkdir -p "$(UI14F81_MONOSYNTH_REVIEW_OUTPUT_DIR)"
	RIG_MONOSYNTH_STEPS_UPPER_BANK_KEYBOARD_REVIEW=step-16-high SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F81_MONOSYNTH_REVIEW_OUTPUT_DIR)/step-16-high-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-3"]' --review-tab-count 4 --review-focus-selector "#mono-guitar-synth-arp-step-16" test-rig-monosynth
	RIG_MONOSYNTH_STEPS_UPPER_BANK_KEYBOARD_REVIEW=step-16-high SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F81_MONOSYNTH_REVIEW_OUTPUT_DIR)/step-16-high-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-3"]' --review-tab-count 4 --review-focus-selector "#mono-guitar-synth-arp-step-16" test-rig-monosynth

# Review value persistence and keyboard focus when returning between upper Mono Guitar Synth step banks during Play.
UI14F82_MONOSYNTH_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f82-monosynth-bank-persistence-review
.PHONY: web-test-ui14f82-monosynth-bank-persistence-review
web-test-ui14f82-monosynth-bank-persistence-review: web-js-check
	mkdir -p "$(UI14F82_MONOSYNTH_REVIEW_OUTPUT_DIR)"
	RIG_MONOSYNTH_STEPS_BANK_PERSISTENCE_KEYBOARD_REVIEW=bank-9-12 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F82_MONOSYNTH_REVIEW_OUTPUT_DIR)/bank-9-12-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-0"]' --review-tab-count 2 --review-focus-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-2"]' test-rig-monosynth
	RIG_MONOSYNTH_STEPS_BANK_PERSISTENCE_KEYBOARD_REVIEW=bank-9-12 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F82_MONOSYNTH_REVIEW_OUTPUT_DIR)/bank-9-12-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-0"]' --review-tab-count 2 --review-focus-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-2"]' test-rig-monosynth
	RIG_MONOSYNTH_STEPS_BANK_PERSISTENCE_KEYBOARD_REVIEW=bank-13-16 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F82_MONOSYNTH_REVIEW_OUTPUT_DIR)/bank-13-16-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-0"]' --review-tab-count 3 --review-focus-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-3"]' test-rig-monosynth
	RIG_MONOSYNTH_STEPS_BANK_PERSISTENCE_KEYBOARD_REVIEW=bank-13-16 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F82_MONOSYNTH_REVIEW_OUTPUT_DIR)/bank-13-16-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-0"]' --review-tab-count 3 --review-focus-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-3"]' test-rig-monosynth

# Review reducing the Mono Synth step count during Play and restoring its upper bank by keyboard.
UI14F83_MONOSYNTH_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f83-monosynth-step-count-banks-review
.PHONY: web-test-ui14f83-monosynth-step-count-banks-review
web-test-ui14f83-monosynth-step-count-banks-review: web-js-check
	mkdir -p "$(UI14F83_MONOSYNTH_REVIEW_OUTPUT_DIR)"
	RIG_MONOSYNTH_STEPS_COUNT_BANKS_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F83_MONOSYNTH_REVIEW_OUTPUT_DIR)/step-count-8-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-steps"]' --review-tab-count 1 --review-focus-selector "#mono-guitar-synth-arp-steps" test-rig-monosynth
	RIG_MONOSYNTH_STEPS_COUNT_BANKS_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F83_MONOSYNTH_REVIEW_OUTPUT_DIR)/step-count-8-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-steps"]' --review-tab-count 1 --review-focus-selector "#mono-guitar-synth-arp-steps" test-rig-monosynth

# Review exact-value keyboard edit and Tab commit for Mono Guitar Synth Step 13 during Play.
UI14F84_MONOSYNTH_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f84-monosynth-exact-value-review
.PHONY: web-test-ui14f84-monosynth-exact-value-review
web-test-ui14f84-monosynth-exact-value-review: web-js-check
	mkdir -p "$(UI14F84_MONOSYNTH_REVIEW_OUTPUT_DIR)"
	RIG_MONOSYNTH_EXACT_VALUE_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F84_MONOSYNTH_REVIEW_OUTPUT_DIR)/step-13-exact-value-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-3"]' --review-tab-count 2 --review-focus-selector "#mono-guitar-synth-arp-step-13-exact-value" test-rig-monosynth
	RIG_MONOSYNTH_EXACT_VALUE_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F84_MONOSYNTH_REVIEW_OUTPUT_DIR)/step-13-exact-value-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-3"]' --review-tab-count 2 --review-focus-selector "#mono-guitar-synth-arp-step-13-exact-value" test-rig-monosynth

# Review exact-value lower/upper bounds and invalid entry for Mono Guitar Synth Step 13.
UI14F85_MONOSYNTH_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f85-monosynth-boundary-review
.PHONY: web-test-ui14f85-monosynth-step-boundary-review
web-test-ui14f85-monosynth-step-boundary-review: web-js-check
	mkdir -p "$(UI14F85_MONOSYNTH_REVIEW_OUTPUT_DIR)"
	RIG_MONOSYNTH_BOUNDARY_KEYBOARD_REVIEW=1 RIG_MONOSYNTH_BOUNDARY_REVIEW_TEXT=-99 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F85_MONOSYNTH_REVIEW_OUTPUT_DIR)/step-13-lower-bound-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-3"]' --review-tab-count 2 --review-focus-selector "#mono-guitar-synth-arp-step-13-exact-value" test-rig-monosynth
	RIG_MONOSYNTH_BOUNDARY_KEYBOARD_REVIEW=1 RIG_MONOSYNTH_BOUNDARY_REVIEW_TEXT=99 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F85_MONOSYNTH_REVIEW_OUTPUT_DIR)/step-13-upper-bound-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-3"]' --review-tab-count 2 --review-focus-selector "#mono-guitar-synth-arp-step-13-exact-value" test-rig-monosynth
	RIG_MONOSYNTH_BOUNDARY_KEYBOARD_REVIEW=1 RIG_MONOSYNTH_BOUNDARY_REVIEW_TEXT=not-a-number SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F85_MONOSYNTH_REVIEW_OUTPUT_DIR)/step-13-invalid-entry-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-3"]' --review-tab-count 2 --review-focus-selector "#mono-guitar-synth-arp-step-13-exact-value" test-rig-monosynth

# Review keyboard editing of Mono Guitar Synth Arp tempo and gate during local guitar playback.
UI14F86_MONOSYNTH_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f86-monosynth-arp-timing-review
.PHONY: web-test-ui14f86-monosynth-arp-timing-review
web-test-ui14f86-monosynth-arp-timing-review: web-js-check
	mkdir -p "$(UI14F86_MONOSYNTH_REVIEW_OUTPUT_DIR)"
	RIG_MONOSYNTH_ARP_TIMING_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F86_MONOSYNTH_REVIEW_OUTPUT_DIR)/arp-tempo-gate-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-arp" --review-tab-start-selector "#mono-guitar-synth-arp-division" --review-tab-count 2 --review-focus-selector "#mono-guitar-synth-arp-tempo-bpm-exact-value" test-rig-monosynth
	RIG_MONOSYNTH_ARP_TIMING_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F86_MONOSYNTH_REVIEW_OUTPUT_DIR)/arp-tempo-gate-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-arp" --review-tab-start-selector "#mono-guitar-synth-arp-division" --review-tab-count 2 --review-focus-selector "#mono-guitar-synth-arp-tempo-bpm-exact-value" test-rig-monosynth

# Review keyboard selection of the Mono Guitar Synth Arp subdivision during local guitar playback.
UI14F87_MONOSYNTH_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f87-monosynth-arp-division-review
.PHONY: web-test-ui14f87-monosynth-arp-division-review
web-test-ui14f87-monosynth-arp-division-review: web-js-check
	mkdir -p "$(UI14F87_MONOSYNTH_REVIEW_OUTPUT_DIR)"
	RIG_MONOSYNTH_ARP_DIVISION_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F87_MONOSYNTH_REVIEW_OUTPUT_DIR)/arp-division-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-arp" --review-tab-start-selector "#mono-guitar-synth-arp-enabled" --review-tab-count 1 --review-focus-selector "#mono-guitar-synth-arp-division" test-rig-monosynth
	RIG_MONOSYNTH_ARP_DIVISION_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F87_MONOSYNTH_REVIEW_OUTPUT_DIR)/arp-division-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-arp" --review-tab-start-selector "#mono-guitar-synth-arp-enabled" --review-tab-count 1 --review-focus-selector "#mono-guitar-synth-arp-division" test-rig-monosynth

# Review the keyboard-controlled Free Arp division and its conditional timing field during local playback.
UI14F88_MONOSYNTH_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f88-monosynth-arp-free-division-review
.PHONY: web-test-ui14f88-monosynth-arp-free-division-review
web-test-ui14f88-monosynth-arp-free-division-review: web-js-check
	mkdir -p "$(UI14F88_MONOSYNTH_REVIEW_OUTPUT_DIR)"
	RIG_MONOSYNTH_ARP_FREE_DIVISION_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F88_MONOSYNTH_REVIEW_OUTPUT_DIR)/arp-free-division-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-arp" --review-tab-start-selector "#mono-guitar-synth-arp-enabled" --review-tab-count 1 --review-focus-selector "#mono-guitar-synth-arp-free-step-ms" test-rig-monosynth
	RIG_MONOSYNTH_ARP_FREE_DIVISION_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F88_MONOSYNTH_REVIEW_OUTPUT_DIR)/arp-free-division-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-arp" --review-tab-start-selector "#mono-guitar-synth-arp-enabled" --review-tab-count 1 --review-focus-selector "#mono-guitar-synth-arp-free-step-ms" test-rig-monosynth

# Review keyboard return from Free to synced Eighth Arp division during local guitar playback.
UI14F89_MONOSYNTH_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f89-monosynth-arp-synced-return-review
.PHONY: web-test-ui14f89-monosynth-arp-synced-return-review
web-test-ui14f89-monosynth-arp-synced-return-review: web-js-check
	mkdir -p "$(UI14F89_MONOSYNTH_REVIEW_OUTPUT_DIR)"
	RIG_MONOSYNTH_ARP_SYNCED_RETURN_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F89_MONOSYNTH_REVIEW_OUTPUT_DIR)/arp-synced-return-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-arp" --review-tab-start-selector "#mono-guitar-synth-arp-enabled" --review-tab-count 1 --review-focus-selector "#mono-guitar-synth-arp-tempo-bpm-exact-value" test-rig-monosynth
	RIG_MONOSYNTH_ARP_SYNCED_RETURN_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F89_MONOSYNTH_REVIEW_OUTPUT_DIR)/arp-synced-return-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-arp" --review-tab-start-selector "#mono-guitar-synth-arp-enabled" --review-tab-count 1 --review-focus-selector "#mono-guitar-synth-arp-tempo-bpm-exact-value" test-rig-monosynth

# Review keyboard disabling and re-enabling of the Mono Guitar Synth Arp during local playback.
UI14F90_MONOSYNTH_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f90-monosynth-arp-enable-review
.PHONY: web-test-ui14f90-monosynth-arp-enable-review
web-test-ui14f90-monosynth-arp-enable-review: web-js-check
	mkdir -p "$(UI14F90_MONOSYNTH_REVIEW_OUTPUT_DIR)"
	RIG_MONOSYNTH_ARP_KEYBOARD_ENABLE_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F90_MONOSYNTH_REVIEW_OUTPUT_DIR)/arp-enable-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-arp" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-steps"]' --review-tab-count 1 --review-focus-selector "#mono-guitar-synth-arp-enabled" test-rig-monosynth
	RIG_MONOSYNTH_ARP_KEYBOARD_ENABLE_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F90_MONOSYNTH_REVIEW_OUTPUT_DIR)/arp-enable-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-arp" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-steps"]' --review-tab-count 1 --review-focus-selector "#mono-guitar-synth-arp-enabled" test-rig-monosynth

# Review keyboard adjustment of Mono Guitar Synth Arp step release during local playback.
UI14F91_MONOSYNTH_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f91-monosynth-arp-release-review
.PHONY: web-test-ui14f91-monosynth-arp-release-review
web-test-ui14f91-monosynth-arp-release-review: web-js-check
	mkdir -p "$(UI14F91_MONOSYNTH_REVIEW_OUTPUT_DIR)"
	RIG_MONOSYNTH_ARP_RELEASE_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F91_MONOSYNTH_REVIEW_OUTPUT_DIR)/arp-release-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-arp" --review-tab-start-selector "#mono-guitar-synth-arp-gate-percent-exact-value" --review-tab-count 1 --review-focus-selector "#mono-guitar-synth-arp-release-ms" test-rig-monosynth
	RIG_MONOSYNTH_ARP_RELEASE_KEYBOARD_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F91_MONOSYNTH_REVIEW_OUTPUT_DIR)/arp-release-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-arp" --review-tab-start-selector "#mono-guitar-synth-arp-gate-percent-exact-value" --review-tab-count 1 --review-focus-selector "#mono-guitar-synth-arp-release-ms" test-rig-monosynth

# Review Arp control semantics in Chromium's accessibility tree during local playback.
UI14F92_MONOSYNTH_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f92-monosynth-arp-accessibility-review
.PHONY: web-test-ui14f92-monosynth-arp-accessibility-review
web-test-ui14f92-monosynth-arp-accessibility-review: web-js-check
	mkdir -p "$(UI14F92_MONOSYNTH_REVIEW_OUTPUT_DIR)"
	UI14F92_MONOSYNTH_ARP_ACCESSIBILITY_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F92_MONOSYNTH_REVIEW_OUTPUT_DIR)/arp-accessibility-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-arp" --review-tab-start-selector "#mono-guitar-synth-arp-gate-percent-exact-value" --review-tab-count 1 --review-focus-selector "#mono-guitar-synth-arp-release-ms" test-rig-monosynth
	UI14F92_MONOSYNTH_ARP_ACCESSIBILITY_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F92_MONOSYNTH_REVIEW_OUTPUT_DIR)/arp-accessibility-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-arp" --review-tab-start-selector "#mono-guitar-synth-arp-gate-percent-exact-value" --review-tab-count 1 --review-focus-selector "#mono-guitar-synth-arp-release-ms" test-rig-monosynth

# Review Free-step accessibility semantics and hidden Tempo during local playback.
UI14F93_MONOSYNTH_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f93-monosynth-arp-free-accessibility-review
.PHONY: web-test-ui14f93-monosynth-arp-free-accessibility-review
web-test-ui14f93-monosynth-arp-free-accessibility-review: web-js-check
	mkdir -p "$(UI14F93_MONOSYNTH_REVIEW_OUTPUT_DIR)"
	UI14F93_MONOSYNTH_ARP_FREE_ACCESSIBILITY_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F93_MONOSYNTH_REVIEW_OUTPUT_DIR)/arp-free-accessibility-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-arp" --review-tab-start-selector "#mono-guitar-synth-arp-division" --review-tab-count 1 --review-focus-selector "#mono-guitar-synth-arp-free-step-ms" test-rig-monosynth
	UI14F93_MONOSYNTH_ARP_FREE_ACCESSIBILITY_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F93_MONOSYNTH_REVIEW_OUTPUT_DIR)/arp-free-accessibility-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-arp" --review-tab-start-selector "#mono-guitar-synth-arp-division" --review-tab-count 1 --review-focus-selector "#mono-guitar-synth-arp-free-step-ms" test-rig-monosynth

# Review step-bank accessibility semantics, selected state, and live editing during local playback.
UI14F94_MONOSYNTH_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f94-monosynth-bank-accessibility-review
.PHONY: web-test-ui14f94-monosynth-bank-accessibility-review
web-test-ui14f94-monosynth-bank-accessibility-review: web-js-check
	mkdir -p "$(UI14F94_MONOSYNTH_REVIEW_OUTPUT_DIR)"
	UI14F94_MONOSYNTH_BANK_ACCESSIBILITY_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F94_MONOSYNTH_REVIEW_OUTPUT_DIR)/step-banks-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-0"]' --review-tab-count 1 --review-focus-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-1"]' test-rig-monosynth
	UI14F94_MONOSYNTH_BANK_ACCESSIBILITY_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F94_MONOSYNTH_REVIEW_OUTPUT_DIR)/step-banks-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-steps" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-0"]' --review-tab-count 1 --review-focus-selector '#mono-editor .editor-pages button[aria-controls="mono-bank-1"]' test-rig-monosynth

# Review named/current scene switches and their live Perform feedback on phone and tablet.
UI14F95_PERFORM_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f95-perform-switch-accessibility-review
.PHONY: web-test-ui14f95-perform-switch-accessibility-review
web-test-ui14f95-perform-switch-accessibility-review: web-js-check
	mkdir -p "$(UI14F95_PERFORM_REVIEW_OUTPUT_DIR)"
	UI14F95_PERFORM_SWITCH_ACCESSIBILITY_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F95_PERFORM_REVIEW_OUTPUT_DIR)/perform-switches-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#perform-dialog" --review-tab-start-selector "#perform-close" --review-tab-count 1 --review-focus-selector "#scene-switches button:first-child" test-scene-keyboard
	UI14F95_PERFORM_SWITCH_ACCESSIBILITY_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F95_PERFORM_REVIEW_OUTPUT_DIR)/perform-switches-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#perform-dialog" --review-tab-start-selector "#perform-close" --review-tab-count 1 --review-focus-selector "#scene-switches button:first-child" test-scene-keyboard

# Review Mono Guitar Synth page-selector names, pressed state, and keyboard routes during local Play.
UI14F96_MONOSYNTH_PAGE_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f96-monosynth-page-accessibility-review
.PHONY: web-test-ui14f96-monosynth-page-accessibility-review
web-test-ui14f96-monosynth-page-accessibility-review: web-js-check
	mkdir -p "$(UI14F96_MONOSYNTH_PAGE_REVIEW_OUTPUT_DIR)"
	UI14F96_MONOSYNTH_PAGE_ACCESSIBILITY_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F96_MONOSYNTH_PAGE_REVIEW_OUTPUT_DIR)/mono-pages-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#mono-editor" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-voice"]' --review-tab-count 1 --review-focus-selector '#mono-editor .editor-pages button[aria-controls="mono-track"]' test-rig-monosynth
	UI14F96_MONOSYNTH_PAGE_ACCESSIBILITY_REVIEW=1 SYNTH_VOICE=fm-four-operator $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F96_MONOSYNTH_PAGE_REVIEW_OUTPUT_DIR)/mono-pages-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#mono-editor" --review-tab-start-selector '#mono-editor .editor-pages button[aria-controls="mono-voice"]' --review-tab-count 1 --review-focus-selector '#mono-editor .editor-pages button[aria-controls="mono-track"]' test-rig-monosynth

# Review compact preset export/recovery at 320x700 with keyboard focus, overflow, and 44px target checks.
UI14F97_PRESET_EXPORT_COMPACT_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f97-preset-export-compact-review
.PHONY: web-test-ui14f97-preset-export-compact-review
web-test-ui14f97-preset-export-compact-review: web-js-check
	mkdir -p "$(UI14F97_PRESET_EXPORT_COMPACT_REVIEW_OUTPUT_DIR)"
	PRESET_SHARE_KEYBOARD_EXPORT_REVIEW=1 UI14F97_PORTABLE_SHARE_COMPACT_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F97_PRESET_EXPORT_COMPACT_REVIEW_OUTPUT_DIR)/preset-export-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#preset-share-download" test-rig-export

# Review portable share import and explicit Apply at 320x700 with keyboard focus and viewport checks.
UI14F98_PRESET_IMPORT_COMPACT_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f98-preset-import-compact-review
.PHONY: web-test-ui14f98-preset-import-compact-review
web-test-ui14f98-preset-import-compact-review: web-js-check
	mkdir -p "$(UI14F98_PRESET_IMPORT_COMPACT_REVIEW_OUTPUT_DIR)"
	PRESET_SHARE_KEYBOARD_REVIEW=1 PRESET_SHARE_IMPORT_REVIEW=1 PRESET_SHARE_IMPORT_PHASE=keyboard UI14F98_COMPACT_IMPORT_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F98_PRESET_IMPORT_COMPACT_REVIEW_OUTPUT_DIR)/preset-import-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#preset-share-apply-loaded" test-rig-export

# Review compact saved-preset Delete confirmation, Cancel, focus return, and explicit deletion.
UI14F99_PRESET_DELETE_COMPACT_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f99-preset-delete-compact-review
.PHONY: web-test-ui14f99-preset-delete-compact-review
web-test-ui14f99-preset-delete-compact-review: web-js-check
	mkdir -p "$(UI14F99_PRESET_DELETE_COMPACT_REVIEW_OUTPUT_DIR)"
	PRESET_LIBRARY_KEYBOARD_REVIEW=1 PRESET_LIBRARY_COMPACT_REVIEW=1 UI14F99_PRESET_DELETE_COMPACT_REVIEW=1 UI14F99_PRESET_DELETE_COMPACT_PREVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F99_PRESET_DELETE_COMPACT_REVIEW_OUTPUT_DIR)/preset-delete-dialog-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#preset-delete-dialog" test-rig-saved
	PRESET_LIBRARY_KEYBOARD_REVIEW=1 PRESET_LIBRARY_COMPACT_REVIEW=1 UI14F99_PRESET_DELETE_COMPACT_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F99_PRESET_DELETE_COMPACT_REVIEW_OUTPUT_DIR)/preset-delete-result-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#preset-library-name" test-rig-saved

# Review saving a fresh local copy from the compact empty-library state.
UI14F100_EMPTY_LIBRARY_SAVE_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f100-empty-library-save-review
.PHONY: web-test-ui14f100-empty-library-save-review
web-test-ui14f100-empty-library-save-review: web-js-check
	mkdir -p "$(UI14F100_EMPTY_LIBRARY_SAVE_REVIEW_OUTPUT_DIR)"
	PRESET_LIBRARY_KEYBOARD_REVIEW=1 PRESET_LIBRARY_COMPACT_REVIEW=1 UI14F100_EMPTY_LIBRARY_SAVE_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F100_EMPTY_LIBRARY_SAVE_REVIEW_OUTPUT_DIR)/preset-empty-library-resaved-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#preset-library-save" test-rig-saved

# Review compact saved-preset controls and live status in Chromium's accessibility tree.
UI14F101_PRESET_LIBRARY_ACCESSIBILITY_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f101-preset-library-accessibility-review
.PHONY: web-test-ui14f101-preset-library-accessibility-review
web-test-ui14f101-preset-library-accessibility-review: web-js-check
	mkdir -p "$(UI14F101_PRESET_LIBRARY_ACCESSIBILITY_REVIEW_OUTPUT_DIR)"
	PRESET_LIBRARY_KEYBOARD_REVIEW=1 PRESET_LIBRARY_COMPACT_REVIEW=1 UI14F100_EMPTY_LIBRARY_SAVE_REVIEW=1 UI14F101_PRESET_LIBRARY_ACCESSIBILITY_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F101_PRESET_LIBRARY_ACCESSIBILITY_REVIEW_OUTPUT_DIR)/preset-library-accessibility-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#preset-library-select" test-rig-saved

.PHONY: web-test-rig-note
web-test-rig-note: web-js-check
	$(PYTHON) scripts/web.py test-rig-note

# Run the Note Generator Save Rig flow and capture its selected editor viewport.
.PHONY: web-test-rig-note-review
web-test-rig-note-review: web-js-check
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI_REVIEW_OUTPUT)" --review-width "$(UI_REVIEW_WIDTH)" --review-height "$(UI_REVIEW_HEIGHT)" --review-mobile "$(UI_REVIEW_MOBILE)" --review-selector "$(UI_REVIEW_SELECTOR)" test-rig-note

.PHONY: web-test-rig-grain
web-test-rig-grain: web-js-check
	$(PYTHON) scripts/web.py test-rig-grain

.PHONY: web-test-rig-pitch-feedback
web-test-rig-pitch-feedback: web-js-check
	$(PYTHON) scripts/web.py test-rig-pitch-feedback

.PHONY: web-test-rig-sustain
web-test-rig-sustain: web-js-check
	$(PYTHON) scripts/web.py test-rig-sustain

.PHONY: web-test-rig-shimmer
web-test-rig-shimmer: web-js-check
	$(PYTHON) scripts/web.py test-rig-shimmer

.PHONY: web-test-rig-convolution
web-test-rig-convolution: web-js-check
	$(PYTHON) scripts/web.py test-rig-convolution

.PHONY: web-test-rig-five-eq
web-test-rig-five-eq: web-js-check
	$(PYTHON) scripts/web.py test-rig-five-eq

.PHONY: web-test-rig-phrase
web-test-rig-phrase: web-js-check
	$(PYTHON) scripts/web.py test-rig-phrase

.PHONY: web-test-rig-enhancer
web-test-rig-enhancer: web-js-check
	$(PYTHON) scripts/web.py test-rig-enhancer

.PHONY: web-test-rig-resonant-delay
web-test-rig-resonant-delay: web-js-check
	$(PYTHON) scripts/web.py test-rig-resonant-delay

.PHONY: web-test-rig-scene-order
web-test-rig-scene-order: web-js-check
	$(PYTHON) scripts/web.py test-rig-scene-order

.PHONY: web-test-rig-drag
web-test-rig-drag: web-js-check
	$(PYTHON) scripts/web.py test-rig-drag

.PHONY: web-test-rig-move
web-test-rig-move: web-js-check
	$(PYTHON) scripts/web.py test-rig-move

.PHONY: web-test-rig-scene-share
web-test-rig-scene-share: web-js-check
	$(PYTHON) scripts/web.py test-rig-scene-share

.PHONY: web-test-rig-scene-drives
web-test-rig-scene-drives: web-js-check
	$(PYTHON) scripts/web.py test-rig-scene-drives

.PHONY: web-test-rig-drive-preset
web-test-rig-drive-preset: web-js-check
	$(PYTHON) scripts/web.py test-rig-drive-preset

.PHONY: web-test-rig-capture-fir
web-test-rig-capture-fir: web-js-check
	$(PYTHON) scripts/web.py test-rig-capture-fir

.PHONY: web-test-rig-capture
web-test-rig-capture: web-js-check
	$(PYTHON) scripts/web.py test-rig-capture

.PHONY: web-test-rig-saved
web-test-rig-saved: web-js-check
	$(PYTHON) scripts/web.py test-rig-saved

.PHONY: web-test-rig-recovery
web-test-rig-recovery: web-js-check
	$(PYTHON) scripts/web.py test-rig-recovery

.PHONY: web-test-rig-export
web-test-rig-export: web-js-check
	$(PYTHON) scripts/web.py test-rig-export

.PHONY: web-test-rig-copy-order
web-test-rig-copy-order: web-js-check
	$(PYTHON) scripts/web.py test-rig-copy-order

.PHONY: web-test-rig-order
web-test-rig-order: web-js-check
	$(PYTHON) scripts/web.py test-rig-order

.PHONY: web-test-rig-replace
web-test-rig-replace: web-js-check
	$(PYTHON) scripts/web.py test-rig-replace

# Review grouped effect search, keyboard replacement, cancellation, and live guitar at phone and desktop widths.
RIG_REPLACE_KEYBOARD_REVIEW_BASE ?= /tmp/multifx-rig-replace-keyboard-review
.PHONY: web-test-rig-replace-keyboard-review
web-test-rig-replace-keyboard-review: web-js-check
	RIG_CHANGE_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(RIG_REPLACE_KEYBOARD_REVIEW_BASE)-mobile.png" --review-width 390 --review-height 844 --review-mobile true --review-selector ".rig-change-tool" test-rig-replace
	RIG_CHANGE_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(RIG_REPLACE_KEYBOARD_REVIEW_BASE)-desktop.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector ".rig-change-tool" test-rig-replace

# Review compact categorized Add/Replace, cancellation, keyboard focus, and local playback.
UI14F51_COMPACT_ADD_REPLACE_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f51-compact-add-replace-review
.PHONY: web-test-ui14f51-compact-add-replace-review
web-test-ui14f51-compact-add-replace-review: web-js-check
	mkdir -p "$(UI14F51_COMPACT_ADD_REPLACE_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py --review-width 320 --review-height 700 --review-mobile true test-rig-replace
	RIG_CHANGE_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F51_COMPACT_ADD_REPLACE_REVIEW_OUTPUT_DIR)/categorized-add-replace-cancel-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector ".rig-change-tool" test-rig-replace

# Review compact keyboard Add and Keep with local guitar playback.
UI14F52_COMPACT_ADD_KEEP_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f52-compact-add-keep-review
.PHONY: web-test-ui14f52-compact-add-keep-review
web-test-ui14f52-compact-add-keep-review: web-js-check
	mkdir -p "$(UI14F52_COMPACT_ADD_KEEP_REVIEW_OUTPUT_DIR)"
	RIG_CHANGE_ADD_KEEP_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F52_COMPACT_ADD_KEEP_REVIEW_OUTPUT_DIR)/categorized-add-keep-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#active-rig-effects" test-rig-replace

# Review the compact categorized Add/Keep path with real mobile touch input.
UI14F53_COMPACT_ADD_KEEP_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f53-compact-add-keep-review
.PHONY: web-test-ui14f53-compact-add-keep-review
web-test-ui14f53-compact-add-keep-review: web-js-check
	mkdir -p "$(UI14F53_COMPACT_ADD_KEEP_REVIEW_OUTPUT_DIR)"
	RIG_CHANGE_ADD_KEEP_TOUCH_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F53_COMPACT_ADD_KEEP_REVIEW_OUTPUT_DIR)/touch-add-keep-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#vibrato-editor" test-rig-replace

# Review compact touch editing of a mapped parameter with local guitar playback.
UI14F54_TOUCH_PARAMETER_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f54-touch-parameter-review
.PHONY: web-test-ui14f54-compact-touch-parameter-review
web-test-ui14f54-compact-touch-parameter-review: web-js-check
	mkdir -p "$(UI14F54_TOUCH_PARAMETER_REVIEW_OUTPUT_DIR)"
	RIG_CHANGE_TOUCH_PARAMETER_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F54_TOUCH_PARAMETER_REVIEW_OUTPUT_DIR)/touch-vibrato-rate-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#vibrato-editor" test-rig-replace

# Review compact touch bypass and re-enable with continuous local guitar playback.
UI14F55_TOUCH_BYPASS_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f55-touch-bypass-review
.PHONY: web-test-ui14f55-compact-touch-bypass-review
web-test-ui14f55-compact-touch-bypass-review: web-js-check
	mkdir -p "$(UI14F55_TOUCH_BYPASS_REVIEW_OUTPUT_DIR)"
	RIG_TOUCH_BYPASS_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F55_TOUCH_BYPASS_REVIEW_OUTPUT_DIR)/bypass-enable-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector ".active-rig-overview" test-rig-handoff

# Review compact touch drag ordering and its visible signal-order feedback with live playback.
UI14F56_COMPACT_TOUCH_RIG_REORDER_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f56-compact-touch-reorder-review
.PHONY: web-test-ui14f56-compact-touch-rig-reorder-review
web-test-ui14f56-compact-touch-rig-reorder-review: web-js-check
	mkdir -p "$(UI14F56_COMPACT_TOUCH_RIG_REORDER_REVIEW_OUTPUT_DIR)"
	UI14F56_COMPACT_TOUCH_RIG_REORDER_REVIEW=1 UI14F56_TOUCH_INSERTION_SCREENSHOT="$(UI14F56_COMPACT_TOUCH_RIG_REORDER_REVIEW_OUTPUT_DIR)/touch-insertion-marker-320x700.png" $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F56_COMPACT_TOUCH_RIG_REORDER_REVIEW_OUTPUT_DIR)/touch-rig-reorder-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#active-rig-title" test-rig-drag

# Review compact keyboard reorder, visible focus, and live playback continuity.
UI14F57_COMPACT_KEYBOARD_RIG_REORDER_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f57-compact-keyboard-reorder-review
.PHONY: web-test-ui14f57-compact-keyboard-rig-reorder-review
web-test-ui14f57-compact-keyboard-rig-reorder-review: web-js-check
	mkdir -p "$(UI14F57_COMPACT_KEYBOARD_RIG_REORDER_REVIEW_OUTPUT_DIR)"
	RIG_REORDER_KEYBOARD_REVIEW=1 RIG_REORDER_COMPACT_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F57_COMPACT_KEYBOARD_RIG_REORDER_REVIEW_OUTPUT_DIR)/keyboard-rig-reorder-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#rig-editor" test-rig-move

# Review live-rig movement controls at phone, tablet, and desktop widths.
RIG_REORDER_REVIEW_BASE ?= /tmp/multifx-rig-reorder-review
.PHONY: web-test-rig-reorder-review
web-test-rig-reorder-review: web-js-check
	RIG_REORDER_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(RIG_REORDER_REVIEW_BASE)-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-editor" test-rig-move
	RIG_REORDER_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(RIG_REORDER_REVIEW_BASE)-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#rig-editor" test-rig-move
	RIG_REORDER_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(RIG_REORDER_REVIEW_BASE)-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#rig-editor" test-rig-move

.PHONY: web-test-rig-wah
web-test-rig-wah: web-js-check
	$(PYTHON) scripts/web.py test-rig-wah

.PHONY: web-test-rig-cuts
web-test-rig-cuts: web-js-check
	$(PYTHON) scripts/web.py test-rig-cuts

.PHONY: web-test-rig-bas
web-test-rig-bas: web-js-check
	$(PYTHON) scripts/web.py test-rig-bas

.PHONY: web-test-rig-mbd
web-test-rig-mbd: web-js-check
	$(PYTHON) scripts/web.py test-rig-mbd

.PHONY: web-test-rig-tbt
web-test-rig-tbt: web-js-check
	$(PYTHON) scripts/web.py test-rig-tbt

.PHONY: web-test-rig-tsd
web-test-rig-tsd: web-js-check
	$(PYTHON) scripts/web.py test-rig-tsd

.PHONY: web-test-rig-shv
web-test-rig-shv: web-js-check
	$(PYTHON) scripts/web.py test-rig-shv

.PHONY: web-test-rig-fbk
web-test-rig-fbk: web-js-check
	$(PYTHON) scripts/web.py test-rig-fbk

.PHONY: web-test-rig-pbd
web-test-rig-pbd: web-js-check
	$(PYTHON) scripts/web.py test-rig-pbd

.PHONY: web-test-rig-csh
web-test-rig-csh: web-js-check
	$(PYTHON) scripts/web.py test-rig-csh

.PHONY: web-test-rig-bpp
web-test-rig-bpp: web-js-check
	$(PYTHON) scripts/web.py test-rig-bpp

.PHONY: web-test-rig-rrv
web-test-rig-rrv: web-js-check
	$(PYTHON) scripts/web.py test-rig-rrv

.PHONY: web-test-rig-elv
web-test-rig-elv: web-js-check
	$(PYTHON) scripts/web.py test-rig-elv

.PHONY: web-test-rig-pbx
web-test-rig-pbx: web-js-check
	$(PYTHON) scripts/web.py test-rig-pbx

.PHONY: web-test-rig-acs
web-test-rig-acs: web-js-check
	$(PYTHON) scripts/web.py test-rig-acs

.PHONY: web-test-rig-tes
web-test-rig-tes: web-js-check
	$(PYTHON) scripts/web.py test-rig-tes

.PHONY: web-test-rig-ccx
web-test-rig-ccx: web-js-check
	$(PYTHON) scripts/web.py test-rig-ccx

.PHONY: web-test-rig-cex
web-test-rig-cex: web-js-check
	$(PYTHON) scripts/web.py test-rig-cex

.PHONY: web-test-rig-dbl
web-test-rig-dbl: web-js-check
	$(PYTHON) scripts/web.py test-rig-dbl

.PHONY: web-test-rig-hsp
web-test-rig-hsp: web-js-check
	$(PYTHON) scripts/web.py test-rig-hsp

.PHONY: web-test-rig-nlr
web-test-rig-nlr: web-js-check
	$(PYTHON) scripts/web.py test-rig-nlr

.PHONY: web-test-rig-rat
web-test-rig-rat: web-js-check
	$(PYTHON) scripts/web.py test-rig-rat

.PHONY: web-test-rig-ldr
web-test-rig-ldr: web-js-check
	$(PYTHON) scripts/web.py test-rig-ldr

.PHONY: web-test-rig-tlp
web-test-rig-tlp: web-js-check
	$(PYTHON) scripts/web.py test-rig-tlp

.PHONY: web-test-rig-tsf
web-test-rig-tsf: web-js-check
	$(PYTHON) scripts/web.py test-rig-tsf

.PHONY: web-test-rig-flr
web-test-rig-flr: web-js-check
	$(PYTHON) scripts/web.py test-rig-flr

.PHONY: web-test-rig-drm
web-test-rig-drm: web-js-check
	$(PYTHON) scripts/web.py test-rig-drm

.PHONY: web-test-rig-euc
web-test-rig-euc: web-js-check
	$(PYTHON) scripts/web.py test-rig-euc

.PHONY: web-test-rig-ess
web-test-rig-ess: web-js-check
	$(PYTHON) scripts/web.py test-rig-ess

.PHONY: web-test-rig-frs
web-test-rig-frs: web-js-check
	$(PYTHON) scripts/web.py test-rig-frs

.PHONY: web-test-rig-prm
web-test-rig-prm: web-js-check
	$(PYTHON) scripts/web.py test-rig-prm

.PHONY: web-test-rig-fsd
web-test-rig-fsd: web-js-check
	$(PYTHON) scripts/web.py test-rig-fsd

.PHONY: web-test-rig-c3d
web-test-rig-c3d: web-js-check
	$(PYTHON) scripts/web.py test-rig-c3d

.PHONY: web-test-rig-fdh
web-test-rig-fdh: web-js-check
	$(PYTHON) scripts/web.py test-rig-fdh

.PHONY: web-test-rig-speq
web-test-rig-speq: web-js-check
	$(PYTHON) scripts/web.py test-rig-speq

.PHONY: web-test-rig-xeq
web-test-rig-xeq: web-js-check
	$(PYTHON) scripts/web.py test-rig-xeq

.PHONY: web-test-chromatic-transfer
web-test-chromatic-transfer:
	$(NODE) --test web/chromatic_transfer_test.mjs

.PHONY: web-test-rig-fchr
web-test-rig-fchr: web-js-check web-test-chromatic-transfer
	$(PYTHON) scripts/web.py test-rig-fchr

.PHONY: web-test-rig-mutant
web-test-rig-mutant: web-js-check
	$(PYTHON) scripts/web.py test-rig-mutant

.PHONY: web-test-rig-heel
web-test-rig-heel: web-js-check
	$(PYTHON) scripts/web.py test-rig-heel

.PHONY: web-test-rig-pdet
web-test-rig-pdet: web-js-check
	$(PYTHON) scripts/web.py test-rig-pdet

.PHONY: web-test-rig-osc4
web-test-rig-osc4: web-js-check
	$(PYTHON) scripts/web.py test-rig-osc4

.PHONY: web-test-rig-uvibe
web-test-rig-uvibe: web-js-check
	$(PYTHON) scripts/web.py test-rig-uvibe

.PHONY: web-test-rig-vibra
web-test-rig-vibra: web-js-check
	$(PYTHON) scripts/web.py test-rig-vibra

.PHONY: web-test-rig-btrem
web-test-rig-btrem: web-js-check
	$(PYTHON) scripts/web.py test-rig-btrem

.PHONY: web-test-rig-optrem
web-test-rig-optrem: web-js-check
	$(PYTHON) scripts/web.py test-rig-optrem

.PHONY: web-test-rig-eqfive
web-test-rig-eqfive: web-js-check
	$(PYTHON) scripts/web.py test-rig-eqfive

.PHONY: web-test-rig-dtake
web-test-rig-dtake: web-js-check
	$(PYTHON) scripts/web.py test-rig-dtake

.PHONY: web-test-rig-odiv
web-test-rig-odiv: web-js-check
	$(PYTHON) scripts/web.py test-rig-odiv

.PHONY: web-test-rig-cir
web-test-rig-cir: web-js-check
	$(PYTHON) scripts/web.py test-rig-cir

.PHONY: web-test-rig-cpd
web-test-rig-cpd: web-js-check
	$(PYTHON) scripts/web.py test-rig-cpd

.PHONY: web-test-rig-dlp
web-test-rig-dlp: web-js-check
	$(PYTHON) scripts/web.py test-rig-dlp

.PHONY: web-test-rig-strem
web-test-rig-strem: web-js-check
	$(PYTHON) scripts/web.py test-rig-strem

.PHONY: web-test-rig-sf
web-test-rig-sf: web-js-check
	$(PYTHON) scripts/web.py test-rig-sf

.PHONY: web-test-rig-peak
web-test-rig-peak: web-js-check
	$(PYTHON) scripts/web.py test-rig-peak

.PHONY: web-test-rig-outgain
web-test-rig-outgain: web-js-check
	$(PYTHON) scripts/web.py test-rig-outgain

.PHONY: web-test-rig-vp
web-test-rig-vp: web-js-check
	$(PYTHON) scripts/web.py test-rig-vp
	$(PYTHON) scripts/web.py test-rig-vp-save
	$(PYTHON) scripts/web.py test-rig-vp-recovery

.PHONY: web-test-rig-vp-recovery
web-test-rig-vp-recovery: web-js-check
	$(PYTHON) scripts/web.py test-rig-vp-recovery

.PHONY: web-test-rig-sfilter
web-test-rig-sfilter: web-js-check
	$(PYTHON) scripts/web.py test-rig-sfilter
	$(PYTHON) scripts/web.py test-rig-sfilter-save
	$(PYTHON) scripts/web.py test-rig-sfilter-recovery

.PHONY: web-test-rig-sfilter-recovery
web-test-rig-sfilter-recovery: web-js-check
	$(PYTHON) scripts/web.py test-rig-sfilter-recovery

.PHONY: web-test-rig-sfd
web-test-rig-sfd: web-js-check
	$(PYTHON) scripts/web.py test-rig-sfd
	$(PYTHON) scripts/web.py test-rig-sfd-save
	$(PYTHON) scripts/web.py test-rig-sfd-recovery

.PHONY: web-test-rig-hold
web-test-rig-hold: web-js-check
	$(PYTHON) scripts/web.py test-rig-hold
	$(PYTHON) scripts/web.py test-rig-hold-save
	$(PYTHON) scripts/web.py test-rig-hold-recovery

.PHONY: web-test-rig-pan
web-test-rig-pan: web-js-check
	$(PYTHON) scripts/web.py test-rig-pan

.PHONY: web-test-rig-ash
web-test-rig-ash: web-js-check
	$(PYTHON) scripts/web.py test-rig-ash

.PHONY: web-test-rig-xvr
web-test-rig-xvr: web-js-check
	$(PYTHON) scripts/web.py test-rig-xvr

.PHONY: web-test-rig-xvr-save
web-test-rig-xvr-save: web-js-check
	$(PYTHON) scripts/web.py test-rig-xvr-save

.PHONY: web-test-rig-xvr-recovery
web-test-rig-xvr-recovery: web-js-check
	$(PYTHON) scripts/web.py test-rig-xvr-recovery

.PHONY: web-test-rig-rbd
web-test-rig-rbd: web-js-check
	$(PYTHON) scripts/web.py test-rig-rbd
	$(PYTHON) scripts/web.py test-rig-rbd-save
	$(PYTHON) scripts/web.py test-rig-rbd-recovery

.PHONY: web-test-rig-rbb
web-test-rig-rbb: web-js-check
	$(PYTHON) scripts/web.py test-rig-rbb
	$(PYTHON) scripts/web.py test-rig-rbb-save
	$(PYTHON) scripts/web.py test-rig-rbb-recovery

.PHONY: web-test-rig-ofuzz
web-test-rig-ofuzz: web-js-check
	$(PYTHON) scripts/web.py test-rig-ofuzz

.PHONY: web-test-rig-ofuzz-save
web-test-rig-ofuzz-save: web-js-check
	$(PYTHON) scripts/web.py test-rig-ofuzz-save

.PHONY: web-test-rig-ofuzz-recovery
web-test-rig-ofuzz-recovery: web-js-check
	$(PYTHON) scripts/web.py test-rig-ofuzz-recovery

.PHONY: web-test-rig-tape
web-test-rig-tape: web-js-check
	$(PYTHON) scripts/web.py test-rig-tape

.PHONY: web-test-rig-tape-save
web-test-rig-tape-save: web-js-check
	$(PYTHON) scripts/web.py test-rig-tape-save

.PHONY: web-test-rig-am
web-test-rig-am: web-js-check
	$(PYTHON) scripts/web.py test-rig-am

.PHONY: web-test-rig-octo
web-test-rig-octo: web-js-check
	$(PYTHON) scripts/web.py test-rig-octo

.PHONY: web-test-rig-tzf
web-test-rig-tzf: web-js-check
	$(PYTHON) scripts/web.py test-rig-tzf

.PHONY: web-test-rig-merc
web-test-rig-merc: web-js-check
	$(PYTHON) scripts/web.py test-rig-merc

# Review Three-Stage Distortion and Through-Zero Flanger persistence in phone/desktop Chromium.
UI14D90_MERCATOR_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14d90-mercator-persistence
.PHONY: web-test-ui14d90-mercator-persistence-review
web-test-ui14d90-mercator-persistence-review: web-js-check
	mkdir -p "$(UI14D90_MERCATOR_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D90_MERCATOR_REVIEW_OUTPUT_DIR)/mercator-scene-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#scene-editor" test-rig-merc
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D90_MERCATOR_REVIEW_OUTPUT_DIR)/mercator-scene-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#scene-editor" test-rig-merc
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D90_MERCATOR_REVIEW_OUTPUT_DIR)/mercator-save-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-save-name" test-rig-merc
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D90_MERCATOR_REVIEW_OUTPUT_DIR)/mercator-save-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#rig-save-name" test-rig-merc

# Review full Through-Zero Flanger Save Rig and scene persistence in Chromium.
UI14D91_TZF_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14d91-tzf-persistence
.PHONY: web-test-ui14d91-tzf-persistence-review
web-test-ui14d91-tzf-persistence-review: web-js-check
	mkdir -p "$(UI14D91_TZF_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D91_TZF_REVIEW_OUTPUT_DIR)/tzf-scene-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#scene-editor" test-rig-merc
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D91_TZF_REVIEW_OUTPUT_DIR)/tzf-scene-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#scene-editor" test-rig-merc
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D91_TZF_REVIEW_OUTPUT_DIR)/tzf-save-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-save-name" test-rig-merc
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D91_TZF_REVIEW_OUTPUT_DIR)/tzf-save-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#rig-save-name" test-rig-merc

# Review Octobot Play, Save Rig, and scene persistence at phone and desktop viewports.
UI14D92_OCTOBOT_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14d92-octobot-persistence
.PHONY: web-test-ui14d92-octobot-persistence-review
web-test-ui14d92-octobot-persistence-review: web-js-check
	mkdir -p "$(UI14D92_OCTOBOT_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D92_OCTOBOT_REVIEW_OUTPUT_DIR)/octobot-scene-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#effect-scene-name" test-rig-octo
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D92_OCTOBOT_REVIEW_OUTPUT_DIR)/octobot-scene-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#effect-scene-name" test-rig-octo
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D92_OCTOBOT_REVIEW_OUTPUT_DIR)/octobot-save-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-save-name" test-rig-octo
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D92_OCTOBOT_REVIEW_OUTPUT_DIR)/octobot-save-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#rig-save-name" test-rig-octo

# Review AM Ring Mod scene and Save Rig persistence at phone and desktop viewports.
UI14D93_AM_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14d93-am-ring-mod-persistence
.PHONY: web-test-ui14d93-am-ring-mod-persistence-review
web-test-ui14d93-am-ring-mod-persistence-review: web-js-check
	mkdir -p "$(UI14D93_AM_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D93_AM_REVIEW_OUTPUT_DIR)/am-scene-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#effect-scene-name" test-rig-am
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D93_AM_REVIEW_OUTPUT_DIR)/am-scene-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#effect-scene-name" test-rig-am
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D93_AM_REVIEW_OUTPUT_DIR)/am-save-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-save-name" test-rig-am
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D93_AM_REVIEW_OUTPUT_DIR)/am-save-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#rig-save-name" test-rig-am

# Review Tape Echo save, local-library apply and scene persistence at phone and desktop widths.
UI14D94_TAPE_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14d94-tape-echo-persistence
.PHONY: web-test-ui14d94-tape-echo-persistence-review
web-test-ui14d94-tape-echo-persistence-review: web-js-check
	mkdir -p "$(UI14D94_TAPE_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D94_TAPE_REVIEW_OUTPUT_DIR)/tape-scene-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#effect-scene-name" test-rig-tape
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D94_TAPE_REVIEW_OUTPUT_DIR)/tape-scene-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#effect-scene-name" test-rig-tape
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D94_TAPE_REVIEW_OUTPUT_DIR)/tape-save-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-save-name" test-rig-tape-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D94_TAPE_REVIEW_OUTPUT_DIR)/tape-save-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#rig-save-name" test-rig-tape-save

# Review Octave Fuzz preset recovery and scene/share persistence at phone and desktop widths.
UI14D95_OFUZZ_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14d95-octave-fuzz-persistence
.PHONY: web-test-ui14d95-octave-fuzz-persistence-review
web-test-ui14d95-octave-fuzz-persistence-review: web-js-check
	mkdir -p "$(UI14D95_OFUZZ_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D95_OFUZZ_REVIEW_OUTPUT_DIR)/ofuzz-scene-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#effect-scene-name" test-rig-ofuzz
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D95_OFUZZ_REVIEW_OUTPUT_DIR)/ofuzz-scene-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#effect-scene-name" test-rig-ofuzz
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D95_OFUZZ_REVIEW_OUTPUT_DIR)/ofuzz-save-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-save-name" test-rig-ofuzz-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D95_OFUZZ_REVIEW_OUTPUT_DIR)/ofuzz-save-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#rig-save-name" test-rig-ofuzz-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D95_OFUZZ_REVIEW_OUTPUT_DIR)/ofuzz-recovery-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#preset-recovery" test-rig-ofuzz-recovery
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D95_OFUZZ_REVIEW_OUTPUT_DIR)/ofuzz-recovery-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#preset-recovery" test-rig-ofuzz-recovery

# Review Stereo Crossover preset, recovery, and scene persistence at phone and desktop widths.
UI14D96_XVR_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14d96-stereo-crossover-persistence
.PHONY: web-test-ui14d96-stereo-crossover-persistence-review
web-test-ui14d96-stereo-crossover-persistence-review: web-js-check
	mkdir -p "$(UI14D96_XVR_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D96_XVR_REVIEW_OUTPUT_DIR)/xvr-scene-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#effect-scene-name" test-rig-xvr
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D96_XVR_REVIEW_OUTPUT_DIR)/xvr-scene-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#effect-scene-name" test-rig-xvr
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D96_XVR_REVIEW_OUTPUT_DIR)/xvr-save-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-save-name" test-rig-xvr-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D96_XVR_REVIEW_OUTPUT_DIR)/xvr-save-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#rig-save-name" test-rig-xvr-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D96_XVR_REVIEW_OUTPUT_DIR)/xvr-recovery-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#preset-draft-name" test-rig-xvr-recovery
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D96_XVR_REVIEW_OUTPUT_DIR)/xvr-recovery-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#preset-draft-name" test-rig-xvr-recovery

UI14D97_ASHEVILLE_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14d97-asheville-persistence
.PHONY: web-test-ui14d97-asheville-persistence-review
web-test-ui14d97-asheville-persistence-review: web-js-check web-test-preset-process-order
	mkdir -p "$(UI14D97_ASHEVILLE_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D97_ASHEVILLE_REVIEW_OUTPUT_DIR)/asheville-scene-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#effect-scene-name" test-rig-ash
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D97_ASHEVILLE_REVIEW_OUTPUT_DIR)/asheville-scene-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#effect-scene-name" test-rig-ash
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D97_ASHEVILLE_REVIEW_OUTPUT_DIR)/asheville-save-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-save-name" test-rig-ash-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D97_ASHEVILLE_REVIEW_OUTPUT_DIR)/asheville-save-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#rig-save-name" test-rig-ash-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D97_ASHEVILLE_REVIEW_OUTPUT_DIR)/asheville-recovery-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#preset-draft-name" test-rig-ash-recovery
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D97_ASHEVILLE_REVIEW_OUTPUT_DIR)/asheville-recovery-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#preset-draft-name" test-rig-ash-recovery

UI14D98_ROCK_BOX_DIST_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14d98-rock-box-dist-persistence
.PHONY: web-test-ui14d98-rock-box-dist-persistence-review
web-test-ui14d98-rock-box-dist-persistence-review: web-js-check web-test-preset-process-order
	mkdir -p "$(UI14D98_ROCK_BOX_DIST_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D98_ROCK_BOX_DIST_REVIEW_OUTPUT_DIR)/rock-box-dist-scene-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#effect-scene-name" test-rig-rbd
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D98_ROCK_BOX_DIST_REVIEW_OUTPUT_DIR)/rock-box-dist-scene-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#effect-scene-name" test-rig-rbd
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D98_ROCK_BOX_DIST_REVIEW_OUTPUT_DIR)/rock-box-dist-save-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-save-name" test-rig-rbd-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D98_ROCK_BOX_DIST_REVIEW_OUTPUT_DIR)/rock-box-dist-save-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#rig-save-name" test-rig-rbd-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D98_ROCK_BOX_DIST_REVIEW_OUTPUT_DIR)/rock-box-dist-recovery-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#preset-draft-name" test-rig-rbd-recovery
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D98_ROCK_BOX_DIST_REVIEW_OUTPUT_DIR)/rock-box-dist-recovery-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#preset-draft-name" test-rig-rbd-recovery

UI14D99_ROCK_BOX_BOOST_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14d99-rock-box-boost-persistence
.PHONY: web-test-ui14d99-rock-box-boost-persistence-review
web-test-ui14d99-rock-box-boost-persistence-review: web-js-check web-test-preset-process-order
	mkdir -p "$(UI14D99_ROCK_BOX_BOOST_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D99_ROCK_BOX_BOOST_REVIEW_OUTPUT_DIR)/rock-box-boost-scene-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#effect-scene-name" test-rig-rbb
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D99_ROCK_BOX_BOOST_REVIEW_OUTPUT_DIR)/rock-box-boost-scene-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#effect-scene-name" test-rig-rbb
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D99_ROCK_BOX_BOOST_REVIEW_OUTPUT_DIR)/rock-box-boost-save-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-save-name" test-rig-rbb-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D99_ROCK_BOX_BOOST_REVIEW_OUTPUT_DIR)/rock-box-boost-save-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#rig-save-name" test-rig-rbb-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D99_ROCK_BOX_BOOST_REVIEW_OUTPUT_DIR)/rock-box-boost-recovery-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#preset-draft-name" test-rig-rbb-recovery
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D99_ROCK_BOX_BOOST_REVIEW_OUTPUT_DIR)/rock-box-boost-recovery-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#preset-draft-name" test-rig-rbb-recovery

UI14D100_STEREO_PANNER_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14d100-stereo-panner-persistence
.PHONY: web-test-ui14d100-stereo-panner-persistence-review
web-test-ui14d100-stereo-panner-persistence-review: web-js-check web-test-preset-process-order
	mkdir -p "$(UI14D100_STEREO_PANNER_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D100_STEREO_PANNER_REVIEW_OUTPUT_DIR)/stereo-panner-scene-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#effect-scene-name" test-rig-pan
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D100_STEREO_PANNER_REVIEW_OUTPUT_DIR)/stereo-panner-scene-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#effect-scene-name" test-rig-pan
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D100_STEREO_PANNER_REVIEW_OUTPUT_DIR)/stereo-panner-save-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-save-name" test-rig-pan-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D100_STEREO_PANNER_REVIEW_OUTPUT_DIR)/stereo-panner-save-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#rig-save-name" test-rig-pan-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D100_STEREO_PANNER_REVIEW_OUTPUT_DIR)/stereo-panner-recovery-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#preset-draft-name" test-rig-pan-recovery
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D100_STEREO_PANNER_REVIEW_OUTPUT_DIR)/stereo-panner-recovery-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#preset-draft-name" test-rig-pan-recovery

UI14D101_POLY_SUSTAIN_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14d101-poly-sustain-persistence
.PHONY: web-test-ui14d101-poly-sustain-persistence-review
web-test-ui14d101-poly-sustain-persistence-review: web-js-check web-test-preset-process-order
	mkdir -p "$(UI14D101_POLY_SUSTAIN_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D101_POLY_SUSTAIN_REVIEW_OUTPUT_DIR)/poly-sustain-scene-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#effect-scene-name" test-rig-hold
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D101_POLY_SUSTAIN_REVIEW_OUTPUT_DIR)/poly-sustain-scene-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#effect-scene-name" test-rig-hold
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D101_POLY_SUSTAIN_REVIEW_OUTPUT_DIR)/poly-sustain-save-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-save-name" test-rig-hold-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D101_POLY_SUSTAIN_REVIEW_OUTPUT_DIR)/poly-sustain-save-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#rig-save-name" test-rig-hold-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D101_POLY_SUSTAIN_REVIEW_OUTPUT_DIR)/poly-sustain-recovery-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#preset-draft-name" test-rig-hold-recovery
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D101_POLY_SUSTAIN_REVIEW_OUTPUT_DIR)/poly-sustain-recovery-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#preset-draft-name" test-rig-hold-recovery

UI14D102_STEP_FILTER_DELAY_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14d102-step-filter-delay-persistence
.PHONY: web-test-ui14d102-step-filter-delay-persistence-review
web-test-ui14d102-step-filter-delay-persistence-review: web-js-check web-test-preset-process-order
	mkdir -p "$(UI14D102_STEP_FILTER_DELAY_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D102_STEP_FILTER_DELAY_REVIEW_OUTPUT_DIR)/step-filter-delay-scene-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#effect-scene-name" test-rig-sfd
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D102_STEP_FILTER_DELAY_REVIEW_OUTPUT_DIR)/step-filter-delay-scene-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#effect-scene-name" test-rig-sfd
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D102_STEP_FILTER_DELAY_REVIEW_OUTPUT_DIR)/step-filter-delay-save-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-save-name" test-rig-sfd-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D102_STEP_FILTER_DELAY_REVIEW_OUTPUT_DIR)/step-filter-delay-save-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#rig-save-name" test-rig-sfd-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D102_STEP_FILTER_DELAY_REVIEW_OUTPUT_DIR)/step-filter-delay-recovery-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#preset-draft-name" test-rig-sfd-recovery
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D102_STEP_FILTER_DELAY_REVIEW_OUTPUT_DIR)/step-filter-delay-recovery-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#preset-draft-name" test-rig-sfd-recovery

UI14D103_VOLUME_PAN_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14d103-volume-pan-persistence
.PHONY: web-test-ui14d103-volume-pan-persistence-review
web-test-ui14d103-volume-pan-persistence-review: web-js-check web-test-preset-process-order
	mkdir -p "$(UI14D103_VOLUME_PAN_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D103_VOLUME_PAN_REVIEW_OUTPUT_DIR)/volume-pan-scene-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#effect-scene-name" test-rig-vp
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D103_VOLUME_PAN_REVIEW_OUTPUT_DIR)/volume-pan-scene-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#effect-scene-name" test-rig-vp
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D103_VOLUME_PAN_REVIEW_OUTPUT_DIR)/volume-pan-save-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-save-name" test-rig-vp-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D103_VOLUME_PAN_REVIEW_OUTPUT_DIR)/volume-pan-save-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#rig-save-name" test-rig-vp-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D103_VOLUME_PAN_REVIEW_OUTPUT_DIR)/volume-pan-recovery-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#preset-draft-name" test-rig-vp-recovery
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D103_VOLUME_PAN_REVIEW_OUTPUT_DIR)/volume-pan-recovery-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#preset-draft-name" test-rig-vp-recovery

UI14D104_STEREO_FILTER_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14d104-stereo-filter-persistence
.PHONY: web-test-ui14d104-stereo-filter-persistence-review
web-test-ui14d104-stereo-filter-persistence-review: web-js-check web-test-preset-process-order
	mkdir -p "$(UI14D104_STEREO_FILTER_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D104_STEREO_FILTER_REVIEW_OUTPUT_DIR)/stereo-filter-scene-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#effect-scene-name" test-rig-sfilter
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D104_STEREO_FILTER_REVIEW_OUTPUT_DIR)/stereo-filter-scene-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#effect-scene-name" test-rig-sfilter
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D104_STEREO_FILTER_REVIEW_OUTPUT_DIR)/stereo-filter-save-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-save-name" test-rig-sfilter-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D104_STEREO_FILTER_REVIEW_OUTPUT_DIR)/stereo-filter-save-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#rig-save-name" test-rig-sfilter-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D104_STEREO_FILTER_REVIEW_OUTPUT_DIR)/stereo-filter-recovery-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#preset-draft-name" test-rig-sfilter-recovery
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D104_STEREO_FILTER_REVIEW_OUTPUT_DIR)/stereo-filter-recovery-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#preset-draft-name" test-rig-sfilter-recovery

UI14D105_STEP_TREMOLO_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14d105-step-tremolo-persistence
.PHONY: web-test-ui14d105-step-tremolo-persistence-review
web-test-ui14d105-step-tremolo-persistence-review: web-js-check web-test-preset-process-order
	mkdir -p "$(UI14D105_STEP_TREMOLO_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D105_STEP_TREMOLO_REVIEW_OUTPUT_DIR)/step-tremolo-scene-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#effect-scene-name" test-rig-strem-persist
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D105_STEP_TREMOLO_REVIEW_OUTPUT_DIR)/step-tremolo-scene-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#effect-scene-name" test-rig-strem-persist
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D105_STEP_TREMOLO_REVIEW_OUTPUT_DIR)/step-tremolo-save-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-save-name" test-rig-strem-persist-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D105_STEP_TREMOLO_REVIEW_OUTPUT_DIR)/step-tremolo-save-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#rig-save-name" test-rig-strem-persist-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D105_STEP_TREMOLO_REVIEW_OUTPUT_DIR)/step-tremolo-recovery-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#preset-draft-name" test-rig-strem-persist-recovery
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D105_STEP_TREMOLO_REVIEW_OUTPUT_DIR)/step-tremolo-recovery-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#preset-draft-name" test-rig-strem-persist-recovery

UI14D106_DELUXE_LOOPER_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14d106-deluxe-looper-persistence
.PHONY: web-test-deluxe-looper-persistence web-test-deluxe-looper-persistence-recovery
web-test-deluxe-looper-persistence: web-js-check web-test-preset-process-order
	$(PYTHON) scripts/web.py test-rig-dlp-persist

web-test-deluxe-looper-persistence-recovery: web-js-check web-test-preset-process-order
	$(PYTHON) scripts/web.py test-rig-dlp-persist-recovery

.PHONY: web-test-ui14d106-deluxe-looper-persistence-review
web-test-ui14d106-deluxe-looper-persistence-review: web-js-check web-test-preset-process-order web-test-scene-share
	mkdir -p "$(UI14D106_DELUXE_LOOPER_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D106_DELUXE_LOOPER_REVIEW_OUTPUT_DIR)/deluxe-looper-scene-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#effect-scene-name" test-rig-dlp-persist
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D106_DELUXE_LOOPER_REVIEW_OUTPUT_DIR)/deluxe-looper-scene-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#effect-scene-name" test-rig-dlp-persist
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D106_DELUXE_LOOPER_REVIEW_OUTPUT_DIR)/deluxe-looper-save-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-save-name" test-rig-dlp-persist-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D106_DELUXE_LOOPER_REVIEW_OUTPUT_DIR)/deluxe-looper-save-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#rig-save-name" test-rig-dlp-persist-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D106_DELUXE_LOOPER_REVIEW_OUTPUT_DIR)/deluxe-looper-recovery-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#preset-draft-name" test-rig-dlp-persist-recovery
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D106_DELUXE_LOOPER_REVIEW_OUTPUT_DIR)/deluxe-looper-recovery-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#preset-draft-name" test-rig-dlp-persist-recovery

# Review Chromatic Pitch Delay preset, scene, portable-share, and recovery persistence.
UI14D107_CHROMATIC_PITCH_DELAY_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14d107-chromatic-pitch-delay-persistence
.PHONY: web-test-chromatic-pitch-delay-persistence web-test-chromatic-pitch-delay-persistence-recovery
web-test-chromatic-pitch-delay-persistence: web-js-check web-test-preset-process-order web-test-scene-share
	$(PYTHON) scripts/web.py test-rig-cpd-persist

web-test-chromatic-pitch-delay-persistence-recovery: web-js-check web-test-preset-process-order
	$(PYTHON) scripts/web.py test-rig-cpd-persist-recovery

.PHONY: web-test-ui14d107-chromatic-pitch-delay-persistence-review
web-test-ui14d107-chromatic-pitch-delay-persistence-review: web-test-chromatic-pitch-delay-persistence web-test-chromatic-pitch-delay-persistence-recovery
	mkdir -p "$(UI14D107_CHROMATIC_PITCH_DELAY_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D107_CHROMATIC_PITCH_DELAY_REVIEW_OUTPUT_DIR)/chromatic-pitch-delay-scene-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#effect-scene-name" test-rig-cpd-persist
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D107_CHROMATIC_PITCH_DELAY_REVIEW_OUTPUT_DIR)/chromatic-pitch-delay-scene-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#effect-scene-name" test-rig-cpd-persist
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D107_CHROMATIC_PITCH_DELAY_REVIEW_OUTPUT_DIR)/chromatic-pitch-delay-save-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-save-name" test-rig-cpd-persist-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D107_CHROMATIC_PITCH_DELAY_REVIEW_OUTPUT_DIR)/chromatic-pitch-delay-save-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#rig-save-name" test-rig-cpd-persist-save
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D107_CHROMATIC_PITCH_DELAY_REVIEW_OUTPUT_DIR)/chromatic-pitch-delay-recovery-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#preset-draft-name" test-rig-cpd-persist-recovery
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14D107_CHROMATIC_PITCH_DELAY_REVIEW_OUTPUT_DIR)/chromatic-pitch-delay-recovery-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#preset-draft-name" test-rig-cpd-persist-recovery

.PHONY: web-test-rig-cloud
web-test-rig-cloud: web-js-check
	$(PYTHON) scripts/web.py test-rig-cloud

.PHONY: web-test-rig-tri
web-test-rig-tri: web-js-check
	$(PYTHON) scripts/web.py test-rig-tri

.PHONY: web-test-rig-celestial
web-test-rig-celestial: web-js-check
	$(PYTHON) scripts/web.py test-rig-celestial

# Run the Celestial Save/Open/Apply flow and capture its reviewed Presets view.
.PHONY: web-test-rig-celestial-review
web-test-rig-celestial-review: web-js-check
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI_REVIEW_OUTPUT)" --review-width "$(UI_REVIEW_WIDTH)" --review-height "$(UI_REVIEW_HEIGHT)" --review-mobile "$(UI_REVIEW_MOBILE)" --review-selector "$(UI_REVIEW_SELECTOR)" test-rig-celestial

.PHONY: web-test-rig-plex
web-test-rig-plex: web-js-check
	$(PYTHON) scripts/web.py test-rig-plex

.PHONY: web-test-rig-rhythm
web-test-rig-rhythm: web-js-check
	$(PYTHON) scripts/web.py test-rig-rhythm

.PHONY: web-test-rig-pseq
web-test-rig-pseq: web-js-check
	$(PYTHON) scripts/web.py test-rig-pseq

.PHONY: web-test-rig-porta
web-test-rig-porta: web-js-check
	$(PYTHON) scripts/web.py test-rig-porta

.PHONY: web-test-rig-multidelay
web-test-rig-multidelay: web-js-check
	$(PYTHON) scripts/web.py test-rig-multidelay

.PHONY: web-test-rig-vibe
web-test-rig-vibe: web-js-check
	$(PYTHON) scripts/web.py test-rig-vibe

.PHONY: web-test-rig-dual
web-test-rig-dual: web-js-check
	$(PYTHON) scripts/web.py test-rig-dual

.PHONY: web-test-rig-deesser
web-test-rig-deesser: web-js-check
	$(PYTHON) scripts/web.py test-rig-deesser

.PHONY: web-test-rig-megatap
web-test-rig-megatap: web-js-check
	$(PYTHON) scripts/web.py test-rig-megatap

.PHONY: web-test-rig-autopan
web-test-rig-autopan: web-js-check
	$(PYTHON) scripts/web.py test-rig-autopan

.PHONY: web-test-rig-tentap
web-test-rig-tentap: web-js-check
	$(PYTHON) scripts/web.py test-rig-tentap

.PHONY: web-test-rig-shuffle
web-test-rig-shuffle: web-js-check
	$(PYTHON) scripts/web.py test-rig-shuffle

.PHONY: web-test-rig-autoswell
web-test-rig-autoswell: web-js-check
	$(PYTHON) scripts/web.py test-rig-autoswell

.PHONY: web-test-rig-harmonic
web-test-rig-harmonic: web-js-check
	$(PYTHON) scripts/web.py test-rig-harmonic

.PHONY: web-test-rig-flanger
web-test-rig-flanger: web-js-check
	$(PYTHON) scripts/web.py test-rig-flanger

.PHONY: web-test-rig-chorus
web-test-rig-chorus: web-js-check
	$(PYTHON) scripts/web.py test-rig-chorus

.PHONY: web-test-rig-tremolo
web-test-rig-tremolo: web-js-check
	$(PYTHON) scripts/web.py test-rig-tremolo

.PHONY: web-test-rig-soft-drive
web-test-rig-soft-drive: web-js-check
	$(PYTHON) scripts/web.py test-rig-soft-drive

.PHONY: web-test-rig-round-fuzz
web-test-rig-round-fuzz: web-js-check
	$(PYTHON) scripts/web.py test-rig-round-fuzz

.PHONY: web-test-rig-high-gain
web-test-rig-high-gain: web-js-check
	$(PYTHON) scripts/web.py test-rig-high-gain

.PHONY: web-test-rig-mid-overdrive
web-test-rig-mid-overdrive: web-js-check
	$(PYTHON) scripts/web.py test-rig-mid-overdrive

.PHONY: web-test-rig-overdrive
web-test-rig-overdrive: web-js-check
	$(PYTHON) scripts/web.py test-rig-overdrive

.PHONY: web-test-rig-mice
web-test-rig-mice: web-js-check
	$(PYTHON) scripts/web.py test-rig-mice

.PHONY: web-test-rig-treble
web-test-rig-treble: web-js-check
	$(PYTHON) scripts/web.py test-rig-treble

.PHONY: web-test-rig-boost
web-test-rig-boost: web-js-check
	$(PYTHON) scripts/web.py test-rig-boost

.PHONY: web-test-rig-load
web-test-rig-load: web-js-check
	$(PYTHON) scripts/web.py test-rig-load

.PHONY: web-test-rig-tuner
web-test-rig-tuner: web-js-check
	$(PYTHON) scripts/web.py test-rig-tuner

.PHONY: web-test-rig-catalog
web-test-rig-catalog: web-js-check
	$(PYTHON) scripts/web.py test-rig-catalog

.PHONY: web-test-rig-discovery-review
web-test-rig-discovery-review: web-js-check
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI_REVIEW_OUTPUT)" --review-width "$(UI_REVIEW_WIDTH)" --review-height "$(UI_REVIEW_HEIGHT)" --review-mobile "$(UI_REVIEW_MOBILE)" --review-selector "$(UI_REVIEW_SELECTOR)" test-rig-catalog

.PHONY: web-test-rig-handoff
web-test-rig-handoff: web-js-check
	$(PYTHON) scripts/web.py test-rig-handoff

.PHONY: web-test-rig-handoff-review
web-test-rig-handoff-review: web-js-check
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI_REVIEW_OUTPUT)" --review-width "$(UI_REVIEW_WIDTH)" --review-height "$(UI_REVIEW_HEIGHT)" --review-mobile "$(UI_REVIEW_MOBILE)" --review-selector "$(UI_REVIEW_SELECTOR)" test-rig-handoff

# Review keyboard access to the filtered catalog's sticky current-rig summary.
RIG_KEYBOARD_SUMMARY_REVIEW_OUTPUT ?= /tmp/multifx-ui14f32-review/rig-keyboard-summary-390x844.png
RIG_KEYBOARD_SUMMARY_REVIEW_WIDTH ?= 390
RIG_KEYBOARD_SUMMARY_REVIEW_HEIGHT ?= 844
RIG_KEYBOARD_SUMMARY_REVIEW_MOBILE ?= true
.PHONY: web-test-rig-keyboard-summary-review
web-test-rig-keyboard-summary-review: web-js-check
	mkdir -p "$(dir $(RIG_KEYBOARD_SUMMARY_REVIEW_OUTPUT))"
	RIG_KEYBOARD_SUMMARY_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(RIG_KEYBOARD_SUMMARY_REVIEW_OUTPUT)" --review-width "$(RIG_KEYBOARD_SUMMARY_REVIEW_WIDTH)" --review-height "$(RIG_KEYBOARD_SUMMARY_REVIEW_HEIGHT)" --review-mobile "$(RIG_KEYBOARD_SUMMARY_REVIEW_MOBILE)" --review-selector "#catalog-rig-chain" test-rig-handoff

# Review the selected live-rig editor beside the filtered catalog controls.
RIG_CHAIN_FIRST_REVIEW_OUTPUT ?= /tmp/multifx-ui14f33-review/rig-chain-first-390x844.png
RIG_CHAIN_FIRST_REVIEW_WIDTH ?= 390
RIG_CHAIN_FIRST_REVIEW_HEIGHT ?= 844
RIG_CHAIN_FIRST_REVIEW_MOBILE ?= true
.PHONY: web-test-rig-chain-first-review
web-test-rig-chain-first-review: web-js-check
	mkdir -p "$(dir $(RIG_CHAIN_FIRST_REVIEW_OUTPUT))"
	RIG_CHAIN_FIRST_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(RIG_CHAIN_FIRST_REVIEW_OUTPUT)" --review-width "$(RIG_CHAIN_FIRST_REVIEW_WIDTH)" --review-height "$(RIG_CHAIN_FIRST_REVIEW_HEIGHT)" --review-mobile "$(RIG_CHAIN_FIRST_REVIEW_MOBILE)" --review-selector "#rig-editor" test-rig-handoff

# Review phone-width keyboard navigation from effect discovery into a live-rig editor.
RIG_KEYBOARD_REVIEW_OUTPUT_DIR ?= /tmp/multifx-rig-keyboard-mobile-review
.PHONY: web-test-rig-keyboard-edit-mobile-review
web-test-rig-keyboard-edit-mobile-review: web-js-check
	mkdir -p "$(RIG_KEYBOARD_REVIEW_OUTPUT_DIR)"
	RIG_KEYBOARD_EDIT_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(RIG_KEYBOARD_REVIEW_OUTPUT_DIR)/rig-keyboard-edit-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-editor" test-rig-handoff

.PHONY: web-test-rig-keyboard-bypass-mobile-review
web-test-rig-keyboard-bypass-mobile-review: web-js-check
	mkdir -p "$(RIG_KEYBOARD_REVIEW_OUTPUT_DIR)"
	RIG_KEYBOARD_BYPASS_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(RIG_KEYBOARD_REVIEW_OUTPUT_DIR)/rig-keyboard-bypass-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector ".active-rig-overview" test-rig-handoff

.PHONY: web-test-rig-inline
web-test-rig-inline: web-js-check
	$(PYTHON) scripts/web.py test-rig-inline

.PHONY: web-test-rig-texture
web-test-rig-texture: web-js-check
	$(PYTHON) scripts/web.py test-rig-texture

.PHONY: web-test-rig-studio-delay
web-test-rig-studio-delay: web-js-check
	$(PYTHON) scripts/web.py test-rig-studio-delay

# Review a legacy native numeric control inside the chain-first current-rig editor.
RIG_LEGACY_NUMERIC_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f34-review
.PHONY: web-test-rig-legacy-numeric-review
web-test-rig-legacy-numeric-review: web-js-check
	mkdir -p "$(RIG_LEGACY_NUMERIC_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(RIG_LEGACY_NUMERIC_REVIEW_OUTPUT_DIR)/studio-delay-tempo-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-editor" test-rig-studio-delay
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(RIG_LEGACY_NUMERIC_REVIEW_OUTPUT_DIR)/studio-delay-tempo-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#rig-editor" test-rig-studio-delay
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(RIG_LEGACY_NUMERIC_REVIEW_OUTPUT_DIR)/studio-delay-tempo-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#rig-editor" test-rig-studio-delay
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(RIG_LEGACY_NUMERIC_REVIEW_OUTPUT_DIR)/diatonic-custom-notes-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#rig-editor" test-rig-diatonic
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(RIG_LEGACY_NUMERIC_REVIEW_OUTPUT_DIR)/diatonic-custom-notes-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#rig-editor" test-rig-diatonic
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(RIG_LEGACY_NUMERIC_REVIEW_OUTPUT_DIR)/diatonic-custom-notes-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#rig-editor" test-rig-diatonic

# Review real keyboard entry, commit, and focus return for existing numeric controls.
RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f35-review
.PHONY: web-test-rig-legacy-numeric-keyboard-review
web-test-rig-legacy-numeric-keyboard-review: web-js-check
	mkdir -p "$(RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW_OUTPUT_DIR)"
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW_OUTPUT_DIR)/studio-delay-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#studio-pan-delay-tempo-bpm" test-rig-studio-delay
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW_OUTPUT_DIR)/studio-delay-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#studio-pan-delay-tempo-bpm" test-rig-studio-delay
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW_OUTPUT_DIR)/noise-gate-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#noise-gate-threshold-db-exact-value" test-rig-gate
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW_OUTPUT_DIR)/noise-gate-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#noise-gate-threshold-db-exact-value" test-rig-gate
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW_OUTPUT_DIR)/diatonic-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#diatonic-harmonizer-custom-note-6" test-rig-diatonic
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW_OUTPUT_DIR)/diatonic-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#diatonic-harmonizer-custom-note-6" test-rig-diatonic

# Review compact keyboard entry, Tab commit, and Back-to-rig focus for mapped numeric effects.
UI14F50_COMPACT_NUMERIC_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f50-compact-numeric-review
.PHONY: web-test-ui14f50-compact-numeric-editor-review
web-test-ui14f50-compact-numeric-editor-review: web-js-check
	mkdir -p "$(UI14F50_COMPACT_NUMERIC_REVIEW_OUTPUT_DIR)"
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F50_COMPACT_NUMERIC_REVIEW_OUTPUT_DIR)/studio-delay-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#studio-pan-delay-tempo-bpm" test-rig-studio-delay
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F50_COMPACT_NUMERIC_REVIEW_OUTPUT_DIR)/noise-gate-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#noise-gate-threshold-db-exact-value" test-rig-gate
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F50_COMPACT_NUMERIC_REVIEW_OUTPUT_DIR)/diatonic-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#diatonic-harmonizer-custom-note-6" test-rig-diatonic

# Review the Pedal Compressor legacy numeric editor from effect discovery through keyboard commit and return.
UI14F107_PEDAL_COMP_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f107-pedal-comp-review
.PHONY: web-test-ui14f107-pedal-compressor-keyboard-review
web-test-ui14f107-pedal-compressor-keyboard-review: web-js-check
	mkdir -p "$(UI14F107_PEDAL_COMP_REVIEW_OUTPUT_DIR)"
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F107_PEDAL_COMP_REVIEW_OUTPUT_DIR)/pedal-compressor-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#pedal-comp-editor" test-rig-pedal-comp
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F107_PEDAL_COMP_REVIEW_OUTPUT_DIR)/pedal-compressor-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#pedal-comp-editor" test-rig-pedal-comp
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F107_PEDAL_COMP_REVIEW_OUTPUT_DIR)/pedal-compressor-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#pedal-comp-editor" test-rig-pedal-comp

# Review Optical Compressor fractional threshold keyboard entry from discovery through return to the active chain.
UI14F108_OPTICAL_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f108-optical-review
.PHONY: web-test-ui14f108-optical-compressor-keyboard-review
web-test-ui14f108-optical-compressor-keyboard-review: web-js-check
	mkdir -p "$(UI14F108_OPTICAL_REVIEW_OUTPUT_DIR)"
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F108_OPTICAL_REVIEW_OUTPUT_DIR)/optical-compressor-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#optical-editor" test-rig-optical
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F108_OPTICAL_REVIEW_OUTPUT_DIR)/optical-compressor-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#optical-editor" test-rig-optical
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F108_OPTICAL_REVIEW_OUTPUT_DIR)/optical-compressor-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#optical-editor" test-rig-optical

# Review Auto Swell Attack's exact-value keyboard route without repeating its existing DSP review.
UI14F109_SWELL_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f109-auto-swell-review
.PHONY: web-test-ui14f109-auto-swell-keyboard-review
web-test-ui14f109-auto-swell-keyboard-review: web-js-check
	mkdir -p "$(UI14F109_SWELL_REVIEW_OUTPUT_DIR)"
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F109_SWELL_REVIEW_OUTPUT_DIR)/auto-swell-attack-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#swell-editor" test-rig-swell
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F109_SWELL_REVIEW_OUTPUT_DIR)/auto-swell-attack-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#swell-editor" test-rig-swell
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F109_SWELL_REVIEW_OUTPUT_DIR)/auto-swell-attack-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#swell-editor" test-rig-swell

# Review Clean Boost's 0.5 dB exact-value keyboard path and comparison selector in the chain-first editor.
UI14F110_BOOST_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f110-clean-boost-review
.PHONY: web-test-ui14f110-clean-boost-keyboard-review
web-test-ui14f110-clean-boost-keyboard-review: web-js-check
	mkdir -p "$(UI14F110_BOOST_REVIEW_OUTPUT_DIR)"
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F110_BOOST_REVIEW_OUTPUT_DIR)/clean-boost-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#boost-editor" test-rig-boost
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F110_BOOST_REVIEW_OUTPUT_DIR)/clean-boost-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#boost-editor" test-rig-boost
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F110_BOOST_REVIEW_OUTPUT_DIR)/clean-boost-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#boost-editor" test-rig-boost

# Review all five project-authored Treble Booster values with exact keyboard entry and live local audio.
UI14F111_TREBLE_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f111-treble-review
.PHONY: web-test-ui14f111-treble-numeric-keyboard-review
web-test-ui14f111-treble-numeric-keyboard-review: web-js-check
	mkdir -p "$(UI14F111_TREBLE_REVIEW_OUTPUT_DIR)"
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=treble $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F111_TREBLE_REVIEW_OUTPUT_DIR)/treble-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#treble-booster-smoothing-ms-exact-value" test-rig-treble
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=treble $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F111_TREBLE_REVIEW_OUTPUT_DIR)/treble-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#treble-booster-smoothing-ms-exact-value" test-rig-treble
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=treble $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F111_TREBLE_REVIEW_OUTPUT_DIR)/treble-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#treble-booster-smoothing-ms-exact-value" test-rig-treble

# Review exact-value keyboard entry and retained filters for all Vibrato controls.
UI14F113_VIBRATO_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f113-vibrato-keyboard-review
.PHONY: web-test-ui14f113-vibrato-keyboard-review
web-test-ui14f113-vibrato-keyboard-review: web-js-check
	mkdir -p "$(UI14F113_VIBRATO_REVIEW_OUTPUT_DIR)"
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=vibrato $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F113_VIBRATO_REVIEW_OUTPUT_DIR)/vibrato-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#vibrato-mix-exact-value" test-rig-vibrato
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=vibrato $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F113_VIBRATO_REVIEW_OUTPUT_DIR)/vibrato-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#vibrato-mix-exact-value" test-rig-vibrato
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=vibrato $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F113_VIBRATO_REVIEW_OUTPUT_DIR)/vibrato-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#vibrato-mix-exact-value" test-rig-vibrato

# Review real keyboard mode switching and Tap Division selection in the Tone Master Pro tremolo editor.
UI14F114_TBT_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f114-tbt-discrete-controls
.PHONY: web-test-ui14f114-tbt-discrete-control-review
web-test-ui14f114-tbt-discrete-control-review: web-js-check
	mkdir -p "$(UI14F114_TBT_REVIEW_OUTPUT_DIR)"
	UI14F114_TBT_DISCRETE_CONTROL_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F114_TBT_REVIEW_OUTPUT_DIR)/tube-bias-tremolo-320x700.png" --review-width 320 --review-height 700 --review-mobile true test-rig-tbt
	UI14F114_TBT_DISCRETE_CONTROL_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F114_TBT_REVIEW_OUTPUT_DIR)/tube-bias-tremolo-390x844.png" --review-width 390 --review-height 844 --review-mobile true test-rig-tbt
	UI14F114_TBT_DISCRETE_CONTROL_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F114_TBT_REVIEW_OUTPUT_DIR)/tube-bias-tremolo-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false test-rig-tbt

# Review the Envelope Wah page navigation from Sweep through Range to Feel.
UI14F115_ENVELOPE_WAH_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f115-envelope-wah-pages
.PHONY: web-test-ui14f115-envelope-wah-pages-review
web-test-ui14f115-envelope-wah-pages-review: web-js-check
	mkdir -p "$(UI14F115_ENVELOPE_WAH_REVIEW_OUTPUT_DIR)"
	UI14F115_ENVELOPE_WAH_PAGES_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F115_ENVELOPE_WAH_REVIEW_OUTPUT_DIR)/envelope-wah-pages-320x700.png" --review-width 320 --review-height 700 --review-mobile true test-rig-wah
	UI14F115_ENVELOPE_WAH_PAGES_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F115_ENVELOPE_WAH_REVIEW_OUTPUT_DIR)/envelope-wah-pages-390x844.png" --review-width 390 --review-height 844 --review-mobile true test-rig-wah
	UI14F115_ENVELOPE_WAH_PAGES_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F115_ENVELOPE_WAH_REVIEW_OUTPUT_DIR)/envelope-wah-pages-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false test-rig-wah

# Review the Notch Filter exact-value keyboard path in the chain-first workspace.
UI14F116_NOTCH_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f116-notch-review
.PHONY: web-test-ui14f116-notch-keyboard-review
web-test-ui14f116-notch-keyboard-review: web-js-check
	mkdir -p "$(UI14F116_NOTCH_REVIEW_OUTPUT_DIR)"
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=notch $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F116_NOTCH_REVIEW_OUTPUT_DIR)/notch-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#notch-filter-mix-exact-value" test-rig-notch
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=notch $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F116_NOTCH_REVIEW_OUTPUT_DIR)/notch-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#notch-filter-mix-exact-value" test-rig-notch
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=notch $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F116_NOTCH_REVIEW_OUTPUT_DIR)/notch-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#notch-filter-mix-exact-value" test-rig-notch
	UI14F116_NOTCH_CAPTURE_ACTIONS=1 RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=notch $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F116_NOTCH_REVIEW_OUTPUT_DIR)/notch-actions-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#rig-editor-close" test-rig-notch

# Review Formant Filter output-page navigation and exact-value keyboard editing.
UI14F117_FORMANT_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f117-formant-review
.PHONY: web-test-ui14f117-formant-output-keyboard-review
web-test-ui14f117-formant-output-keyboard-review: web-js-check
	mkdir -p "$(UI14F117_FORMANT_REVIEW_OUTPUT_DIR)"
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=formant $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F117_FORMANT_REVIEW_OUTPUT_DIR)/formant-output-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#formant-filter-balance-percent-exact-value" test-rig-formant
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=formant $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F117_FORMANT_REVIEW_OUTPUT_DIR)/formant-output-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#formant-filter-balance-percent-exact-value" test-rig-formant
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=formant $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F117_FORMANT_REVIEW_OUTPUT_DIR)/formant-output-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#formant-filter-balance-percent-exact-value" test-rig-formant
	UI14F117_FORMANT_CAPTURE_ACTIONS=1 RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=formant $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F117_FORMANT_REVIEW_OUTPUT_DIR)/formant-actions-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#rig-editor-close" test-rig-formant

# Review Harmonic Resonator exact-value keyboard editing and compact actions.
UI14F118_HARMONIC_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f118-harmonic-review
.PHONY: web-test-ui14f118-harmonic-keyboard-review
web-test-ui14f118-harmonic-keyboard-review: web-js-check
	mkdir -p "$(UI14F118_HARMONIC_REVIEW_OUTPUT_DIR)"
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=harmonic $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F118_HARMONIC_REVIEW_OUTPUT_DIR)/harmonic-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#harmonic-resonator-mix-exact-value" test-rig-resonator
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=harmonic $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F118_HARMONIC_REVIEW_OUTPUT_DIR)/harmonic-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#harmonic-resonator-mix-exact-value" test-rig-resonator
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=harmonic $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F118_HARMONIC_REVIEW_OUTPUT_DIR)/harmonic-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#harmonic-resonator-mix-exact-value" test-rig-resonator
	UI14F118_HARMONIC_CAPTURE_ACTIONS=1 RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=harmonic $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F118_HARMONIC_REVIEW_OUTPUT_DIR)/harmonic-actions-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#rig-editor-close" test-rig-resonator

# Review Bit Crusher exact-value keyboard editing, local Play, and compact actions.
UI14F119_CRUSHER_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f119-bitcrusher-review
.PHONY: web-test-ui14f119-bitcrusher-keyboard-review
web-test-ui14f119-bitcrusher-keyboard-review: web-js-check
	mkdir -p "$(UI14F119_CRUSHER_REVIEW_OUTPUT_DIR)"
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=crusher $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F119_CRUSHER_REVIEW_OUTPUT_DIR)/bitcrusher-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#bit-crusher-mix-exact-value" test-rig-crusher
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=crusher $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F119_CRUSHER_REVIEW_OUTPUT_DIR)/bitcrusher-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#bit-crusher-mix-exact-value" test-rig-crusher
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=crusher $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F119_CRUSHER_REVIEW_OUTPUT_DIR)/bitcrusher-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#bit-crusher-mix-exact-value" test-rig-crusher
	UI14F119_CRUSHER_CAPTURE_ACTIONS=1 RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=crusher $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F119_CRUSHER_REVIEW_OUTPUT_DIR)/bitcrusher-actions-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#rig-editor-close" test-rig-crusher

# Review Three-band Compressor exact-value keyboard editing and local Play.
UI14F120_MBC_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f120-mbc-review
.PHONY: web-test-ui14f120-mbc-keyboard-review
web-test-ui14f120-mbc-keyboard-review: web-js-check web-test-rig-mbc
	mkdir -p "$(UI14F120_MBC_REVIEW_OUTPUT_DIR)"
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=mbc $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F120_MBC_REVIEW_OUTPUT_DIR)/mbc-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#multiband-mix-exact-value" test-rig-mbc
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=mbc $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F120_MBC_REVIEW_OUTPUT_DIR)/mbc-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#multiband-mix-exact-value" test-rig-mbc
	RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=mbc $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F120_MBC_REVIEW_OUTPUT_DIR)/mbc-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#multiband-mix-exact-value" test-rig-mbc
	UI14F120_MBC_CAPTURE_ACTIONS=1 RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=mbc $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F120_MBC_REVIEW_OUTPUT_DIR)/mbc-actions-320x700.png" --review-width 320 --review-height 700 --review-mobile true test-rig-mbc
	UI14F120_MBC_CAPTURE_ACTIONS=1 RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW=1 RIG_LEGACY_NUMERIC_EFFECT=mbc $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F120_MBC_REVIEW_OUTPUT_DIR)/mbc-actions-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false test-rig-mbc

.PHONY: web-test-rig-swell
web-test-rig-swell: web-js-check
	$(PYTHON) scripts/web.py test-rig-swell

.PHONY: web-test-rig-fet
web-test-rig-fet: web-js-check
	$(PYTHON) scripts/web.py test-rig-fet

.PHONY: web-test-rig-optical
web-test-rig-optical: web-js-check
	$(PYTHON) scripts/web.py test-rig-optical

.PHONY: web-test-rig-studio
web-test-rig-studio: web-js-check
	$(PYTHON) scripts/web.py test-rig-studio

.PHONY: web-test-rig-pedal-comp
web-test-rig-pedal-comp: web-js-check
	$(PYTHON) scripts/web.py test-rig-pedal-comp

.PHONY: web-test-rig-gate
web-test-rig-gate: web-js-check
	$(PYTHON) scripts/web.py test-rig-gate

.PHONY: web-test-rig-volume
web-test-rig-volume: web-js-check
	$(PYTHON) scripts/web.py test-rig-volume

.PHONY: web-test-rig-trim
web-test-rig-trim: web-js-check
	$(PYTHON) scripts/web.py test-rig-trim

.PHONY: web-test-scene-mapping
web-test-scene-mapping: web-js-check
	$(PYTHON) scripts/web.py test-scene-mapping

.PHONY: web-test-scene-performance
web-test-scene-performance: web-js-check
	$(PYTHON) scripts/web.py test-scene-performance

.PHONY: web-test-scene-switches
web-test-scene-switches: web-js-check
	$(PYTHON) scripts/web.py test-scene-switches

# Capture the production scene, assignment, and Perform flows at phone width.
SCENE_REVIEW_OUTPUT_DIR ?= /tmp/multifx-scene-mobile-review
.PHONY: web-test-scene-mobile-review
web-test-scene-mobile-review: web-js-check
	mkdir -p "$(SCENE_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-scene-switches --capture-test-review --review-output "$(SCENE_REVIEW_OUTPUT_DIR)/scene-bank-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#effect-scene-title"
	$(PYTHON) scripts/web.py test-scene-mapping --capture-test-review --review-output "$(SCENE_REVIEW_OUTPUT_DIR)/switch-assignment-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#switch-editor"
	$(PYTHON) scripts/web.py test-scene-performance --capture-test-review --review-output "$(SCENE_REVIEW_OUTPUT_DIR)/perform-mode-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#perform-dialog"

# Review the real keyboard route through scene recall and the Perform safety controls.
SCENE_KEYBOARD_REVIEW_OUTPUT_DIR ?= /tmp/multifx-scene-keyboard-mobile-review
.PHONY: web-test-scene-keyboard-mobile-review
web-test-scene-keyboard-mobile-review: web-js-check
	mkdir -p "$(SCENE_KEYBOARD_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-scene-keyboard --capture-test-review --review-output "$(SCENE_KEYBOARD_REVIEW_OUTPUT_DIR)/perform-keyboard-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#perform-dialog"

# Review phone-width keyboard scene-library export, import, and restore.
SCENE_LIBRARY_KEYBOARD_REVIEW_OUTPUT_DIR ?= /tmp/multifx-scene-library-keyboard-mobile-review
.PHONY: web-test-scene-library-keyboard-mobile-review
web-test-scene-library-keyboard-mobile-review: web-js-check
	mkdir -p "$(SCENE_LIBRARY_KEYBOARD_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-scene-library-keyboard --capture-test-review --review-output "$(SCENE_LIBRARY_KEYBOARD_REVIEW_OUTPUT_DIR)/scene-library-restore-preview-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#scene-restore"

# Recheck scene-library keyboard import and restore at the shortest compact phone viewport.
UI14F46_COMPACT_SCENE_LIBRARY_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f46-compact-scene-library-review
.PHONY: web-test-ui14f46-compact-scene-library-review
web-test-ui14f46-compact-scene-library-review: web-js-check
	mkdir -p "$(UI14F46_COMPACT_SCENE_LIBRARY_REVIEW_OUTPUT_DIR)"
	UI14F46_COMPACT_REVIEW=1 $(PYTHON) scripts/web.py test-scene-library-keyboard --capture-test-review --review-output "$(UI14F46_COMPACT_SCENE_LIBRARY_REVIEW_OUTPUT_DIR)/scene-library-restore-preview-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#scene-restore"

# Review the complete compact scene Save/Load and overwrite-confirmation keyboard flow.
UI14F47_COMPACT_SCENE_SAVE_LOAD_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f47-compact-scene-save-load-review
.PHONY: web-test-ui14f47-compact-scene-save-load-review
web-test-ui14f47-compact-scene-save-load-review: web-js-check
	mkdir -p "$(UI14F47_COMPACT_SCENE_SAVE_LOAD_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-scene-save-load-keyboard --capture-test-review --review-output "$(UI14F47_COMPACT_SCENE_SAVE_LOAD_REVIEW_OUTPUT_DIR)/scene-save-load-keyboard-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#scene-editor"

# Recheck the complete scene-library keyboard flow at tablet width.
UI14F62_TABLET_SCENE_LIBRARY_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f62-tablet-scene-library-review
.PHONY: web-test-ui14f62-tablet-scene-library-review
web-test-ui14f62-tablet-scene-library-review: web-js-check
	mkdir -p "$(UI14F62_TABLET_SCENE_LIBRARY_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-scene-library-keyboard --capture-test-review --review-output "$(UI14F62_TABLET_SCENE_LIBRARY_REVIEW_OUTPUT_DIR)/scene-library-restore-preview-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#scene-restore"

# Review the complete scene Save/Load and overwrite-confirmation keyboard route at tablet size.
UI14F63_TABLET_SCENE_SAVE_LOAD_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f63-tablet-scene-save-load-review
.PHONY: web-test-ui14f63-tablet-scene-save-load-review
web-test-ui14f63-tablet-scene-save-load-review: web-js-check
	mkdir -p "$(UI14F63_TABLET_SCENE_SAVE_LOAD_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-scene-save-load-keyboard --capture-test-review --review-output "$(UI14F63_TABLET_SCENE_SAVE_LOAD_REVIEW_OUTPUT_DIR)/scene-save-load-keyboard-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#scene-editor"

# Review the interrupted preset draft recovery prompt at tablet width.
UI14F64_TABLET_PRESET_RECOVERY_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f64-tablet-preset-recovery-review
.PHONY: web-test-ui14f64-tablet-preset-recovery-review
web-test-ui14f64-tablet-preset-recovery-review: web-js-check
	mkdir -p "$(UI14F64_TABLET_PRESET_RECOVERY_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-rig-recovery --capture-test-review --review-output "$(UI14F64_TABLET_PRESET_RECOVERY_REVIEW_OUTPUT_DIR)/preset-recovery-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#preset-recovery"

# Review the saved-preset keyboard flow at tablet width while local audio plays.
UI14F65_TABLET_PRESET_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f65-tablet-preset-open-review
.PHONY: web-test-ui14f65-tablet-preset-open-review
web-test-ui14f65-tablet-preset-open-review: web-js-check
	mkdir -p "$(UI14F65_TABLET_PRESET_REVIEW_OUTPUT_DIR)"
	PRESET_LIBRARY_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F65_TABLET_PRESET_REVIEW_OUTPUT_DIR)/preset-library-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#preset-library-title" test-rig-saved

# Review categorized keyboard Add/Replace, cancel restoration, and live playback at tablet width.
UI14F66_TABLET_ADD_REPLACE_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f66-tablet-add-replace-review
.PHONY: web-test-ui14f66-tablet-add-replace-review
web-test-ui14f66-tablet-add-replace-review: web-js-check
	mkdir -p "$(UI14F66_TABLET_ADD_REPLACE_REVIEW_OUTPUT_DIR)"
	RIG_CHANGE_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F66_TABLET_ADD_REPLACE_REVIEW_OUTPUT_DIR)/categorized-add-replace-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector ".rig-change-tool" test-rig-replace

# Review tablet categorized Add/Keep and its focused active-chain result.
UI14F67_TABLET_ADD_KEEP_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f67-tablet-add-keep-review
.PHONY: web-test-ui14f67-tablet-add-keep-review
web-test-ui14f67-tablet-add-keep-review: web-js-check
	mkdir -p "$(UI14F67_TABLET_ADD_KEEP_REVIEW_OUTPUT_DIR)"
	RIG_CHANGE_TABLET_ADD_KEEP_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F67_TABLET_ADD_KEEP_REVIEW_OUTPUT_DIR)/categorized-add-keep-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#vibrato-editor" test-rig-replace

# Review the categorized Add/Keep flow on a wide desktop surface.
UI14F112_DESKTOP_ADD_KEEP_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f112-desktop-add-keep-review
.PHONY: web-test-ui14f112-desktop-add-keep-review
web-test-ui14f112-desktop-add-keep-review: web-js-check
	mkdir -p "$(UI14F112_DESKTOP_ADD_KEEP_REVIEW_OUTPUT_DIR)"
	RIG_CHANGE_TABLET_ADD_KEEP_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F112_DESKTOP_ADD_KEEP_REVIEW_OUTPUT_DIR)/categorized-add-keep-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#vibrato-editor" test-rig-replace

# Review the phone-width keyboard path for assigning, saving and resetting scenes.
SCENE_ASSIGNMENT_KEYBOARD_REVIEW_OUTPUT_DIR ?= /tmp/multifx-scene-assignment-keyboard-mobile-review
.PHONY: web-test-scene-assignment-keyboard-mobile-review
web-test-scene-assignment-keyboard-mobile-review: web-js-check
	mkdir -p "$(SCENE_ASSIGNMENT_KEYBOARD_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-scene-assignment-keyboard --capture-test-review --review-output "$(SCENE_ASSIGNMENT_KEYBOARD_REVIEW_OUTPUT_DIR)/switch-assignment-keyboard-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#switch-editor"

# Recheck scene assignment and Perform at the shortest compact phone viewport.
UI14F45_COMPACT_SCENE_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f45-compact-scene-review
.PHONY: web-test-ui14f45-compact-scene-review
web-test-ui14f45-compact-scene-review: web-js-check
	mkdir -p "$(UI14F45_COMPACT_SCENE_REVIEW_OUTPUT_DIR)"
	UI14F45_COMPACT_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F45_COMPACT_SCENE_REVIEW_OUTPUT_DIR)/scene-assignment-320x700.png" --review-width 320 --review-height 700 --review-mobile true test-scene-assignment-keyboard
	UI14F45_COMPACT_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F45_COMPACT_SCENE_REVIEW_OUTPUT_DIR)/perform-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#perform-dialog" test-scene-keyboard

# Review tablet and desktop assignment and Perform flows with local Guitar-TECHS audio.
SCENE_WIDE_REVIEW_OUTPUT_DIR ?= /tmp/multifx-scene-wide-review
.PHONY: web-test-scene-tablet-desktop-review
web-test-scene-tablet-desktop-review: web-js-check
	mkdir -p "$(SCENE_WIDE_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-scene-switches --capture-test-review --review-output "$(SCENE_WIDE_REVIEW_OUTPUT_DIR)/scene-bank-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#effect-scene-title"
	$(PYTHON) scripts/web.py test-scene-switches --capture-test-review --review-output "$(SCENE_WIDE_REVIEW_OUTPUT_DIR)/scene-bank-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#effect-scene-title"
	$(PYTHON) scripts/web.py test-scene-assignment-keyboard --capture-test-review --review-output "$(SCENE_WIDE_REVIEW_OUTPUT_DIR)/switch-assignment-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#switch-editor"
	$(PYTHON) scripts/web.py test-scene-assignment-keyboard --capture-test-review --review-output "$(SCENE_WIDE_REVIEW_OUTPUT_DIR)/switch-assignment-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#switch-editor"
	$(PYTHON) scripts/web.py test-scene-keyboard --capture-test-review --review-output "$(SCENE_WIDE_REVIEW_OUTPUT_DIR)/perform-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#perform-dialog"
	$(PYTHON) scripts/web.py test-scene-keyboard --capture-test-review --review-output "$(SCENE_WIDE_REVIEW_OUTPUT_DIR)/perform-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#perform-dialog"

# Review the keyboard-driven Source/Play → Rig → Presets → Scenes/Perform route.
UI14F41_ROUTE_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f41-route-review
.PHONY: web-test-workspace-route web-test-ui14f41-workspace-route-review
web-test-workspace-route:
	$(PYTHON) scripts/web.py test-workspace-route

web-test-ui14f41-workspace-route-review: web-js-check
	mkdir -p "$(UI14F41_ROUTE_REVIEW_OUTPUT_DIR)"
	UI14F41_CAPTURE_STAGE=source $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F41_ROUTE_REVIEW_OUTPUT_DIR)/source-play-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#source-panel" test-workspace-route
	UI14F41_CAPTURE_STAGE=rig $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F41_ROUTE_REVIEW_OUTPUT_DIR)/rig-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#chain-title" test-workspace-route
	UI14F41_CAPTURE_STAGE=presets $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F41_ROUTE_REVIEW_OUTPUT_DIR)/presets-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#browser-preset-title" test-workspace-route
	UI14F41_CAPTURE_STAGE=perform $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F41_ROUTE_REVIEW_OUTPUT_DIR)/perform-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#perform-dialog" test-workspace-route
	UI14F41_CAPTURE_STAGE=source $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F41_ROUTE_REVIEW_OUTPUT_DIR)/source-play-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#source-panel" test-workspace-route
	UI14F41_CAPTURE_STAGE=rig $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F41_ROUTE_REVIEW_OUTPUT_DIR)/rig-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#chain-title" test-workspace-route
	UI14F41_CAPTURE_STAGE=presets $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F41_ROUTE_REVIEW_OUTPUT_DIR)/presets-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#browser-preset-title" test-workspace-route
	UI14F41_CAPTURE_STAGE=perform $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F41_ROUTE_REVIEW_OUTPUT_DIR)/perform-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#perform-dialog" test-workspace-route

# Review the complete compact keyboard workspace route with local Guitar-TECHS playback.
UI14F58_COMPACT_WORKSPACE_ROUTE_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f58-compact-workspace-route-review
.PHONY: web-test-ui14f58-compact-workspace-route-review
web-test-ui14f58-compact-workspace-route-review: web-js-check
	mkdir -p "$(UI14F58_COMPACT_WORKSPACE_ROUTE_REVIEW_OUTPUT_DIR)"
	UI14F58_COMPACT_REVIEW=1 UI14F41_CAPTURE_STAGE=source $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F58_COMPACT_WORKSPACE_ROUTE_REVIEW_OUTPUT_DIR)/source-play-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#source-panel" test-workspace-route
	UI14F58_COMPACT_REVIEW=1 UI14F41_CAPTURE_STAGE=rig $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F58_COMPACT_WORKSPACE_ROUTE_REVIEW_OUTPUT_DIR)/rig-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#chain-title" test-workspace-route
	UI14F58_COMPACT_REVIEW=1 UI14F41_CAPTURE_STAGE=presets $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F58_COMPACT_WORKSPACE_ROUTE_REVIEW_OUTPUT_DIR)/presets-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#browser-preset-title" test-workspace-route
	UI14F58_COMPACT_REVIEW=1 UI14F41_CAPTURE_STAGE=scenes $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F58_COMPACT_WORKSPACE_ROUTE_REVIEW_OUTPUT_DIR)/scenes-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#effect-scene-title" test-workspace-route
	UI14F58_COMPACT_REVIEW=1 UI14F41_CAPTURE_STAGE=perform $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F58_COMPACT_WORKSPACE_ROUTE_REVIEW_OUTPUT_DIR)/perform-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#perform-dialog" test-workspace-route

# Capture effect-number contrast on the active and bypassed catalog rows at phone width.
UI14F59_EFFECT_NUMBER_CONTRAST_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f59-effect-number-contrast-review
.PHONY: web-test-ui14f59-effect-number-contrast-review
web-test-ui14f59-effect-number-contrast-review: web-js-check
	mkdir -p "$(UI14F59_EFFECT_NUMBER_CONTRAST_REVIEW_OUTPUT_DIR)"
	UI14F58_COMPACT_REVIEW=1 UI14F41_CAPTURE_STAGE=rig UI14F59_EFFECT_NUMBER_CONTRAST_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F59_EFFECT_NUMBER_CONTRAST_REVIEW_OUTPUT_DIR)/effect-number-first-row-320x1000.png" --review-width 320 --review-height 1000 --review-mobile true --review-selector ".effect-row" test-workspace-route

# Review A–B workspace navigation separately from phrase marking/playback.
UI14F42_ROUTE_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f42-loop-route-review
.PHONY: web-test-ui14f42-loop-route-review
web-test-ui14f42-loop-route-review: web-js-check
	mkdir -p "$(UI14F42_ROUTE_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F42_ROUTE_REVIEW_OUTPUT_DIR)/a-b-loop-390x844.png" --review-width 390 --review-height 844 --review-mobile true test-practice-loop-route
	$(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F42_ROUTE_REVIEW_OUTPUT_DIR)/a-b-loop-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false test-practice-loop-route

# Check full keyboard access to the horizontally scrolling A–B route at 320px.
UI14F43_ROUTE_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f43-compact-loop-route-review
.PHONY: web-test-ui14f43-compact-loop-route-review
web-test-ui14f43-compact-loop-route-review: web-js-check
	mkdir -p "$(UI14F43_ROUTE_REVIEW_OUTPUT_DIR)"
	UI14F43_COMPACT_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F43_ROUTE_REVIEW_OUTPUT_DIR)/a-b-loop-320x700.png" --review-width 320 --review-height 700 --review-mobile true test-practice-loop-route

# Review phone-width scene save/load, overwrite confirmation, and slot feedback.
SCENE_SAVE_LOAD_KEYBOARD_REVIEW_OUTPUT_DIR ?= /tmp/multifx-scene-save-load-keyboard-mobile-review
.PHONY: web-test-scene-save-load-keyboard-mobile-review
web-test-scene-save-load-keyboard-mobile-review: web-js-check
	mkdir -p "$(SCENE_SAVE_LOAD_KEYBOARD_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-scene-save-load-keyboard --capture-test-review --review-output "$(SCENE_SAVE_LOAD_KEYBOARD_REVIEW_OUTPUT_DIR)/scene-save-load-keyboard-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#scene-editor"

# Verify and capture the phone-width save/open/apply and recovery screens.
PRESET_REVIEW_OUTPUT_DIR ?= /tmp/multifx-preset-mobile-review
.PHONY: web-test-preset-mobile-review
web-test-preset-mobile-review: web-js-check
	mkdir -p "$(PRESET_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-rig-saved --capture-test-review --review-output "$(PRESET_REVIEW_OUTPUT_DIR)/saved-library-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#preset-library-title"
	$(PYTHON) scripts/web.py test-rig-recovery --capture-test-review --review-output "$(PRESET_REVIEW_OUTPUT_DIR)/recovery-prompt-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#preset-recovery"

# Exercise local preset save/open, dirty-copy protection and explicit Apply by keyboard while local guitar audio runs.
PRESET_LIBRARY_KEYBOARD_REVIEW_OUTPUT_DIR ?= /tmp/multifx-preset-save-open-keyboard-mobile-review
.PHONY: web-test-preset-save-open-keyboard-mobile-review
web-test-preset-save-open-keyboard-mobile-review: web-js-check
	mkdir -p "$(PRESET_LIBRARY_KEYBOARD_REVIEW_OUTPUT_DIR)"
	PRESET_LIBRARY_KEYBOARD_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(PRESET_LIBRARY_KEYBOARD_REVIEW_OUTPUT_DIR)/preset-save-open-apply-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#browser-preset-apply" test-rig-saved

# Recheck the same save/Open/confirm/Apply keyboard flow at the shortest compact phone viewport.
UI14F44_PRESET_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f44-compact-preset-review
.PHONY: web-test-ui14f44-compact-preset-review
web-test-ui14f44-compact-preset-review: web-js-check
	mkdir -p "$(UI14F44_PRESET_REVIEW_OUTPUT_DIR)"
	PRESET_LIBRARY_KEYBOARD_REVIEW=1 PRESET_LIBRARY_COMPACT_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(UI14F44_PRESET_REVIEW_OUTPUT_DIR)/preset-save-open-apply-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#browser-preset-apply" test-rig-saved

# Review unsupported-stage feedback and supported stage order through the saved preset flow.
PRESET_UNSUPPORTED_ORDER_REVIEW_OUTPUT_DIR ?= /tmp/multifx-preset-unsupported-order-review
.PHONY: web-test-preset-unsupported-order-review
web-test-preset-unsupported-order-review: web-js-check
	mkdir -p "$(PRESET_UNSUPPORTED_ORDER_REVIEW_OUTPUT_DIR)"
	PRESET_LIBRARY_KEYBOARD_REVIEW=1 PRESET_UNSUPPORTED_ORDER_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(PRESET_UNSUPPORTED_ORDER_REVIEW_OUTPUT_DIR)/preset-unsupported-order-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#browser-preset-status" test-rig-saved
	PRESET_LIBRARY_KEYBOARD_REVIEW=1 PRESET_UNSUPPORTED_ORDER_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(PRESET_UNSUPPORTED_ORDER_REVIEW_OUTPUT_DIR)/preset-unsupported-order-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#browser-preset-status" test-rig-saved
	PRESET_LIBRARY_KEYBOARD_REVIEW=1 PRESET_UNSUPPORTED_ORDER_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(PRESET_UNSUPPORTED_ORDER_REVIEW_OUTPUT_DIR)/preset-supported-order-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#browser-preset-stage-order" test-rig-saved
	PRESET_LIBRARY_KEYBOARD_REVIEW=1 PRESET_UNSUPPORTED_ORDER_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(PRESET_UNSUPPORTED_ORDER_REVIEW_OUTPUT_DIR)/preset-supported-order-1280x900.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#browser-preset-stage-order" test-rig-saved

# Capture the actual preset-share review/download state after the production flow test.
PRESET_SHARE_REVIEW_OUTPUT_DIR ?= /tmp/multifx-preset-share-mobile-review
.PHONY: web-test-preset-share-mobile-review
web-test-preset-share-mobile-review: web-js-check
	mkdir -p "$(PRESET_SHARE_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-rig-export --capture-test-review --review-output "$(PRESET_SHARE_REVIEW_OUTPUT_DIR)/preset-share-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#browser-preset-share"
	PRESET_SHARE_REVIEW_STATE=invalid-import $(PYTHON) scripts/web.py test-rig-export --capture-test-review --review-output "$(PRESET_SHARE_REVIEW_OUTPUT_DIR)/preset-share-invalid-import-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#browser-preset-share"
	$(PYTHON) scripts/web.py test-preset-share

# Review a valid share through the production importer and then explicit Apply.
PRESET_SHARE_IMPORT_REVIEW_OUTPUT_DIR ?= /tmp/multifx-preset-share-import-mobile-review
.PHONY: web-test-preset-share-import-mobile-review
web-test-preset-share-import-mobile-review: web-js-check
	mkdir -p "$(PRESET_SHARE_IMPORT_REVIEW_OUTPUT_DIR)"
	PRESET_SHARE_IMPORT_REVIEW=1 PRESET_SHARE_IMPORT_PHASE=loaded $(PYTHON) scripts/web.py --capture-test-review --review-output "$(PRESET_SHARE_IMPORT_REVIEW_OUTPUT_DIR)/share-loaded-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#browser-preset-share" test-rig-export
	PRESET_SHARE_IMPORT_REVIEW=1 PRESET_SHARE_IMPORT_PHASE=applied $(PYTHON) scripts/web.py --capture-test-review --review-output "$(PRESET_SHARE_IMPORT_REVIEW_OUTPUT_DIR)/share-applied-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#preset-share-apply-loaded" test-rig-export

# Exercise the production portable-share handoff with real browser Tab and Enter events.
PRESET_SHARE_KEYBOARD_REVIEW_OUTPUT_DIR ?= /tmp/multifx-preset-share-keyboard-mobile-review
.PHONY: web-test-preset-share-keyboard-mobile-review
web-test-preset-share-keyboard-mobile-review: web-js-check
	mkdir -p "$(PRESET_SHARE_KEYBOARD_REVIEW_OUTPUT_DIR)"
	PRESET_SHARE_KEYBOARD_REVIEW=1 PRESET_SHARE_IMPORT_REVIEW=1 PRESET_SHARE_IMPORT_PHASE=keyboard $(PYTHON) scripts/web.py --capture-test-review --review-output "$(PRESET_SHARE_KEYBOARD_REVIEW_OUTPUT_DIR)/share-keyboard-applied-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#preset-share-apply-loaded" test-rig-export

# Exercise keyboard-only export, consent, stale-preview recovery, and local download.
PRESET_SHARE_KEYBOARD_EXPORT_REVIEW_OUTPUT_DIR ?= /tmp/multifx-preset-share-keyboard-export-mobile-review
.PHONY: web-test-preset-share-keyboard-export-mobile-review
web-test-preset-share-keyboard-export-mobile-review: web-js-check
	mkdir -p "$(PRESET_SHARE_KEYBOARD_EXPORT_REVIEW_OUTPUT_DIR)"
	PRESET_SHARE_KEYBOARD_EXPORT_REVIEW=1 $(PYTHON) scripts/web.py --capture-test-review --review-output "$(PRESET_SHARE_KEYBOARD_EXPORT_REVIEW_OUTPUT_DIR)/share-keyboard-export-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#browser-preset-share" test-rig-export

web-test-active-rig-switch:
	$(PYTHON) scripts/web.py test-active-rig-switch

web-test-preset-navigation:
	$(PYTHON) scripts/web.py test-preset-navigation

# Rerun the complete HeadlessChrome suite after a build without repeating CTest.
.PHONY: web-test-browser
web-test-browser: web-build
	$(PYTHON) scripts/web.py test

.PHONY: web-smoke-browser
web-smoke-browser:
	$(PYTHON) scripts/web.py test

# Exercise A–B practice looping in the existing local-audio browser player.
.PHONY: web-test-practice-position
web-test-practice-position: web-js-check
	$(PYTHON) scripts/web.py test-practice-position

.PHONY: web-test-practice-loop web-smoke-practice-loop
web-test-practice-loop: web-build
	$(PYTHON) scripts/web.py test-practice-loop

web-smoke-practice-loop:
	$(PYTHON) scripts/web.py test-practice-loop

# Review keyboard A–B practice on local guitar at mobile and desktop widths.
PRACTICE_LOOP_REVIEW_BASE ?= /tmp/multifx-practice-loop-review
.PHONY: web-test-practice-loop-keyboard-review
web-test-practice-loop-keyboard-review: web-js-check
	$(PYTHON) scripts/web.py test-practice-loop-keyboard --capture-test-review --review-output "$(PRACTICE_LOOP_REVIEW_BASE)-mobile.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#practice-loop-title"
	$(PYTHON) scripts/web.py test-practice-loop-keyboard --capture-test-review --review-output "$(PRACTICE_LOOP_REVIEW_BASE)-desktop.png" --review-width 1280 --review-height 900 --review-mobile false --review-selector "#practice-loop-title"

# Review the HeadRush-inspired local A/B practice flow at tablet width.
UI14F68_TABLET_PRACTICE_LOOP_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f68-tablet-practice-loop-review
.PHONY: web-test-ui14f68-tablet-practice-loop-review
web-test-ui14f68-tablet-practice-loop-review: web-js-check
	mkdir -p "$(UI14F68_TABLET_PRACTICE_LOOP_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-practice-loop-keyboard --capture-test-review --review-output "$(UI14F68_TABLET_PRACTICE_LOOP_REVIEW_OUTPUT_DIR)/practice-loop-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#practice-loop-title"

# Review full A/B marker, loop, Stop and resume behavior at the narrowest browser width.
UI14F102_COMPACT_PRACTICE_LOOP_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f102-compact-practice-loop-review
.PHONY: web-test-ui14f102-compact-practice-loop-review
web-test-ui14f102-compact-practice-loop-review: web-js-check
	mkdir -p "$(UI14F102_COMPACT_PRACTICE_LOOP_REVIEW_OUTPUT_DIR)"
	UI14F102_COMPACT_PRACTICE_LOOP_REVIEW=1 $(PYTHON) scripts/web.py test-practice-loop-keyboard --capture-test-review --review-output "$(UI14F102_COMPACT_PRACTICE_LOOP_REVIEW_OUTPUT_DIR)/practice-loop-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#practice-loop-title"

# Optional local-only DeFormer bridge. The supplied Python must already have
# DeFormer's user-installed dependencies; these targets never install them.
DEFORMER_ROOT ?=
DEFORMER_CHECKPOINT ?=
DEFORMER_DEVICE ?= auto
DEFORMER_PORT ?= 8001

.PHONY: web-serve-deformer web-test-deformer-practice web-smoke-deformer-practice web-smoke-deformer-clear-practice
web-serve-deformer: web-build
	$(PYTHON) scripts/web.py serve-deformer --deformer-root "$(DEFORMER_ROOT)" --checkpoint "$(DEFORMER_CHECKPOINT)" --device "$(DEFORMER_DEVICE)" --port "$(DEFORMER_PORT)"

web-test-deformer-practice: web-build test-deformer-practice
	$(PYTHON) scripts/web.py test-deformer-practice

# Review the local DeFormer stem-isolation and practice flow without a model download.
UI14F69_DEFORMER_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f69-deformer-tablet-review
.PHONY: web-test-ui14f69-tablet-deformer-practice-review
web-test-ui14f69-tablet-deformer-practice-review: web-build test-deformer-practice
	mkdir -p "$(UI14F69_DEFORMER_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-deformer-practice-review --capture-test-review --review-output "$(UI14F69_DEFORMER_REVIEW_OUTPUT_DIR)/deformer-practice-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector "#deformer-practice-title"

# Review DeFormer session cleanup and fresh-source re-separation on a tablet viewport.
UI14F70_DEFORMER_CLEAR_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f70-deformer-clear-review
UI14F70_REVIEW_BUILD ?= web-build
.PHONY: web-test-ui14f70-tablet-deformer-clear-review
web-test-ui14f70-tablet-deformer-clear-review: $(UI14F70_REVIEW_BUILD) test-deformer-practice
	mkdir -p "$(UI14F70_DEFORMER_CLEAR_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-deformer-practice-clear-review --capture-test-review --review-output "$(UI14F70_DEFORMER_CLEAR_REVIEW_OUTPUT_DIR)/deformer-clear-reseparate-800x900.png" --review-width 800 --review-height 900 --review-mobile false --review-selector ".deformer-details" --review-tab-start-selector "#deformer-practice-separate" --review-tab-count 1 --review-focus-selector "#deformer-practice-clear"

# Review the same DeFormer lifecycle at a phone-sized browser viewport.
UI14F71_DEFORMER_CLEAR_MOBILE_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f71-deformer-clear-mobile-review
UI14F71_REVIEW_BUILD ?= web-build
.PHONY: web-test-ui14f71-mobile-deformer-clear-review
web-test-ui14f71-mobile-deformer-clear-review: $(UI14F71_REVIEW_BUILD) test-deformer-practice
	mkdir -p "$(UI14F71_DEFORMER_CLEAR_MOBILE_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-deformer-practice-clear-review --capture-test-review --review-output "$(UI14F71_DEFORMER_CLEAR_MOBILE_REVIEW_OUTPUT_DIR)/deformer-clear-reseparate-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector ".deformer-details" --review-tab-start-selector "#deformer-practice-separate" --review-tab-count 1 --review-focus-selector "#deformer-practice-clear"
	$(PYTHON) scripts/web.py test-deformer-practice-clear-review --capture-test-review --review-output "$(UI14F71_DEFORMER_CLEAR_MOBILE_REVIEW_OUTPUT_DIR)/deformer-clear-reseparate-stem-bottom-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#deformer-practice-stems button[data-stem-id='strings']" --review-tab-start-selector "#deformer-practice-clear" --review-tab-count 12 --review-focus-selector "#deformer-practice-stems button[data-stem-id='strings']"

# Verify native Enter/Space disclosure behavior on a phone while local stub-backed playback stays active.
UI14F72_DEFORMER_DETAILS_MOBILE_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f72-deformer-details-mobile-review
UI14F72_REVIEW_BUILD ?= web-build
.PHONY: web-test-ui14f72-mobile-deformer-run-details-review
web-test-ui14f72-mobile-deformer-run-details-review: $(UI14F72_REVIEW_BUILD) test-deformer-practice
	mkdir -p "$(UI14F72_DEFORMER_DETAILS_MOBILE_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-deformer-practice-clear-review --capture-test-review --review-output "$(UI14F72_DEFORMER_DETAILS_MOBILE_REVIEW_OUTPUT_DIR)/deformer-run-details-expanded-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#deformer-practice-run-details > summary" --review-disclosure-selector "#deformer-practice-run-details > summary"

# Review the phone fallback when the optional local DeFormer service is absent.
UI14F73_DEFORMER_UNAVAILABLE_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f73-deformer-unavailable-review
UI14F73_REVIEW_BUILD ?= web-build
.PHONY: web-test-ui14f73-mobile-deformer-unavailable-review
web-test-ui14f73-mobile-deformer-unavailable-review: $(UI14F73_REVIEW_BUILD) test-deformer-practice web-js-check
	mkdir -p "$(UI14F73_DEFORMER_UNAVAILABLE_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-deformer-practice-unavailable-review --capture-test-review --review-output "$(UI14F73_DEFORMER_UNAVAILABLE_REVIEW_OUTPUT_DIR)/deformer-unavailable-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#deformer-practice-title"

# Review phone-visible separation failure feedback and retry without a model.
UI14F74_DEFORMER_RETRY_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f74-deformer-retry-review
UI14F74_REVIEW_BUILD ?= web-build
.PHONY: web-test-ui14f74-mobile-deformer-retry-review
web-test-ui14f74-mobile-deformer-retry-review: $(UI14F74_REVIEW_BUILD) test-deformer-practice web-js-check
	mkdir -p "$(UI14F74_DEFORMER_RETRY_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-deformer-practice-retry-review --capture-test-review --review-output "$(UI14F74_DEFORMER_RETRY_REVIEW_OUTPUT_DIR)/deformer-retry-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#deformer-practice-title"

# Review runtime recovery after the optional local DeFormer service starts post-load.
UI14F75_DEFORMER_RECOVERY_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f75-deformer-startup-recovery-review
UI14F75_REVIEW_BUILD ?= web-build
.PHONY: web-test-ui14f75-mobile-deformer-startup-recovery-review
web-test-ui14f75-mobile-deformer-startup-recovery-review: $(UI14F75_REVIEW_BUILD) test-deformer-practice test-localization web-js-check
	mkdir -p "$(UI14F75_DEFORMER_RECOVERY_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-deformer-practice-startup-recovery-review --capture-test-review --review-output "$(UI14F75_DEFORMER_RECOVERY_REVIEW_OUTPUT_DIR)/deformer-startup-recovery-390x844.png" --review-width 390 --review-height 844 --review-mobile true --review-selector "#deformer-practice-title" --review-tab-start-selector ".deformer-details > summary" --review-tab-count 1 --review-focus-selector "#deformer-practice-check"

# Review the full DeFormer stem-selection and A/B practice flow at compact phone width.
UI14F103_DEFORMER_COMPACT_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f103-deformer-compact-review
UI14F103_REVIEW_BUILD ?= web-build
.PHONY: web-test-ui14f103-compact-deformer-review
web-test-ui14f103-compact-deformer-review: $(UI14F103_REVIEW_BUILD) test-deformer-practice web-js-check
	mkdir -p "$(UI14F103_DEFORMER_COMPACT_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-deformer-practice-clear-review --capture-test-review --review-output "$(UI14F103_DEFORMER_COMPACT_REVIEW_OUTPUT_DIR)/deformer-session-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector ".deformer-details"
	$(PYTHON) scripts/web.py test-deformer-practice-clear-review --capture-test-review --review-output "$(UI14F103_DEFORMER_COMPACT_REVIEW_OUTPUT_DIR)/deformer-bottom-stem-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#deformer-practice-stems button[data-stem-id='strings']" --review-tab-start-selector "#deformer-practice-clear" --review-tab-count 12 --review-focus-selector "#deformer-practice-stems button[data-stem-id='strings']"

# Review compact unavailable and retry feedback for the optional local DeFormer service.
UI14F104_DEFORMER_RECOVERY_COMPACT_REVIEW_OUTPUT_DIR ?= /tmp/multifx-ui14f104-deformer-recovery-compact-review
UI14F104_REVIEW_BUILD ?= web-build
.PHONY: web-test-ui14f104-compact-deformer-recovery-review
web-test-ui14f104-compact-deformer-recovery-review: $(UI14F104_REVIEW_BUILD) test-deformer-practice web-js-check
	mkdir -p "$(UI14F104_DEFORMER_RECOVERY_COMPACT_REVIEW_OUTPUT_DIR)"
	$(PYTHON) scripts/web.py test-deformer-practice-unavailable-review --capture-test-review --review-output "$(UI14F104_DEFORMER_RECOVERY_COMPACT_REVIEW_OUTPUT_DIR)/deformer-unavailable-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#deformer-practice-title"
	$(PYTHON) scripts/web.py test-deformer-practice-retry-review --capture-test-review --review-output "$(UI14F104_DEFORMER_RECOVERY_COMPACT_REVIEW_OUTPUT_DIR)/deformer-retry-320x700.png" --review-width 320 --review-height 700 --review-mobile true --review-selector "#deformer-practice-title"

web-smoke-deformer-practice: test-deformer-practice
	$(PYTHON) scripts/web.py test-deformer-practice

web-smoke-deformer-clear-practice: test-deformer-practice
	$(PYTHON) scripts/web.py test-deformer-practice-clear

# Bounded browser-local visual skins stay outside the audio route.
.PHONY: test-pedal-skins web-test-pedal-skins
test-pedal-skins:
	$(NODE) --check web/pedal_skins.mjs
	$(NODE) --check web/pedal_skins_ui.mjs
	$(NODE) --check web/pedal_skins_browser_test.mjs
	$(NODE) --test web/pedal_skins_test.mjs

web-test-pedal-skins: test-pedal-skins
	$(PYTHON) scripts/web.py test-pedal-skins

.PHONY: test-bass-rack-spectrum-fft
test-bass-rack-spectrum-fft:
	$(NODE) --check web/bass_rack_spectrum_fft.mjs
	$(NODE) --test web/bass_rack_spectrum_fft_test.mjs

.PHONY: test-bass-rack-view test-bass-rack
test-bass-rack-view:
	$(NODE) --check web/bass_rack_view.mjs
	$(NODE) --test web/bass_rack_view_test.mjs

test-bass-rack: test-multiband-compressor test-bass-rack-snapshot-ring test-bass-rack-spectrum-fft test-bass-rack-view
	$(NODE) --check web/bass_rack_spectrum_worker.mjs

.PHONY: web-test-bass-rack
web-test-bass-rack: test-bass-rack web-build
	$(PYTHON) scripts/web.py test-bass-rack

# Reuse the already-built WASM module for fast browser-test iteration.
.PHONY: web-smoke-bass-rack
web-smoke-bass-rack: test-bass-rack
	$(PYTHON) scripts/web.py test-bass-rack
