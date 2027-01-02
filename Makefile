PYTHON ?= python3

.PHONY: bootstrap-docs doctor repo-status inspect-effect-draft test-docs test build configure bench audio-regression audio-regression-uncovered \
	test-pitch-ring-mod test-tuner test-peak-limiter \
	audio-fixtures-plan audio-fixtures-fetch audio-fixtures-verify audio-fixtures-inspect \
	test-audio-fixtures test-web-chrome-startup test-jam-catalogue windows-cross-build web-toolchain-bootstrap web-toolchain-verify \
	test-windows-host test-windows-switch-continuity test-windows-pre-pedal-pitch-engine test-windows-treble-booster test-windows-block-mix test-windows-poly-pitch-shifter test-windows-stereo-filter test-windows-stereo-filter-random-lfo test-windows-convolution-reverb test-windows-phrase-looper test-windows-glooper test-windows-shuffling-looper test-windows-compressor-sidechain test-windows-stadium-tap-chorus \
	test-windows-pedal-compressor-sidechain test-windows-optical-compressor-sidechain \
	test-windows-fet-compressor-sidechain \
	test-windows-auto-swell-sidechain \
	test-stadium-tap-phaser web-test-stadium-tap-phaser test-stadium-tap-chorus web-test-stadium-tap-chorus \
	test-windows-stadium-tap-modulation-reset \
	test-windows-fast-hard-gate-sidechain \
	test-windows-fractal-diatonic-guide \
	test-windows-diatonic-harmonizer \
	test-windows-fractal-three-voice-synth \
	test-multi-delay test-multi-delay-kill-dry test-multi-delay-cli test-multi-delay-cli-kill-dry \
	test-windows-multi-delay-echo-drive test-windows-multi-delay-kill-dry \
	web-build web-browser-test web-test web-test-mono-guitar-synth-arpeggiator \
	web-test-mono-guitar-synth-focused \
	web-test-de-esser-voice \
	web-test-jam-fretboard web-test-jam-tracks web-test-learn-notebook web-test-preset-share web-test-preset-library web-test-preset-edit-snapshot \
	plan-tonegrid-browser-preset-edit-copy-checkpoint apply-tonegrid-browser-preset-edit-copy-checkpoint verify-tonegrid-browser-preset-edit-copy-checkpoint test-tonegrid-browser-preset-edit-copy-checkpoint \
	plan-flagship-ui-preset-navigation-checkpoint apply-flagship-ui-preset-navigation-checkpoint verify-flagship-ui-preset-navigation-checkpoint test-flagship-ui-preset-navigation-checkpoint \
	plan-monosynth-save-rig-checkpoint apply-monosynth-save-rig-checkpoint verify-monosynth-save-rig-checkpoint test-monosynth-save-rig-checkpoint \
	plan-celestial-reverb-save-rig-checkpoint apply-celestial-reverb-save-rig-checkpoint verify-celestial-reverb-save-rig-checkpoint test-celestial-reverb-save-rig-checkpoint \
	plan-note-generator-ui-checkpoint apply-note-generator-ui-checkpoint verify-note-generator-ui-checkpoint test-note-generator-ui-checkpoint \
	plan-source-mobile-ui-checkpoint apply-source-mobile-ui-checkpoint verify-source-mobile-ui-checkpoint test-source-mobile-ui-checkpoint \
	plan-effect-discovery-mobile-ui-checkpoint apply-effect-discovery-mobile-ui-checkpoint verify-effect-discovery-mobile-ui-checkpoint test-effect-discovery-mobile-ui-checkpoint \
	plan-catalog-rig-handoff-mobile-ui-checkpoint apply-catalog-rig-handoff-mobile-ui-checkpoint verify-catalog-rig-handoff-mobile-ui-checkpoint test-catalog-rig-handoff-mobile-ui-checkpoint \
	plan-scene-mobile-ui-checkpoint apply-scene-mobile-ui-checkpoint verify-scene-mobile-ui-checkpoint test-scene-mobile-ui-checkpoint \
	plan-preset-mobile-ui-checkpoint apply-preset-mobile-ui-checkpoint verify-preset-mobile-ui-checkpoint test-preset-mobile-ui-checkpoint \
	plan-preset-share-mobile-ui-checkpoint apply-preset-share-mobile-ui-checkpoint verify-preset-share-mobile-ui-checkpoint test-preset-share-mobile-ui-checkpoint plan-preset-share-import-mobile-ui-checkpoint apply-preset-share-import-mobile-ui-checkpoint verify-preset-share-import-mobile-ui-checkpoint test-preset-share-import-mobile-ui-checkpoint plan-preset-share-keyboard-mobile-ui-checkpoint apply-preset-share-keyboard-mobile-ui-checkpoint verify-preset-share-keyboard-mobile-ui-checkpoint test-preset-share-keyboard-mobile-ui-checkpoint plan-preset-share-keyboard-export-mobile-ui-checkpoint apply-preset-share-keyboard-export-mobile-ui-checkpoint verify-preset-share-keyboard-export-mobile-ui-checkpoint test-preset-share-keyboard-export-mobile-ui-checkpoint \
	web-test-multi-delay-echo-drive web-test-multi-delay-kill-dry web-test-pre-pedal-pitch-engine test-pre-pedal-pitch-engine bench-pre-pedal-pitch-engine web-capture-ui-review web-mark-ui-artifact-reviewed test-ui-review-artifact web-test-ui-workspace web-test-preset-navigation web-test-workspace-route web-test-ui14f41-workspace-route-review web-test-ui14f42-loop-route-review web-test-ui14f43-compact-loop-route-review web-test-rig-monosynth-review web-test-ui14f76-monosynth-keyboard-review web-test-ui14f77-monosynth-page-keyboard-review web-test-ui14f78-monosynth-arp-keyboard-review web-test-ui14f79-monosynth-steps-keyboard-review web-test-ui14f80-monosynth-step-controls-review web-test-ui14f81-monosynth-upper-step-banks-review web-test-ui14f82-monosynth-bank-persistence-review web-test-ui14f83-monosynth-step-count-banks-review web-test-ui14f84-monosynth-exact-value-review web-test-ui14f85-monosynth-step-boundary-review web-test-ui14f86-monosynth-arp-timing-review web-test-ui14f87-monosynth-arp-division-review web-test-ui14f88-monosynth-arp-free-division-review web-test-ui14f89-monosynth-arp-synced-return-review web-test-ui14f90-monosynth-arp-enable-review web-test-ui14f91-monosynth-arp-release-review web-test-ui14f92-monosynth-arp-accessibility-review web-test-ui14f93-monosynth-arp-free-accessibility-review web-test-ui14f94-monosynth-bank-accessibility-review web-test-ui14f95-perform-switch-accessibility-review web-test-ui14f96-monosynth-page-accessibility-review web-test-ui14f97-preset-export-compact-review web-test-ui14f98-preset-import-compact-review web-test-ui14f99-preset-delete-compact-review web-test-ui14f100-empty-library-save-review web-test-rig-note-review web-test-rig-celestial-review web-test-rig-discovery-review web-test-rig-handoff web-test-rig-handoff-review web-test-rig-keyboard-summary-review web-test-rig-chain-first-review web-test-rig-legacy-numeric-review web-test-rig-legacy-numeric-keyboard-review web-test-ui14f107-pedal-compressor-keyboard-review web-test-ui14f108-optical-compressor-keyboard-review web-test-ui14f109-auto-swell-keyboard-review web-test-ui14f50-compact-numeric-editor-review web-test-ui14f51-compact-add-replace-review web-test-ui14f57-compact-keyboard-rig-reorder-review web-test-ui14f58-compact-workspace-route-review web-test-ui14f59-effect-number-contrast-review web-test-ui14f60-source-accessibility-review web-test-ui14f61-source-controls-accessibility-review web-test-ui14f62-tablet-scene-library-review web-test-ui14f63-tablet-scene-save-load-review web-test-ui14f64-tablet-preset-recovery-review web-test-ui14f65-tablet-add-replace-review web-test-ui14f66-tablet-add-keep-review web-test-ui14f67-tablet-practice-loop-review web-test-ui14f68-tablet-deformer-practice-review web-test-ui14f69-tablet-deformer-clear-review web-test-ui14f70-mobile-deformer-clear-review web-test-practice-loop-keyboard-review web-test-rig-replace-keyboard-review web-test-rig-reorder-review web-test-rig-keyboard-edit-mobile-review web-test-rig-keyboard-bypass-mobile-review web-test-scene-mobile-review web-test-scene-keyboard-mobile-review web-test-scene-assignment-keyboard-mobile-review web-test-ui14f45-compact-scene-review web-test-ui14f46-compact-scene-library-review web-test-ui14f47-compact-scene-save-load-review web-test-ui14f48-local-source-output-play-review web-test-ui14f49-compact-discovery-review web-test-scene-tablet-desktop-review web-test-scene-library-keyboard-mobile-review web-test-scene-save-load-keyboard-mobile-review web-test-preset-mobile-review web-test-preset-save-open-keyboard-mobile-review web-test-ui14f44-compact-preset-review web-test-preset-unsupported-order-review web-test-preset-share-mobile-review web-test-preset-share-import-mobile-review web-test-preset-share-keyboard-mobile-review web-test-preset-share-keyboard-export-mobile-review web-test-ui14f97-preset-export-compact-review \
	web-test-prime-block-mix-cached \
	web-test-mercator-distortion web-serve diff-check bench-pitch-ring-mod \
	test-mercator-distortion bench-mercator-distortion bench-muff-fuzz bench-rock-box-dist bench-rock-box-boost test-rock-box-boost test-rock-box-dist bench-multi-delay-echo-drive plan-stadium-tap-modulation-wasapi-checkpoint apply-stadium-tap-modulation-wasapi-checkpoint verify-stadium-tap-modulation-wasapi-checkpoint test-stadium-tap-modulation-wasapi-checkpoint \
	plan-pick-burst-checkpoint apply-pick-burst-checkpoint verify-pick-burst-checkpoint test-pick-burst-checkpoint \
	plan-rig-keyboard-edit-mobile-ui-checkpoint apply-rig-keyboard-edit-mobile-ui-checkpoint verify-rig-keyboard-edit-mobile-ui-checkpoint test-rig-keyboard-edit-mobile-ui-checkpoint \
	plan-rig-keyboard-bypass-mobile-ui-checkpoint apply-rig-keyboard-bypass-mobile-ui-checkpoint verify-rig-keyboard-bypass-mobile-ui-checkpoint test-rig-keyboard-bypass-mobile-ui-checkpoint \
	plan-scene-keyboard-mobile-ui-checkpoint apply-scene-keyboard-mobile-ui-checkpoint verify-scene-keyboard-mobile-ui-checkpoint test-scene-keyboard-mobile-ui-checkpoint \
	plan-scene-assignment-keyboard-mobile-ui-checkpoint apply-scene-assignment-keyboard-mobile-ui-checkpoint verify-scene-assignment-keyboard-mobile-ui-checkpoint test-scene-assignment-keyboard-mobile-ui-checkpoint \
	plan-scene-save-load-keyboard-mobile-ui-checkpoint apply-scene-save-load-keyboard-mobile-ui-checkpoint verify-scene-save-load-keyboard-mobile-ui-checkpoint test-scene-save-load-keyboard-mobile-ui-checkpoint \
	plan-scene-library-keyboard-mobile-ui-checkpoint apply-scene-library-keyboard-mobile-ui-checkpoint verify-scene-library-keyboard-mobile-ui-checkpoint test-scene-library-keyboard-mobile-ui-checkpoint \
	plan-preset-save-open-keyboard-mobile-ui-checkpoint apply-preset-save-open-keyboard-mobile-ui-checkpoint verify-preset-save-open-keyboard-mobile-ui-checkpoint test-preset-save-open-keyboard-mobile-ui-checkpoint \
	plan-monosynth-preset-review-780-ui-checkpoint apply-monosynth-preset-review-780-ui-checkpoint verify-monosynth-preset-review-780-ui-checkpoint test-monosynth-preset-review-780-ui-checkpoint \
	plan-ui14f32-keyboard-summary-checkpoint test-ui14f32-keyboard-summary-checkpoint apply-ui14f32-keyboard-summary-checkpoint verify-ui14f32-keyboard-summary-checkpoint \
	plan-ui14f33-chain-first-editor-checkpoint test-ui14f33-chain-first-editor-checkpoint apply-ui14f33-chain-first-editor-checkpoint verify-ui14f33-chain-first-editor-checkpoint \
	plan-ui14f34-legacy-numeric-checkpoint test-ui14f34-legacy-numeric-checkpoint apply-ui14f34-legacy-numeric-checkpoint verify-ui14f34-legacy-numeric-checkpoint \
	plan-ui14f35-legacy-numeric-keyboard-checkpoint test-ui14f35-legacy-numeric-keyboard-checkpoint apply-ui14f35-legacy-numeric-keyboard-checkpoint verify-ui14f35-legacy-numeric-keyboard-checkpoint \
	plan-ui14f36-practice-loop-keyboard-checkpoint test-ui14f36-practice-loop-keyboard-checkpoint apply-ui14f36-practice-loop-keyboard-checkpoint verify-ui14f36-practice-loop-keyboard-checkpoint \
	plan-ui14f37-rig-replace-keyboard-checkpoint test-ui14f37-rig-replace-keyboard-checkpoint apply-ui14f37-rig-replace-keyboard-checkpoint verify-ui14f37-rig-replace-keyboard-checkpoint \
	plan-ui14f38-live-rig-reorder-checkpoint test-ui14f38-live-rig-reorder-checkpoint apply-ui14f38-live-rig-reorder-checkpoint verify-ui14f38-live-rig-reorder-checkpoint \
	plan-ui14f39-unsupported-preset-checkpoint test-ui14f39-unsupported-preset-checkpoint apply-ui14f39-unsupported-preset-checkpoint verify-ui14f39-unsupported-preset-checkpoint \
	plan-ui14f40-scene-perform-checkpoint test-ui14f40-scene-perform-checkpoint apply-ui14f40-scene-perform-checkpoint verify-ui14f40-scene-perform-checkpoint \
	plan-ui14f41-workspace-route-checkpoint test-ui14f41-workspace-route-checkpoint apply-ui14f41-workspace-route-checkpoint verify-ui14f41-workspace-route-checkpoint \
	plan-ui14f42-loop-route-checkpoint test-ui14f42-loop-route-checkpoint apply-ui14f42-loop-route-checkpoint verify-ui14f42-loop-route-checkpoint \
	plan-ui14f43-compact-loop-route-checkpoint test-ui14f43-compact-loop-route-checkpoint apply-ui14f43-compact-loop-route-checkpoint verify-ui14f43-compact-loop-route-checkpoint \
	plan-ui14f44-compact-preset-checkpoint test-ui14f44-compact-preset-checkpoint apply-ui14f44-compact-preset-checkpoint verify-ui14f44-compact-preset-checkpoint \
	plan-ui14f45-compact-scene-checkpoint test-ui14f45-compact-scene-checkpoint apply-ui14f45-compact-scene-checkpoint verify-ui14f45-compact-scene-checkpoint \
	plan-ui14f46-compact-scene-library-checkpoint test-ui14f46-compact-scene-library-checkpoint apply-ui14f46-compact-scene-library-checkpoint verify-ui14f46-compact-scene-library-checkpoint \
	plan-ui14f47-compact-scene-save-load-checkpoint test-ui14f47-compact-scene-save-load-checkpoint apply-ui14f47-compact-scene-save-load-checkpoint verify-ui14f47-compact-scene-save-load-checkpoint \
	plan-ui14f48-local-source-output-play-checkpoint test-ui14f48-local-source-output-play-checkpoint apply-ui14f48-local-source-output-play-checkpoint verify-ui14f48-local-source-output-play-checkpoint \
	plan-ui14f49-compact-discovery-checkpoint test-ui14f49-compact-discovery-checkpoint apply-ui14f49-compact-discovery-checkpoint verify-ui14f49-compact-discovery-checkpoint \
	plan-ui14f50-compact-numeric-checkpoint test-ui14f50-compact-numeric-checkpoint apply-ui14f50-compact-numeric-checkpoint verify-ui14f50-compact-numeric-checkpoint \
	plan-ui14f51-compact-add-replace-checkpoint test-ui14f51-compact-add-replace-checkpoint apply-ui14f51-compact-add-replace-checkpoint verify-ui14f51-compact-add-replace-checkpoint \
	plan-ui14f52-compact-add-keep-checkpoint test-ui14f52-compact-add-keep-checkpoint apply-ui14f52-compact-add-keep-checkpoint verify-ui14f52-compact-add-keep-checkpoint \
	web-test-ui14f52-compact-add-keep-review web-test-ui14f53-compact-add-keep-review web-test-ui14f54-compact-touch-parameter-review web-test-ui14f55-compact-touch-bypass-review web-test-ui14f56-compact-touch-rig-reorder-review \
	plan-ui14f53-compact-touch-add-keep-checkpoint test-ui14f53-compact-touch-add-keep-checkpoint apply-ui14f53-compact-touch-add-keep-checkpoint verify-ui14f53-compact-touch-add-keep-checkpoint \
	plan-ui14f54-touch-parameter-checkpoint test-ui14f54-touch-parameter-checkpoint apply-ui14f54-touch-parameter-checkpoint verify-ui14f54-touch-parameter-checkpoint \
	plan-ui14f55-touch-bypass-checkpoint test-ui14f55-touch-bypass-checkpoint apply-ui14f55-touch-bypass-checkpoint verify-ui14f55-touch-bypass-checkpoint \
	plan-ui14f56-touch-rig-reorder-checkpoint test-ui14f56-touch-rig-reorder-checkpoint apply-ui14f56-touch-rig-reorder-checkpoint verify-ui14f56-touch-rig-reorder-checkpoint \
	plan-ui14f57-compact-keyboard-rig-reorder-checkpoint test-ui14f57-compact-keyboard-rig-reorder-checkpoint apply-ui14f57-compact-keyboard-rig-reorder-checkpoint verify-ui14f57-compact-keyboard-rig-reorder-checkpoint \
	plan-ui14f58-compact-workspace-route-checkpoint test-ui14f58-compact-workspace-route-checkpoint apply-ui14f58-compact-workspace-route-checkpoint verify-ui14f58-compact-workspace-route-checkpoint plan-ui14f59-effect-number-contrast-checkpoint test-ui14f59-effect-number-contrast-checkpoint apply-ui14f59-effect-number-contrast-checkpoint verify-ui14f59-effect-number-contrast-checkpoint plan-ui14f60-source-accessibility-checkpoint test-ui14f60-source-accessibility-checkpoint apply-ui14f60-source-accessibility-checkpoint verify-ui14f60-source-accessibility-checkpoint plan-ui14f61-source-controls-accessibility-checkpoint test-ui14f61-source-controls-accessibility-checkpoint apply-ui14f61-source-controls-accessibility-checkpoint verify-ui14f61-source-controls-accessibility-checkpoint plan-ui14f62-tablet-scene-library-checkpoint test-ui14f62-tablet-scene-library-checkpoint apply-ui14f62-tablet-scene-library-checkpoint verify-ui14f62-tablet-scene-library-checkpoint plan-ui14f63-tablet-scene-save-load-checkpoint test-ui14f63-tablet-scene-save-load-checkpoint apply-ui14f63-tablet-scene-save-load-checkpoint verify-ui14f63-tablet-scene-save-load-checkpoint plan-ui14f64-tablet-preset-recovery-checkpoint test-ui14f64-tablet-preset-recovery-checkpoint apply-ui14f64-tablet-preset-recovery-checkpoint verify-ui14f64-tablet-preset-recovery-checkpoint plan-ui14f65-tablet-preset-open-checkpoint test-ui14f65-tablet-preset-open-checkpoint apply-ui14f65-tablet-preset-open-checkpoint verify-ui14f65-tablet-preset-open-checkpoint plan-ui14f66-tablet-add-replace-checkpoint test-ui14f66-tablet-add-replace-checkpoint apply-ui14f66-tablet-add-replace-checkpoint verify-ui14f66-tablet-add-replace-checkpoint \
	plan-ui14f67-tablet-add-keep-checkpoint test-ui14f67-tablet-add-keep-checkpoint apply-ui14f67-tablet-add-keep-checkpoint verify-ui14f67-tablet-add-keep-checkpoint \
	plan-ui14f68-tablet-practice-loop-checkpoint test-ui14f68-tablet-practice-loop-checkpoint apply-ui14f68-tablet-practice-loop-checkpoint verify-ui14f68-tablet-practice-loop-checkpoint \
	plan-ui14f69-tablet-deformer-checkpoint test-ui14f69-tablet-deformer-checkpoint apply-ui14f69-tablet-deformer-checkpoint verify-ui14f69-tablet-deformer-checkpoint \
	plan-ui14f70-tablet-deformer-clear-checkpoint test-ui14f70-tablet-deformer-clear-checkpoint apply-ui14f70-tablet-deformer-clear-checkpoint verify-ui14f70-tablet-deformer-clear-checkpoint \
	plan-ui14f71-mobile-deformer-checkpoint test-ui14f71-mobile-deformer-checkpoint apply-ui14f71-mobile-deformer-checkpoint verify-ui14f71-mobile-deformer-checkpoint \
	web-test-ui14f72-mobile-deformer-run-details-review plan-ui14f72-mobile-deformer-details-checkpoint test-ui14f72-mobile-deformer-details-checkpoint apply-ui14f72-mobile-deformer-details-checkpoint verify-ui14f72-mobile-deformer-details-checkpoint

.PHONY: web-test-ui14f73-mobile-deformer-unavailable-review plan-ui14f73-deformer-unavailable-checkpoint test-ui14f73-deformer-unavailable-checkpoint apply-ui14f73-deformer-unavailable-checkpoint verify-ui14f73-deformer-unavailable-checkpoint
.PHONY: web-test-ui14f74-mobile-deformer-retry-review plan-ui14f74-deformer-retry-checkpoint test-ui14f74-deformer-retry-checkpoint apply-ui14f74-deformer-retry-checkpoint verify-ui14f74-deformer-retry-checkpoint
.PHONY: web-test-ui14f75-mobile-deformer-startup-recovery-review
.PHONY: plan-ui14f75-deformer-recovery-checkpoint test-ui14f75-deformer-recovery-checkpoint apply-ui14f75-deformer-recovery-checkpoint verify-ui14f75-deformer-recovery-checkpoint
.PHONY: plan-ui14f76-monosynth-keyboard-checkpoint test-ui14f76-monosynth-keyboard-checkpoint apply-ui14f76-monosynth-keyboard-checkpoint verify-ui14f76-monosynth-keyboard-checkpoint
.PHONY: web-test-ui14f77-monosynth-page-keyboard-review
.PHONY: plan-ui14f77-monosynth-page-checkpoint test-ui14f77-monosynth-page-checkpoint apply-ui14f77-monosynth-page-checkpoint verify-ui14f77-monosynth-page-checkpoint
.PHONY: web-test-ui14f78-monosynth-arp-keyboard-review
.PHONY: plan-ui14f78-monosynth-arp-checkpoint test-ui14f78-monosynth-arp-checkpoint apply-ui14f78-monosynth-arp-checkpoint verify-ui14f78-monosynth-arp-checkpoint
.PHONY: web-test-ui14f79-monosynth-steps-keyboard-review
.PHONY: web-test-ui14f80-monosynth-step-controls-review
.PHONY: web-test-ui14f81-monosynth-upper-step-banks-review
.PHONY: web-test-ui14f82-monosynth-bank-persistence-review web-test-ui14f83-monosynth-step-count-banks-review web-test-ui14f84-monosynth-exact-value-review
.PHONY: web-test-ui14f85-monosynth-step-boundary-review
.PHONY: web-test-ui14f86-monosynth-arp-timing-review
.PHONY: web-test-ui14f87-monosynth-arp-division-review
.PHONY: web-test-ui14f88-monosynth-arp-free-division-review
.PHONY: web-test-ui14f89-monosynth-arp-synced-return-review
.PHONY: web-test-ui14f90-monosynth-arp-enable-review
.PHONY: web-test-ui14f91-monosynth-arp-release-review
.PHONY: web-test-ui14f92-monosynth-arp-accessibility-review web-test-ui14f93-monosynth-arp-free-accessibility-review web-test-ui14f94-monosynth-bank-accessibility-review web-test-ui14f95-perform-switch-accessibility-review web-test-ui14f96-monosynth-page-accessibility-review
.PHONY: web-test-ui14f97-preset-export-compact-review
.PHONY: web-test-ui14f98-preset-import-compact-review
.PHONY: web-test-ui14f99-preset-delete-compact-review
.PHONY: web-test-ui14f100-empty-library-save-review
.PHONY: web-test-ui14f101-preset-library-accessibility-review
.PHONY: web-test-ui14f102-compact-practice-loop-review
.PHONY: web-test-ui14f103-compact-deformer-review
.PHONY: web-test-ui14f104-compact-deformer-recovery-review
.PHONY: plan-ui14f104-compact-deformer-recovery-checkpoint test-ui14f104-compact-deformer-recovery-checkpoint apply-ui14f104-compact-deformer-recovery-checkpoint verify-ui14f104-compact-deformer-recovery-checkpoint
.PHONY: plan-ui14f105-crosswalk-closeout-checkpoint test-ui14f105-crosswalk-closeout-checkpoint apply-ui14f105-crosswalk-closeout-checkpoint verify-ui14f105-crosswalk-closeout-checkpoint
.PHONY: plan-ui14f106-noise-gate-keyboard-checkpoint test-ui14f106-noise-gate-keyboard-checkpoint apply-ui14f106-noise-gate-keyboard-checkpoint verify-ui14f106-noise-gate-keyboard-checkpoint
.PHONY: plan-ui14f107-pedal-comp-keyboard-checkpoint test-ui14f107-pedal-comp-keyboard-checkpoint apply-ui14f107-pedal-comp-keyboard-checkpoint verify-ui14f107-pedal-comp-keyboard-checkpoint
.PHONY: plan-ui14f108-optical-keyboard-checkpoint test-ui14f108-optical-keyboard-checkpoint apply-ui14f108-optical-keyboard-checkpoint verify-ui14f108-optical-keyboard-checkpoint
.PHONY: plan-ui14f109-auto-swell-keyboard-checkpoint test-ui14f109-auto-swell-keyboard-checkpoint apply-ui14f109-auto-swell-keyboard-checkpoint verify-ui14f109-auto-swell-keyboard-checkpoint
.PHONY: plan-ui14f109-auto-swell-keyboard-checkpoint test-ui14f109-auto-swell-keyboard-checkpoint apply-ui14f109-auto-swell-keyboard-checkpoint verify-ui14f109-auto-swell-keyboard-checkpoint
.PHONY: plan-ui14d90-mercator-persistence-checkpoint test-ui14d90-mercator-persistence-checkpoint apply-ui14d90-mercator-persistence-checkpoint verify-ui14d90-mercator-persistence-checkpoint
.PHONY: plan-ui14d91-tzf-persistence-checkpoint test-ui14d91-tzf-persistence-checkpoint apply-ui14d91-tzf-persistence-checkpoint verify-ui14d91-tzf-persistence-checkpoint
.PHONY: web-test-ui14d91-tzf-persistence-review
.PHONY: web-test-ui14d92-octobot-persistence-review
.PHONY: web-test-ui14d93-am-ring-mod-persistence-review
.PHONY: plan-ui14d92-octobot-persistence-checkpoint test-ui14d92-octobot-persistence-checkpoint apply-ui14d92-octobot-persistence-checkpoint verify-ui14d92-octobot-persistence-checkpoint
.PHONY: plan-ui14d93-am-ring-mod-persistence-checkpoint test-ui14d93-am-ring-mod-persistence-checkpoint apply-ui14d93-am-ring-mod-persistence-checkpoint verify-ui14d93-am-ring-mod-persistence-checkpoint
.PHONY: plan-ui14f79-monosynth-steps-checkpoint test-ui14f79-monosynth-steps-checkpoint apply-ui14f79-monosynth-steps-checkpoint verify-ui14f79-monosynth-steps-checkpoint
.PHONY: plan-ui14f80-monosynth-step-controls-checkpoint test-ui14f80-monosynth-step-controls-checkpoint apply-ui14f80-monosynth-step-controls-checkpoint verify-ui14f80-monosynth-step-controls-checkpoint
.PHONY: plan-ui14f81-monosynth-upper-step-banks-checkpoint test-ui14f81-monosynth-upper-step-banks-checkpoint apply-ui14f81-monosynth-upper-step-banks-checkpoint verify-ui14f81-monosynth-upper-step-banks-checkpoint
.PHONY: plan-ui14f82-monosynth-bank-persistence-checkpoint test-ui14f82-monosynth-bank-persistence-checkpoint apply-ui14f82-monosynth-bank-persistence-checkpoint verify-ui14f82-monosynth-bank-persistence-checkpoint
.PHONY: plan-ui14f83-monosynth-step-count-checkpoint test-ui14f83-monosynth-step-count-checkpoint apply-ui14f83-monosynth-step-count-checkpoint verify-ui14f83-monosynth-step-count-checkpoint
.PHONY: plan-ui14f84-monosynth-exact-value-checkpoint test-ui14f84-monosynth-exact-value-checkpoint apply-ui14f84-monosynth-exact-value-checkpoint verify-ui14f84-monosynth-exact-value-checkpoint
.PHONY: plan-ui14f85-monosynth-step-boundary-checkpoint test-ui14f85-monosynth-step-boundary-checkpoint apply-ui14f85-monosynth-step-boundary-checkpoint verify-ui14f85-monosynth-step-boundary-checkpoint
.PHONY: plan-ui14f86-monosynth-arp-timing-checkpoint test-ui14f86-monosynth-arp-timing-checkpoint apply-ui14f86-monosynth-arp-timing-checkpoint verify-ui14f86-monosynth-arp-timing-checkpoint
.PHONY: plan-ui14f87-monosynth-arp-division-checkpoint test-ui14f87-monosynth-arp-division-checkpoint apply-ui14f87-monosynth-arp-division-checkpoint verify-ui14f87-monosynth-arp-division-checkpoint
.PHONY: plan-ui14f88-monosynth-arp-free-division-checkpoint test-ui14f88-monosynth-arp-free-division-checkpoint apply-ui14f88-monosynth-arp-free-division-checkpoint verify-ui14f88-monosynth-arp-free-division-checkpoint

DATA_DIR ?= auto
FIXTURE_LINK ?= testdata/reference_audio
WEB_PORT ?= 8000
CHECKPOINT ?= all
EFFECT_DRAFT ?= octobot
VOICE_FIXTURE ?=

bootstrap-docs:
	$(PYTHON) scripts/bootstrap_docs.py

doctor:
	$(PYTHON) scripts/doctor.py

repo-status:
	$(PYTHON) scripts/repo_status.py

inspect-effect-draft:
	$(PYTHON) scripts/inspect_effect_draft.py "$(EFFECT_DRAFT)"

test-docs:
	$(PYTHON) scripts/validate_docs.py

inspect-effects-doc-status:
	$(PYTHON) scripts/inspect_effects_doc_status.py

configure:
	$(PYTHON) scripts/run_cmake.py configure

build:
	$(PYTHON) scripts/run_cmake.py build

test:
	$(PYTHON) scripts/validate_docs.py
	$(PYTHON) scripts/test_audio_fixtures.py
	$(PYTHON) scripts/test_effect_descriptor_manifest.py
	$(PYTHON) scripts/test_web_chrome_startup.py
	$(PYTHON) scripts/run_cmake.py test

.PHONY: test-effect-descriptor-manifest
test-effect-descriptor-manifest:
	$(PYTHON) scripts/test_effect_descriptor_manifest.py

.PHONY: test-web-chrome-startup
test-web-chrome-startup:
	$(PYTHON) scripts/test_web_chrome_startup.py

bench:
	$(PYTHON) scripts/run_cmake.py bench

bench-pitch-ring-mod:
	$(PYTHON) scripts/run_cmake.py bench-pitch-ring-mod

bench-mercator-distortion:
	$(PYTHON) scripts/run_cmake.py bench-mercator-distortion

test-mercator-distortion:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_mercator_distortion_tests --test-filter '^tabletfx_mercator_distortion_tests$$' --verbose

bench-muff-fuzz:
	$(PYTHON) scripts/run_cmake.py bench-muff-fuzz

test-pitch-ring-mod:
	$(PYTHON) scripts/run_cmake.py test --test-filter tabletfx_pitch_ring_mod_tests

test-peak-limiter:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_peak_limiter_tests --test-filter '^tabletfx_peak_limiter_tests$$' --verbose

# Focused utility regression for the fixed-storage chromatic tuner.
test-tuner:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_tuner_tests --test-filter '^tabletfx_tuner_tests$$' --verbose

test-multi-delay:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_multi_delay_tests --test-filter '^tabletfx_multi_delay_tests$$' --verbose

test-multi-delay-kill-dry: test-multi-delay

test-multi-delay-cli:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_offline --test-filter '^tabletfx_offline_cli_test$$' --verbose

test-multi-delay-cli-kill-dry: test-multi-delay-cli

bench-multi-delay-echo-drive:
	$(PYTHON) scripts/run_cmake.py bench-multi-delay-echo-drive

test-windows-multi-delay-echo-drive:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter '^tabletfx_wasapi_multi_delay_echo_drive_tests$$' --verbose

test-windows-multi-delay-kill-dry: test-windows-multi-delay-echo-drive

web-test-multi-delay-echo-drive: test-multi-delay-cli web-build
	$(PYTHON) scripts/web.py test-multi-delay-echo-drive

web-test-multi-delay-kill-dry: web-test-multi-delay-echo-drive

web-test-de-esser-voice: build web-build
	MULTIFX_VOICE_FIXTURE="$(VOICE_FIXTURE)" $(PYTHON) scripts/web.py test-de-esser-voice

audio-regression: build
	$(PYTHON) scripts/audio_regression.py --repo-root . --data-dir "$(DATA_DIR)" --link "$(FIXTURE_LINK)" --renderer build/native/tabletfx_offline

audio-regression-uncovered: build
	$(PYTHON) scripts/audio_regression.py --repo-root . --data-dir "$(DATA_DIR)" --link "$(FIXTURE_LINK)" --renderer build/native/tabletfx_offline --uncovered-tail

audio-fixtures-plan:
	$(PYTHON) scripts/audio_fixtures.py plan --repo-root . --data-dir "$(DATA_DIR)" --link "$(FIXTURE_LINK)"

audio-fixtures-fetch:
	$(PYTHON) scripts/audio_fixtures.py fetch --repo-root . --data-dir "$(DATA_DIR)" --link "$(FIXTURE_LINK)"

audio-fixtures-verify:
	$(PYTHON) scripts/audio_fixtures.py verify --repo-root . --data-dir "$(DATA_DIR)" --link "$(FIXTURE_LINK)"

audio-fixtures-inspect:
	$(PYTHON) scripts/audio_fixtures.py inspect --repo-root . --data-dir "$(DATA_DIR)" --link "$(FIXTURE_LINK)"


test-audio-fixtures:
	$(PYTHON) scripts/test_audio_fixtures.py

windows-cross-build:
	$(PYTHON) scripts/run_cmake.py windows-build

test-windows-host:
	$(PYTHON) scripts/run_cmake.py test --test-filter '^(tabletfx_wasapi_live_effect_processor_tests|tabletfx_wasapi_treble_booster_tests|tabletfx_wasapi_fractal_three_voice_synth_tests|tabletfx_wasapi_compressor_sidechain_tests|tabletfx_wasapi_pedal_compressor_sidechain_tests|tabletfx_wasapi_optical_compressor_sidechain_tests|tabletfx_wasapi_fet_compressor_sidechain_tests|tabletfx_wasapi_fast_hard_gate_sidechain_tests|tabletfx_wasapi_noise_gate_sidechain_tests)$$' --verbose

# Run the live WASAPI toggle/tail regressions without timing benchmarks.
test-windows-switch-continuity:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter '^tabletfx_wasapi_switch_continuity_tests$$' --verbose

test-windows-pre-pedal-pitch-engine:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_pre_pedal_pitch_engine_tests --test-filter '^tabletfx_wasapi_pre_pedal_pitch_engine_tests$$' --verbose

test-windows-treble-booster:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_treble_booster_tests --test-filter '^tabletfx_wasapi_treble_booster_tests$$' --verbose

test-windows-block-mix:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter '^tabletfx_wasapi_block_mix_tests$$' --verbose

test-windows-poly-pitch-shifter:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter '^tabletfx_wasapi_poly_pitch_shifter_tests$$' --verbose

test-windows-stereo-filter:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter '^tabletfx_wasapi_stereo_filter_tests$$' --verbose

test-windows-convolution-reverb:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter '^tabletfx_wasapi_convolution_reverb_tests$$' --verbose

test-windows-phrase-looper:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter '^tabletfx_wasapi_phrase_looper_tests$$' --verbose

test-windows-glooper:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter '^tabletfx_wasapi_glooper_tests$$' --verbose

test-windows-shuffling-looper:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter '^tabletfx_wasapi_shuffling_looper_tests$$' --verbose

test-windows-compressor-sidechain:
	$(PYTHON) scripts/run_cmake.py test --test-filter '^tabletfx_wasapi_compressor_sidechain_tests$$' --verbose

test-windows-pedal-compressor-sidechain:
	$(PYTHON) scripts/run_cmake.py test --test-filter '^tabletfx_wasapi_pedal_compressor_sidechain_tests$$' --verbose

test-windows-optical-compressor-sidechain:
	$(PYTHON) scripts/run_cmake.py test --test-filter '^tabletfx_wasapi_optical_compressor_sidechain_tests$$' --verbose

test-windows-fet-compressor-sidechain:
	$(PYTHON) scripts/run_cmake.py test --test-filter '^tabletfx_wasapi_fet_compressor_sidechain_tests$$' --verbose

test-windows-fast-hard-gate-sidechain:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter '^tabletfx_wasapi_fast_hard_gate_sidechain_tests$$' --verbose

test-windows-noise-gate-sidechain:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter '^tabletfx_wasapi_noise_gate_sidechain_tests$$' --verbose

test-windows-auto-swell-sidechain:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter '^tabletfx_wasapi_auto_swell_sidechain_tests$$' --verbose

test-windows-fractal-diatonic-guide:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_live_processor_tests --test-filter '^tabletfx_wasapi_fractal_diatonic_guide_tests$$' --verbose

test-windows-diatonic-harmonizer:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_diatonic_harmonizer_tests --test-filter '^tabletfx_wasapi_diatonic_harmonizer_tests$$' --verbose

test-windows-fractal-three-voice-synth:
	$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_wasapi_fractal_three_voice_synth_tests --test-filter '^tabletfx_wasapi_fractal_three_voice_synth_tests$$' --verbose

web-toolchain-bootstrap:
	$(PYTHON) scripts/web.py bootstrap-toolchain

web-toolchain-verify:
	$(PYTHON) scripts/web.py verify-toolchain

.PHONY: effect-descriptor-manifest-update effect-descriptor-manifest-verify web-js-check

effect-descriptor-manifest-update:
	$(PYTHON) scripts/effect_descriptor_manifest.py update

effect-descriptor-manifest-verify:
	$(PYTHON) scripts/effect_descriptor_manifest.py verify

web-js-check:
	node --check web/app.js

web-build: web-js-check effect-descriptor-manifest-verify
	$(PYTHON) scripts/web.py build

web-test: test web-build
	$(PYTHON) scripts/web.py test

test-sweep-delay-browser: test web-build
	$(PYTHON) scripts/web.py test-sweep-delay

web-browser-test:
	$(PYTHON) scripts/web.py test

.PHONY: web-test-jam-fretboard
web-test-jam-fretboard:
	$(PYTHON) scripts/web.py test-jam-fretboard

.PHONY: web-test-jam-tracks
web-test-jam-tracks: test-jam-catalogue
	$(PYTHON) scripts/web.py test-jam-tracks

# Strict JSON and browser-storage regression for the project-authored JAM catalogue.
.PHONY: test-jam-catalogue
test-jam-catalogue:
	$(PYTHON) scripts/web.py test-jam-catalogue

.PHONY: test-localization web-test-onboarding
test-localization:
	$(NODE) --check --input-type=module < web/app.js
	$(NODE) --test web/localization_test.mjs web/live_localization_test.mjs

web-test-onboarding: test-localization
	$(PYTHON) scripts/web.py test-onboarding

.PHONY: web-test-diagnostics
web-test-diagnostics:
	$(PYTHON) scripts/web.py test-diagnostics

.PHONY: web-test-scene-share
web-test-scene-share:
	$(PYTHON) scripts/web.py test-scene-share

.PHONY: web-test-preset-share
web-test-preset-share:
	$(PYTHON) scripts/web.py test-preset-share

.PHONY: web-test-learn-notebook
web-test-learn-notebook:
	$(PYTHON) scripts/web.py test-learn-notebook

.PHONY: web-test-mono-guitar-synth-arpeggiator
web-test-mono-guitar-synth-arpeggiator: test web-build
	$(PYTHON) scripts/web.py test-mono-guitar-synth-arpeggiator

.PHONY: web-test-mono-guitar-synth-focused
web-test-mono-guitar-synth-focused:
	$(PYTHON) scripts/web.py test-mono-guitar-synth-arpeggiator

web-test-mercator-distortion: test web-build
	$(PYTHON) scripts/web.py test-mercator-distortion

.PHONY: web-test-essex-vibe
web-test-essex-vibe: test web-build
	$(PYTHON) scripts/web.py test-essex-vibe

.PHONY: web-test-fractal-custom-shifter
web-test-fractal-custom-shifter: test-fractal-custom-shifter web-build
	$(PYTHON) scripts/web.py test-fractal-custom-shifter

.PHONY: web-test-fractal-plex-detune
web-test-fractal-plex-detune: test web-build
	$(PYTHON) scripts/web.py test-fractal-plex-detune

.PHONY: web-test-fractal-plex-time-lfo
web-test-fractal-plex-time-lfo: test-plex-delay-modulation web-build
	$(PYTHON) scripts/web.py test-fractal-plex-time-lfo

.PHONY: bench-fractal-custom-shifter
bench-fractal-custom-shifter: test-fractal-custom-shifter
	$(PYTHON) scripts/benchmark_fractal_custom_shifter.py

.PHONY: bench-fractal-plex-detune
bench-fractal-plex-detune:
	$(PYTHON) scripts/run_cmake.py bench-fractal-plex-detune

web-serve: web-build
	MULTIFX_WEB_PORT="$(WEB_PORT)" $(PYTHON) scripts/web.py serve

diff-check:
	$(PYTHON) scripts/check_repo_diff.py

include make/effects.mk
include make/research.mk
include make/nam.mk
include make/publish.mk

include make/performance.mk
include make/web.mk
include make/deformer_practice_test.mk
include make/xr1_wow_flutter.mk
include make/xr1_wow_flutter_browser.mk
include make/session_recording.mk
include make/linux_jack_host.mk
include make/android_oboe_host.mk
include make/windows_wasapi_diagnostics.mk
include make/windows_preset_host.mk
include make/preset_library.mk
include make/midi_controller.mk
include make/maintenance.mk
