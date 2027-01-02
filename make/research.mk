.PHONY: record-euclidean-checkpoint

record-euclidean-checkpoint:
	python3 scripts/record_euclidean_checkpoint.py

.PHONY: record-prime-drum-machine-checkpoint
record-prime-drum-machine-checkpoint:
	$(PYTHON) scripts/record_euclidean_checkpoint.py prime-drum-machine

.PHONY: plan-ui14f31-catalog-rig-selection-checkpoint apply-ui14f31-catalog-rig-selection-checkpoint verify-ui14f31-catalog-rig-selection-checkpoint
plan-ui14f31-catalog-rig-selection-checkpoint:
	$(PYTHON) scripts/record_ui14f31_catalog_rig_selection_checkpoint.py plan

apply-ui14f31-catalog-rig-selection-checkpoint:
	$(PYTHON) scripts/record_ui14f31_catalog_rig_selection_checkpoint.py apply

verify-ui14f31-catalog-rig-selection-checkpoint:
	$(PYTHON) scripts/record_ui14f31_catalog_rig_selection_checkpoint.py verify

.PHONY: plan-ui14f32-keyboard-summary-checkpoint test-ui14f32-keyboard-summary-checkpoint apply-ui14f32-keyboard-summary-checkpoint verify-ui14f32-keyboard-summary-checkpoint
plan-ui14f32-keyboard-summary-checkpoint:
	$(PYTHON) scripts/record_ui14f32_keyboard_summary_checkpoint.py plan

test-ui14f32-keyboard-summary-checkpoint:
	$(PYTHON) scripts/record_ui14f32_keyboard_summary_checkpoint.py test

apply-ui14f32-keyboard-summary-checkpoint:
	$(PYTHON) scripts/record_ui14f32_keyboard_summary_checkpoint.py apply

verify-ui14f32-keyboard-summary-checkpoint:
	$(PYTHON) scripts/record_ui14f32_keyboard_summary_checkpoint.py verify

.PHONY: plan-ui14f33-chain-first-editor-checkpoint test-ui14f33-chain-first-editor-checkpoint apply-ui14f33-chain-first-editor-checkpoint verify-ui14f33-chain-first-editor-checkpoint
plan-ui14f33-chain-first-editor-checkpoint:
	$(PYTHON) scripts/record_ui14f33_chain_first_editor_checkpoint.py plan

test-ui14f33-chain-first-editor-checkpoint:
	$(PYTHON) scripts/record_ui14f33_chain_first_editor_checkpoint.py test

apply-ui14f33-chain-first-editor-checkpoint:
	$(PYTHON) scripts/record_ui14f33_chain_first_editor_checkpoint.py apply

verify-ui14f33-chain-first-editor-checkpoint:
	$(PYTHON) scripts/record_ui14f33_chain_first_editor_checkpoint.py verify

.PHONY: plan-ui14f34-legacy-numeric-checkpoint test-ui14f34-legacy-numeric-checkpoint apply-ui14f34-legacy-numeric-checkpoint verify-ui14f34-legacy-numeric-checkpoint
plan-ui14f34-legacy-numeric-checkpoint:
	$(PYTHON) scripts/record_ui14f34_legacy_numeric_checkpoint.py plan

test-ui14f34-legacy-numeric-checkpoint:
	$(PYTHON) scripts/record_ui14f34_legacy_numeric_checkpoint.py test

apply-ui14f34-legacy-numeric-checkpoint:
	$(PYTHON) scripts/record_ui14f34_legacy_numeric_checkpoint.py apply

verify-ui14f34-legacy-numeric-checkpoint:
	$(PYTHON) scripts/record_ui14f34_legacy_numeric_checkpoint.py verify

.PHONY: plan-ui14f35-legacy-numeric-keyboard-checkpoint test-ui14f35-legacy-numeric-keyboard-checkpoint apply-ui14f35-legacy-numeric-keyboard-checkpoint verify-ui14f35-legacy-numeric-keyboard-checkpoint
plan-ui14f35-legacy-numeric-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f35_legacy_numeric_keyboard_checkpoint.py plan

test-ui14f35-legacy-numeric-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f35_legacy_numeric_keyboard_checkpoint.py test

apply-ui14f35-legacy-numeric-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f35_legacy_numeric_keyboard_checkpoint.py apply

verify-ui14f35-legacy-numeric-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f35_legacy_numeric_keyboard_checkpoint.py verify

.PHONY: plan-ui14f36-practice-loop-keyboard-checkpoint test-ui14f36-practice-loop-keyboard-checkpoint apply-ui14f36-practice-loop-keyboard-checkpoint verify-ui14f36-practice-loop-keyboard-checkpoint
plan-ui14f36-practice-loop-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f36_practice_loop_keyboard_checkpoint.py plan

test-ui14f36-practice-loop-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f36_practice_loop_keyboard_checkpoint.py test

apply-ui14f36-practice-loop-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f36_practice_loop_keyboard_checkpoint.py apply

verify-ui14f36-practice-loop-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f36_practice_loop_keyboard_checkpoint.py verify

.PHONY: plan-ui14f37-rig-replace-keyboard-checkpoint test-ui14f37-rig-replace-keyboard-checkpoint apply-ui14f37-rig-replace-keyboard-checkpoint verify-ui14f37-rig-replace-keyboard-checkpoint
plan-ui14f37-rig-replace-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f37_rig_replace_keyboard_checkpoint.py plan

test-ui14f37-rig-replace-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f37_rig_replace_keyboard_checkpoint.py test

apply-ui14f37-rig-replace-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f37_rig_replace_keyboard_checkpoint.py apply

verify-ui14f37-rig-replace-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f37_rig_replace_keyboard_checkpoint.py verify

.PHONY: plan-ui14f38-live-rig-reorder-checkpoint test-ui14f38-live-rig-reorder-checkpoint apply-ui14f38-live-rig-reorder-checkpoint verify-ui14f38-live-rig-reorder-checkpoint
plan-ui14f38-live-rig-reorder-checkpoint:
	$(PYTHON) scripts/record_ui14f38_live_rig_reorder_checkpoint.py plan

test-ui14f38-live-rig-reorder-checkpoint:
	$(PYTHON) scripts/record_ui14f38_live_rig_reorder_checkpoint.py test

apply-ui14f38-live-rig-reorder-checkpoint:
	$(PYTHON) scripts/record_ui14f38_live_rig_reorder_checkpoint.py apply

verify-ui14f38-live-rig-reorder-checkpoint:
	$(PYTHON) scripts/record_ui14f38_live_rig_reorder_checkpoint.py verify

.PHONY: plan-ui14f39-unsupported-preset-checkpoint test-ui14f39-unsupported-preset-checkpoint apply-ui14f39-unsupported-preset-checkpoint verify-ui14f39-unsupported-preset-checkpoint
plan-ui14f39-unsupported-preset-checkpoint:
	$(PYTHON) scripts/record_ui14f39_unsupported_preset_checkpoint.py plan

test-ui14f39-unsupported-preset-checkpoint:
	$(PYTHON) scripts/record_ui14f39_unsupported_preset_checkpoint.py test

apply-ui14f39-unsupported-preset-checkpoint:
	$(PYTHON) scripts/record_ui14f39_unsupported_preset_checkpoint.py apply

verify-ui14f39-unsupported-preset-checkpoint:
	$(PYTHON) scripts/record_ui14f39_unsupported_preset_checkpoint.py verify

# Tablet and desktop browser scene/assignment/Perform review checkpoint.
.PHONY: plan-ui14f40-scene-perform-checkpoint test-ui14f40-scene-perform-checkpoint apply-ui14f40-scene-perform-checkpoint verify-ui14f40-scene-perform-checkpoint
plan-ui14f40-scene-perform-checkpoint:
	$(PYTHON) scripts/record_ui14f40_scene_perform_checkpoint.py plan

test-ui14f40-scene-perform-checkpoint:
	$(PYTHON) scripts/record_ui14f40_scene_perform_checkpoint.py test

apply-ui14f40-scene-perform-checkpoint:
	$(PYTHON) scripts/record_ui14f40_scene_perform_checkpoint.py apply

verify-ui14f40-scene-perform-checkpoint:
	$(PYTHON) scripts/record_ui14f40_scene_perform_checkpoint.py verify

# Browser workspace-route research and crosswalk checkpoint.
.PHONY: plan-ui14f41-workspace-route-checkpoint test-ui14f41-workspace-route-checkpoint apply-ui14f41-workspace-route-checkpoint verify-ui14f41-workspace-route-checkpoint
plan-ui14f41-workspace-route-checkpoint:
	$(PYTHON) scripts/record_ui14f41_workspace_route_checkpoint.py plan

test-ui14f41-workspace-route-checkpoint:
	$(PYTHON) scripts/record_ui14f41_workspace_route_checkpoint.py test

apply-ui14f41-workspace-route-checkpoint:
	$(PYTHON) scripts/record_ui14f41_workspace_route_checkpoint.py apply

verify-ui14f41-workspace-route-checkpoint:
	$(PYTHON) scripts/record_ui14f41_workspace_route_checkpoint.py verify

# Browser A–B practice-loop route research and crosswalk checkpoint.
.PHONY: plan-ui14f42-loop-route-checkpoint test-ui14f42-loop-route-checkpoint apply-ui14f42-loop-route-checkpoint verify-ui14f42-loop-route-checkpoint
plan-ui14f42-loop-route-checkpoint:
	$(PYTHON) scripts/record_ui14f42_loop_route_checkpoint.py plan

test-ui14f42-loop-route-checkpoint:
	$(PYTHON) scripts/record_ui14f42_loop_route_checkpoint.py test

apply-ui14f42-loop-route-checkpoint:
	$(PYTHON) scripts/record_ui14f42_loop_route_checkpoint.py apply

verify-ui14f42-loop-route-checkpoint:
	$(PYTHON) scripts/record_ui14f42_loop_route_checkpoint.py verify

# Compact browser A–B route research and crosswalk checkpoint.
.PHONY: plan-ui14f43-compact-loop-route-checkpoint test-ui14f43-compact-loop-route-checkpoint apply-ui14f43-compact-loop-route-checkpoint verify-ui14f43-compact-loop-route-checkpoint
plan-ui14f43-compact-loop-route-checkpoint:
	$(PYTHON) scripts/record_ui14f43_compact_loop_route_checkpoint.py plan

test-ui14f43-compact-loop-route-checkpoint:
	$(PYTHON) scripts/record_ui14f43_compact_loop_route_checkpoint.py test

apply-ui14f43-compact-loop-route-checkpoint:
	$(PYTHON) scripts/record_ui14f43_compact_loop_route_checkpoint.py apply

verify-ui14f43-compact-loop-route-checkpoint:
	$(PYTHON) scripts/record_ui14f43_compact_loop_route_checkpoint.py verify

# Compact saved-preset review and research crosswalk checkpoint.
.PHONY: plan-ui14f44-compact-preset-checkpoint test-ui14f44-compact-preset-checkpoint apply-ui14f44-compact-preset-checkpoint verify-ui14f44-compact-preset-checkpoint
plan-ui14f44-compact-preset-checkpoint:
	$(PYTHON) scripts/record_ui14f44_compact_preset_checkpoint.py plan

test-ui14f44-compact-preset-checkpoint:
	$(PYTHON) scripts/record_ui14f44_compact_preset_checkpoint.py test

apply-ui14f44-compact-preset-checkpoint:
	$(PYTHON) scripts/record_ui14f44_compact_preset_checkpoint.py apply

verify-ui14f44-compact-preset-checkpoint:
	$(PYTHON) scripts/record_ui14f44_compact_preset_checkpoint.py verify

# Compact scene assignment/Perform crosswalk and research checkpoint.
.PHONY: plan-ui14f45-compact-scene-checkpoint test-ui14f45-compact-scene-checkpoint apply-ui14f45-compact-scene-checkpoint verify-ui14f45-compact-scene-checkpoint
plan-ui14f45-compact-scene-checkpoint:
	$(PYTHON) scripts/record_ui14f45_compact_scene_checkpoint.py plan

test-ui14f45-compact-scene-checkpoint:
	$(PYTHON) scripts/record_ui14f45_compact_scene_checkpoint.py test

apply-ui14f45-compact-scene-checkpoint:
	$(PYTHON) scripts/record_ui14f45_compact_scene_checkpoint.py apply

verify-ui14f45-compact-scene-checkpoint:
	$(PYTHON) scripts/record_ui14f45_compact_scene_checkpoint.py verify

# Compact scene-library crosswalk and research checkpoint.
.PHONY: plan-ui14f46-compact-scene-library-checkpoint test-ui14f46-compact-scene-library-checkpoint apply-ui14f46-compact-scene-library-checkpoint verify-ui14f46-compact-scene-library-checkpoint
plan-ui14f46-compact-scene-library-checkpoint:
	$(PYTHON) scripts/record_ui14f46_compact_scene_library_checkpoint.py plan

test-ui14f46-compact-scene-library-checkpoint:
	$(PYTHON) scripts/record_ui14f46_compact_scene_library_checkpoint.py test

apply-ui14f46-compact-scene-library-checkpoint:
	$(PYTHON) scripts/record_ui14f46_compact_scene_library_checkpoint.py apply

verify-ui14f46-compact-scene-library-checkpoint:
	$(PYTHON) scripts/record_ui14f46_compact_scene_library_checkpoint.py verify

# Compact scene Save/Load and overwrite crosswalk/research checkpoint.
.PHONY: plan-ui14f47-compact-scene-save-load-checkpoint test-ui14f47-compact-scene-save-load-checkpoint apply-ui14f47-compact-scene-save-load-checkpoint verify-ui14f47-compact-scene-save-load-checkpoint
plan-ui14f47-compact-scene-save-load-checkpoint:
	$(PYTHON) scripts/record_ui14f47_compact_scene_save_load_checkpoint.py plan

test-ui14f47-compact-scene-save-load-checkpoint:
	$(PYTHON) scripts/record_ui14f47_compact_scene_save_load_checkpoint.py test

apply-ui14f47-compact-scene-save-load-checkpoint:
	$(PYTHON) scripts/record_ui14f47_compact_scene_save_load_checkpoint.py apply

verify-ui14f47-compact-scene-save-load-checkpoint:
	$(PYTHON) scripts/record_ui14f47_compact_scene_save_load_checkpoint.py verify

# Compact local source/output/Play crosswalk and research checkpoint.
.PHONY: plan-ui14f48-local-source-output-play-checkpoint test-ui14f48-local-source-output-play-checkpoint apply-ui14f48-local-source-output-play-checkpoint verify-ui14f48-local-source-output-play-checkpoint
plan-ui14f48-local-source-output-play-checkpoint:
	$(PYTHON) scripts/record_ui14f48_local_source_output_play_checkpoint.py plan

test-ui14f48-local-source-output-play-checkpoint:
	$(PYTHON) scripts/record_ui14f48_local_source_output_play_checkpoint.py test

apply-ui14f48-local-source-output-play-checkpoint:
	$(PYTHON) scripts/record_ui14f48_local_source_output_play_checkpoint.py apply

verify-ui14f48-local-source-output-play-checkpoint:
	$(PYTHON) scripts/record_ui14f48_local_source_output_play_checkpoint.py verify

# Compact effect discovery/category/search and mapped-editor crosswalk/research closeout.
.PHONY: plan-ui14f49-compact-discovery-checkpoint test-ui14f49-compact-discovery-checkpoint apply-ui14f49-compact-discovery-checkpoint verify-ui14f49-compact-discovery-checkpoint
plan-ui14f49-compact-discovery-checkpoint:
	$(PYTHON) scripts/record_ui14f49_compact_discovery_checkpoint.py plan

test-ui14f49-compact-discovery-checkpoint:
	$(PYTHON) scripts/record_ui14f49_compact_discovery_checkpoint.py test

apply-ui14f49-compact-discovery-checkpoint:
	$(PYTHON) scripts/record_ui14f49_compact_discovery_checkpoint.py apply

verify-ui14f49-compact-discovery-checkpoint:
	$(PYTHON) scripts/record_ui14f49_compact_discovery_checkpoint.py verify

# Compact numeric-editor keyboard crosswalk and research closeout.
.PHONY: plan-ui14f50-compact-numeric-checkpoint test-ui14f50-compact-numeric-checkpoint apply-ui14f50-compact-numeric-checkpoint verify-ui14f50-compact-numeric-checkpoint
plan-ui14f50-compact-numeric-checkpoint:
	$(PYTHON) scripts/record_ui14f50_compact_numeric_checkpoint.py plan

test-ui14f50-compact-numeric-checkpoint:
	$(PYTHON) scripts/record_ui14f50_compact_numeric_checkpoint.py test

apply-ui14f50-compact-numeric-checkpoint:
	$(PYTHON) scripts/record_ui14f50_compact_numeric_checkpoint.py apply

verify-ui14f50-compact-numeric-checkpoint:
	$(PYTHON) scripts/record_ui14f50_compact_numeric_checkpoint.py verify

# Compact categorized Add/Replace crosswalk and research closeout.
.PHONY: plan-ui14f51-compact-add-replace-checkpoint test-ui14f51-compact-add-replace-checkpoint apply-ui14f51-compact-add-replace-checkpoint verify-ui14f51-compact-add-replace-checkpoint
plan-ui14f51-compact-add-replace-checkpoint:
	$(PYTHON) scripts/record_ui14f51_compact_add_replace_checkpoint.py plan

test-ui14f51-compact-add-replace-checkpoint:
	$(PYTHON) scripts/record_ui14f51_compact_add_replace_checkpoint.py test

apply-ui14f51-compact-add-replace-checkpoint:
	$(PYTHON) scripts/record_ui14f51_compact_add_replace_checkpoint.py apply

verify-ui14f51-compact-add-replace-checkpoint:
	$(PYTHON) scripts/record_ui14f51_compact_add_replace_checkpoint.py verify

# Compact categorized Add/Keep crosswalk and research closeout.
.PHONY: plan-ui14f52-compact-add-keep-checkpoint test-ui14f52-compact-add-keep-checkpoint apply-ui14f52-compact-add-keep-checkpoint verify-ui14f52-compact-add-keep-checkpoint
plan-ui14f52-compact-add-keep-checkpoint:
	$(PYTHON) scripts/record_ui14f52_compact_add_keep_checkpoint.py plan

test-ui14f52-compact-add-keep-checkpoint:
	$(PYTHON) scripts/record_ui14f52_compact_add_keep_checkpoint.py test

apply-ui14f52-compact-add-keep-checkpoint:
	$(PYTHON) scripts/record_ui14f52_compact_add_keep_checkpoint.py apply

verify-ui14f52-compact-add-keep-checkpoint:
	$(PYTHON) scripts/record_ui14f52_compact_add_keep_checkpoint.py verify

# Compact pointer/touch Add/Keep crosswalk and research closeout.
.PHONY: plan-ui14f53-compact-touch-add-keep-checkpoint test-ui14f53-compact-touch-add-keep-checkpoint apply-ui14f53-compact-touch-add-keep-checkpoint verify-ui14f53-compact-touch-add-keep-checkpoint
plan-ui14f53-compact-touch-add-keep-checkpoint:
	$(PYTHON) scripts/record_ui14f53_compact_touch_add_keep_checkpoint.py plan

test-ui14f53-compact-touch-add-keep-checkpoint:
	$(PYTHON) scripts/record_ui14f53_compact_touch_add_keep_checkpoint.py test

apply-ui14f53-compact-touch-add-keep-checkpoint:
	$(PYTHON) scripts/record_ui14f53_compact_touch_add_keep_checkpoint.py apply

verify-ui14f53-compact-touch-add-keep-checkpoint:
	$(PYTHON) scripts/record_ui14f53_compact_touch_add_keep_checkpoint.py verify

# Compact touch parameter-editing crosswalk and research closeout.
.PHONY: plan-ui14f54-touch-parameter-checkpoint test-ui14f54-touch-parameter-checkpoint apply-ui14f54-touch-parameter-checkpoint verify-ui14f54-touch-parameter-checkpoint
plan-ui14f54-touch-parameter-checkpoint:
	$(PYTHON) scripts/record_ui14f54_touch_parameter_checkpoint.py plan

test-ui14f54-touch-parameter-checkpoint:
	$(PYTHON) scripts/record_ui14f54_touch_parameter_checkpoint.py test

apply-ui14f54-touch-parameter-checkpoint:
	$(PYTHON) scripts/record_ui14f54_touch_parameter_checkpoint.py apply

verify-ui14f54-touch-parameter-checkpoint:
	$(PYTHON) scripts/record_ui14f54_touch_parameter_checkpoint.py verify

# Compact touch bypass/re-enable crosswalk and research closeout.
.PHONY: plan-ui14f55-touch-bypass-checkpoint test-ui14f55-touch-bypass-checkpoint apply-ui14f55-touch-bypass-checkpoint verify-ui14f55-touch-bypass-checkpoint
plan-ui14f55-touch-bypass-checkpoint:
	$(PYTHON) scripts/record_ui14f55_touch_bypass_checkpoint.py plan

test-ui14f55-touch-bypass-checkpoint:
	$(PYTHON) scripts/record_ui14f55_touch_bypass_checkpoint.py test

apply-ui14f55-touch-bypass-checkpoint:
	$(PYTHON) scripts/record_ui14f55_touch_bypass_checkpoint.py apply

verify-ui14f55-touch-bypass-checkpoint:
	$(PYTHON) scripts/record_ui14f55_touch_bypass_checkpoint.py verify

# Compact touch live-rig reorder crosswalk and research closeout.
.PHONY: plan-ui14f56-touch-rig-reorder-checkpoint test-ui14f56-touch-rig-reorder-checkpoint apply-ui14f56-touch-rig-reorder-checkpoint verify-ui14f56-touch-rig-reorder-checkpoint
plan-ui14f56-touch-rig-reorder-checkpoint:
	$(PYTHON) scripts/record_ui14f56_compact_touch_rig_reorder_checkpoint.py plan

test-ui14f56-touch-rig-reorder-checkpoint:
	$(PYTHON) scripts/record_ui14f56_compact_touch_rig_reorder_checkpoint.py test

apply-ui14f56-touch-rig-reorder-checkpoint:
	$(PYTHON) scripts/record_ui14f56_compact_touch_rig_reorder_checkpoint.py apply

verify-ui14f56-touch-rig-reorder-checkpoint:
	$(PYTHON) scripts/record_ui14f56_compact_touch_rig_reorder_checkpoint.py verify

# Compact keyboard live-rig reorder crosswalk and research closeout.
.PHONY: plan-ui14f57-compact-keyboard-rig-reorder-checkpoint test-ui14f57-compact-keyboard-rig-reorder-checkpoint apply-ui14f57-compact-keyboard-rig-reorder-checkpoint verify-ui14f57-compact-keyboard-rig-reorder-checkpoint
plan-ui14f57-compact-keyboard-rig-reorder-checkpoint:
	$(PYTHON) scripts/record_ui14f57_compact_keyboard_rig_reorder_checkpoint.py plan

test-ui14f57-compact-keyboard-rig-reorder-checkpoint:
	$(PYTHON) scripts/record_ui14f57_compact_keyboard_rig_reorder_checkpoint.py test

apply-ui14f57-compact-keyboard-rig-reorder-checkpoint:
	$(PYTHON) scripts/record_ui14f57_compact_keyboard_rig_reorder_checkpoint.py apply

verify-ui14f57-compact-keyboard-rig-reorder-checkpoint:
	$(PYTHON) scripts/record_ui14f57_compact_keyboard_rig_reorder_checkpoint.py verify

# Compact integrated workspace route crosswalk and research closeout.
.PHONY: plan-ui14f58-compact-workspace-route-checkpoint test-ui14f58-compact-workspace-route-checkpoint apply-ui14f58-compact-workspace-route-checkpoint verify-ui14f58-compact-workspace-route-checkpoint
plan-ui14f58-compact-workspace-route-checkpoint:
	$(PYTHON) scripts/record_ui14f58_compact_workspace_route_checkpoint.py plan

test-ui14f58-compact-workspace-route-checkpoint:
	$(PYTHON) scripts/record_ui14f58_compact_workspace_route_checkpoint.py test

apply-ui14f58-compact-workspace-route-checkpoint:
	$(PYTHON) scripts/record_ui14f58_compact_workspace_route_checkpoint.py apply

verify-ui14f58-compact-workspace-route-checkpoint:
	$(PYTHON) scripts/record_ui14f58_compact_workspace_route_checkpoint.py verify

.PHONY: plan-ui14f59-effect-number-contrast-checkpoint test-ui14f59-effect-number-contrast-checkpoint apply-ui14f59-effect-number-contrast-checkpoint verify-ui14f59-effect-number-contrast-checkpoint
plan-ui14f59-effect-number-contrast-checkpoint:
	$(PYTHON) scripts/record_ui14f59_effect_number_contrast_checkpoint.py plan

test-ui14f59-effect-number-contrast-checkpoint:
	$(PYTHON) scripts/record_ui14f59_effect_number_contrast_checkpoint.py test

apply-ui14f59-effect-number-contrast-checkpoint:
	$(PYTHON) scripts/record_ui14f59_effect_number_contrast_checkpoint.py apply

verify-ui14f59-effect-number-contrast-checkpoint:
	$(PYTHON) scripts/record_ui14f59_effect_number_contrast_checkpoint.py verify

.PHONY: plan-ui14f60-source-accessibility-checkpoint test-ui14f60-source-accessibility-checkpoint apply-ui14f60-source-accessibility-checkpoint verify-ui14f60-source-accessibility-checkpoint
plan-ui14f60-source-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f60_source_accessibility_checkpoint.py plan

test-ui14f60-source-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f60_source_accessibility_checkpoint.py test

apply-ui14f60-source-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f60_source_accessibility_checkpoint.py apply

verify-ui14f60-source-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f60_source_accessibility_checkpoint.py verify

.PHONY: plan-ui14f61-source-controls-accessibility-checkpoint test-ui14f61-source-controls-accessibility-checkpoint apply-ui14f61-source-controls-accessibility-checkpoint verify-ui14f61-source-controls-accessibility-checkpoint
plan-ui14f61-source-controls-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f61_source_controls_accessibility_checkpoint.py plan

test-ui14f61-source-controls-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f61_source_controls_accessibility_checkpoint.py test

apply-ui14f61-source-controls-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f61_source_controls_accessibility_checkpoint.py apply

verify-ui14f61-source-controls-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f61_source_controls_accessibility_checkpoint.py verify

.PHONY: plan-ui14f62-tablet-scene-library-checkpoint test-ui14f62-tablet-scene-library-checkpoint apply-ui14f62-tablet-scene-library-checkpoint verify-ui14f62-tablet-scene-library-checkpoint
plan-ui14f62-tablet-scene-library-checkpoint:
	$(PYTHON) scripts/record_ui14f62_tablet_scene_library_checkpoint.py plan

test-ui14f62-tablet-scene-library-checkpoint:
	$(PYTHON) scripts/record_ui14f62_tablet_scene_library_checkpoint.py test

apply-ui14f62-tablet-scene-library-checkpoint:
	$(PYTHON) scripts/record_ui14f62_tablet_scene_library_checkpoint.py apply

verify-ui14f62-tablet-scene-library-checkpoint:
	$(PYTHON) scripts/record_ui14f62_tablet_scene_library_checkpoint.py verify

.PHONY: plan-ui14f63-tablet-scene-save-load-checkpoint test-ui14f63-tablet-scene-save-load-checkpoint apply-ui14f63-tablet-scene-save-load-checkpoint verify-ui14f63-tablet-scene-save-load-checkpoint
plan-ui14f63-tablet-scene-save-load-checkpoint:
	$(PYTHON) scripts/record_ui14f63_tablet_scene_save_load_checkpoint.py plan

test-ui14f63-tablet-scene-save-load-checkpoint:
	$(PYTHON) scripts/record_ui14f63_tablet_scene_save_load_checkpoint.py test

apply-ui14f63-tablet-scene-save-load-checkpoint:
	$(PYTHON) scripts/record_ui14f63_tablet_scene_save_load_checkpoint.py apply

verify-ui14f63-tablet-scene-save-load-checkpoint:
	$(PYTHON) scripts/record_ui14f63_tablet_scene_save_load_checkpoint.py verify

# Tablet-width preset draft recovery crosswalk and research checkpoint.
.PHONY: plan-ui14f64-tablet-preset-recovery-checkpoint test-ui14f64-tablet-preset-recovery-checkpoint apply-ui14f64-tablet-preset-recovery-checkpoint verify-ui14f64-tablet-preset-recovery-checkpoint
plan-ui14f64-tablet-preset-recovery-checkpoint:
	$(PYTHON) scripts/record_ui14f64_tablet_preset_recovery_checkpoint.py plan

test-ui14f64-tablet-preset-recovery-checkpoint:
	$(PYTHON) scripts/record_ui14f64_tablet_preset_recovery_checkpoint.py test

apply-ui14f64-tablet-preset-recovery-checkpoint:
	$(PYTHON) scripts/record_ui14f64_tablet_preset_recovery_checkpoint.py apply

verify-ui14f64-tablet-preset-recovery-checkpoint:
	$(PYTHON) scripts/record_ui14f64_tablet_preset_recovery_checkpoint.py verify

# Tablet-width saved-preset review/Apply crosswalk and research checkpoint.
.PHONY: plan-ui14f65-tablet-preset-open-checkpoint test-ui14f65-tablet-preset-open-checkpoint apply-ui14f65-tablet-preset-open-checkpoint verify-ui14f65-tablet-preset-open-checkpoint
plan-ui14f65-tablet-preset-open-checkpoint:
	$(PYTHON) scripts/record_ui14f65_tablet_preset_open_checkpoint.py plan

test-ui14f65-tablet-preset-open-checkpoint:
	$(PYTHON) scripts/record_ui14f65_tablet_preset_open_checkpoint.py test

apply-ui14f65-tablet-preset-open-checkpoint:
	$(PYTHON) scripts/record_ui14f65_tablet_preset_open_checkpoint.py apply

verify-ui14f65-tablet-preset-open-checkpoint:
	$(PYTHON) scripts/record_ui14f65_tablet_preset_open_checkpoint.py verify

# Tablet-width categorized Add/Replace crosswalk and research checkpoint.
.PHONY: plan-ui14f66-tablet-add-replace-checkpoint test-ui14f66-tablet-add-replace-checkpoint apply-ui14f66-tablet-add-replace-checkpoint verify-ui14f66-tablet-add-replace-checkpoint
plan-ui14f66-tablet-add-replace-checkpoint:
	$(PYTHON) scripts/record_ui14f66_tablet_add_replace_checkpoint.py plan

test-ui14f66-tablet-add-replace-checkpoint:
	$(PYTHON) scripts/record_ui14f66_tablet_add_replace_checkpoint.py test

apply-ui14f66-tablet-add-replace-checkpoint:
	$(PYTHON) scripts/record_ui14f66_tablet_add_replace_checkpoint.py apply

verify-ui14f66-tablet-add-replace-checkpoint:
	$(PYTHON) scripts/record_ui14f66_tablet_add_replace_checkpoint.py verify

# Tablet-width categorized Add/Keep crosswalk and research checkpoint.
.PHONY: plan-ui14f67-tablet-add-keep-checkpoint test-ui14f67-tablet-add-keep-checkpoint apply-ui14f67-tablet-add-keep-checkpoint verify-ui14f67-tablet-add-keep-checkpoint
plan-ui14f67-tablet-add-keep-checkpoint:
	$(PYTHON) scripts/record_ui14f67_tablet_add_keep_checkpoint.py plan

test-ui14f67-tablet-add-keep-checkpoint:
	$(PYTHON) scripts/record_ui14f67_tablet_add_keep_checkpoint.py test

apply-ui14f67-tablet-add-keep-checkpoint:
	$(PYTHON) scripts/record_ui14f67_tablet_add_keep_checkpoint.py apply

verify-ui14f67-tablet-add-keep-checkpoint:
	$(PYTHON) scripts/record_ui14f67_tablet_add_keep_checkpoint.py verify

.PHONY: plan-ui14f68-tablet-practice-loop-checkpoint test-ui14f68-tablet-practice-loop-checkpoint apply-ui14f68-tablet-practice-loop-checkpoint verify-ui14f68-tablet-practice-loop-checkpoint
plan-ui14f68-tablet-practice-loop-checkpoint:
	$(PYTHON) scripts/record_ui14f68_tablet_practice_loop_checkpoint.py plan

test-ui14f68-tablet-practice-loop-checkpoint:
	$(PYTHON) scripts/record_ui14f68_tablet_practice_loop_checkpoint.py test

apply-ui14f68-tablet-practice-loop-checkpoint:
	$(PYTHON) scripts/record_ui14f68_tablet_practice_loop_checkpoint.py apply

verify-ui14f68-tablet-practice-loop-checkpoint:
	$(PYTHON) scripts/record_ui14f68_tablet_practice_loop_checkpoint.py verify

.PHONY: plan-ui14f69-tablet-deformer-checkpoint test-ui14f69-tablet-deformer-checkpoint apply-ui14f69-tablet-deformer-checkpoint verify-ui14f69-tablet-deformer-checkpoint
plan-ui14f69-tablet-deformer-checkpoint:
	$(PYTHON) scripts/record_ui14f69_tablet_deformer_checkpoint.py plan

test-ui14f69-tablet-deformer-checkpoint:
	$(PYTHON) scripts/record_ui14f69_tablet_deformer_checkpoint.py test

apply-ui14f69-tablet-deformer-checkpoint:
	$(PYTHON) scripts/record_ui14f69_tablet_deformer_checkpoint.py apply

verify-ui14f69-tablet-deformer-checkpoint:
	$(PYTHON) scripts/record_ui14f69_tablet_deformer_checkpoint.py verify

.PHONY: plan-ui14f70-tablet-deformer-clear-checkpoint test-ui14f70-tablet-deformer-clear-checkpoint apply-ui14f70-tablet-deformer-clear-checkpoint verify-ui14f70-tablet-deformer-clear-checkpoint
plan-ui14f70-tablet-deformer-clear-checkpoint:
	$(PYTHON) scripts/record_ui14f70_tablet_deformer_clear_checkpoint.py plan

test-ui14f70-tablet-deformer-clear-checkpoint:
	$(PYTHON) scripts/record_ui14f70_tablet_deformer_clear_checkpoint.py test

apply-ui14f70-tablet-deformer-clear-checkpoint:
	$(PYTHON) scripts/record_ui14f70_tablet_deformer_clear_checkpoint.py apply

verify-ui14f70-tablet-deformer-clear-checkpoint:
	$(PYTHON) scripts/record_ui14f70_tablet_deformer_clear_checkpoint.py verify

.PHONY: plan-ui14f71-mobile-deformer-checkpoint test-ui14f71-mobile-deformer-checkpoint apply-ui14f71-mobile-deformer-checkpoint verify-ui14f71-mobile-deformer-checkpoint
plan-ui14f71-mobile-deformer-checkpoint:
	$(PYTHON) scripts/record_ui14f71_mobile_deformer_checkpoint.py plan

test-ui14f71-mobile-deformer-checkpoint:
	$(PYTHON) scripts/record_ui14f71_mobile_deformer_checkpoint.py test

apply-ui14f71-mobile-deformer-checkpoint:
	$(PYTHON) scripts/record_ui14f71_mobile_deformer_checkpoint.py apply

verify-ui14f71-mobile-deformer-checkpoint:
	$(PYTHON) scripts/record_ui14f71_mobile_deformer_checkpoint.py verify

.PHONY: plan-ui14f72-mobile-deformer-details-checkpoint test-ui14f72-mobile-deformer-details-checkpoint apply-ui14f72-mobile-deformer-details-checkpoint verify-ui14f72-mobile-deformer-details-checkpoint
plan-ui14f72-mobile-deformer-details-checkpoint:
	$(PYTHON) scripts/record_ui14f72_mobile_deformer_details_checkpoint.py plan

test-ui14f72-mobile-deformer-details-checkpoint:
	$(PYTHON) scripts/record_ui14f72_mobile_deformer_details_checkpoint.py test

apply-ui14f72-mobile-deformer-details-checkpoint:
	$(PYTHON) scripts/record_ui14f72_mobile_deformer_details_checkpoint.py apply

verify-ui14f72-mobile-deformer-details-checkpoint:
	$(PYTHON) scripts/record_ui14f72_mobile_deformer_details_checkpoint.py verify

.PHONY: plan-ui14f73-deformer-unavailable-checkpoint test-ui14f73-deformer-unavailable-checkpoint apply-ui14f73-deformer-unavailable-checkpoint verify-ui14f73-deformer-unavailable-checkpoint
plan-ui14f73-deformer-unavailable-checkpoint:
	$(PYTHON) scripts/record_ui14f73_deformer_unavailable_checkpoint.py plan

test-ui14f73-deformer-unavailable-checkpoint:
	$(PYTHON) scripts/record_ui14f73_deformer_unavailable_checkpoint.py test

apply-ui14f73-deformer-unavailable-checkpoint:
	$(PYTHON) scripts/record_ui14f73_deformer_unavailable_checkpoint.py apply

verify-ui14f73-deformer-unavailable-checkpoint:
	$(PYTHON) scripts/record_ui14f73_deformer_unavailable_checkpoint.py verify

.PHONY: plan-ui14f74-deformer-retry-checkpoint test-ui14f74-deformer-retry-checkpoint apply-ui14f74-deformer-retry-checkpoint verify-ui14f74-deformer-retry-checkpoint
plan-ui14f74-deformer-retry-checkpoint:
	$(PYTHON) scripts/record_ui14f74_deformer_retry_checkpoint.py plan

test-ui14f74-deformer-retry-checkpoint:
	$(PYTHON) scripts/record_ui14f74_deformer_retry_checkpoint.py test

apply-ui14f74-deformer-retry-checkpoint:
	$(PYTHON) scripts/record_ui14f74_deformer_retry_checkpoint.py apply

verify-ui14f74-deformer-retry-checkpoint:
	$(PYTHON) scripts/record_ui14f74_deformer_retry_checkpoint.py verify

.PHONY: plan-ui14f75-deformer-recovery-checkpoint test-ui14f75-deformer-recovery-checkpoint apply-ui14f75-deformer-recovery-checkpoint verify-ui14f75-deformer-recovery-checkpoint
plan-ui14f75-deformer-recovery-checkpoint:
	$(PYTHON) scripts/record_ui14f75_deformer_recovery_checkpoint.py plan

test-ui14f75-deformer-recovery-checkpoint:
	$(PYTHON) scripts/record_ui14f75_deformer_recovery_checkpoint.py test

apply-ui14f75-deformer-recovery-checkpoint:
	$(PYTHON) scripts/record_ui14f75_deformer_recovery_checkpoint.py apply

verify-ui14f75-deformer-recovery-checkpoint:
	$(PYTHON) scripts/record_ui14f75_deformer_recovery_checkpoint.py verify

.PHONY: plan-ui14f76-monosynth-keyboard-checkpoint test-ui14f76-monosynth-keyboard-checkpoint apply-ui14f76-monosynth-keyboard-checkpoint verify-ui14f76-monosynth-keyboard-checkpoint
plan-ui14f76-monosynth-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f76_monosynth_keyboard_checkpoint.py plan

test-ui14f76-monosynth-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f76_monosynth_keyboard_checkpoint.py test

apply-ui14f76-monosynth-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f76_monosynth_keyboard_checkpoint.py apply

verify-ui14f76-monosynth-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f76_monosynth_keyboard_checkpoint.py verify

.PHONY: plan-ui14f77-monosynth-page-checkpoint test-ui14f77-monosynth-page-checkpoint apply-ui14f77-monosynth-page-checkpoint verify-ui14f77-monosynth-page-checkpoint
plan-ui14f77-monosynth-page-checkpoint:
	$(PYTHON) scripts/record_ui14f77_monosynth_page_keyboard_checkpoint.py plan

test-ui14f77-monosynth-page-checkpoint:
	$(PYTHON) scripts/record_ui14f77_monosynth_page_keyboard_checkpoint.py test

apply-ui14f77-monosynth-page-checkpoint:
	$(PYTHON) scripts/record_ui14f77_monosynth_page_keyboard_checkpoint.py apply

verify-ui14f77-monosynth-page-checkpoint:
	$(PYTHON) scripts/record_ui14f77_monosynth_page_keyboard_checkpoint.py verify

.PHONY: plan-ui14f78-monosynth-arp-checkpoint test-ui14f78-monosynth-arp-checkpoint apply-ui14f78-monosynth-arp-checkpoint verify-ui14f78-monosynth-arp-checkpoint
plan-ui14f78-monosynth-arp-checkpoint:
	$(PYTHON) scripts/record_ui14f78_monosynth_arp_keyboard_checkpoint.py plan

test-ui14f78-monosynth-arp-checkpoint:
	$(PYTHON) scripts/record_ui14f78_monosynth_arp_keyboard_checkpoint.py test

apply-ui14f78-monosynth-arp-checkpoint:
	$(PYTHON) scripts/record_ui14f78_monosynth_arp_keyboard_checkpoint.py apply

verify-ui14f78-monosynth-arp-checkpoint:
	$(PYTHON) scripts/record_ui14f78_monosynth_arp_keyboard_checkpoint.py verify

.PHONY: plan-ui14f79-monosynth-steps-checkpoint test-ui14f79-monosynth-steps-checkpoint apply-ui14f79-monosynth-steps-checkpoint verify-ui14f79-monosynth-steps-checkpoint
plan-ui14f79-monosynth-steps-checkpoint:
	$(PYTHON) scripts/record_ui14f79_monosynth_steps_keyboard_checkpoint.py plan

test-ui14f79-monosynth-steps-checkpoint:
	$(PYTHON) scripts/record_ui14f79_monosynth_steps_keyboard_checkpoint.py test

apply-ui14f79-monosynth-steps-checkpoint:
	$(PYTHON) scripts/record_ui14f79_monosynth_steps_keyboard_checkpoint.py apply

verify-ui14f79-monosynth-steps-checkpoint:
	$(PYTHON) scripts/record_ui14f79_monosynth_steps_keyboard_checkpoint.py verify

.PHONY: plan-ui14f80-monosynth-step-controls-checkpoint test-ui14f80-monosynth-step-controls-checkpoint apply-ui14f80-monosynth-step-controls-checkpoint verify-ui14f80-monosynth-step-controls-checkpoint
plan-ui14f80-monosynth-step-controls-checkpoint:
	$(PYTHON) scripts/record_ui14f80_monosynth_step_controls_checkpoint.py plan

test-ui14f80-monosynth-step-controls-checkpoint:
	$(PYTHON) scripts/record_ui14f80_monosynth_step_controls_checkpoint.py test

apply-ui14f80-monosynth-step-controls-checkpoint:
	$(PYTHON) scripts/record_ui14f80_monosynth_step_controls_checkpoint.py apply

verify-ui14f80-monosynth-step-controls-checkpoint:
	$(PYTHON) scripts/record_ui14f80_monosynth_step_controls_checkpoint.py verify

.PHONY: plan-ui14f81-monosynth-upper-step-banks-checkpoint test-ui14f81-monosynth-upper-step-banks-checkpoint apply-ui14f81-monosynth-upper-step-banks-checkpoint verify-ui14f81-monosynth-upper-step-banks-checkpoint
plan-ui14f81-monosynth-upper-step-banks-checkpoint:
	$(PYTHON) scripts/record_ui14f81_monosynth_upper_step_banks_checkpoint.py plan

test-ui14f81-monosynth-upper-step-banks-checkpoint:
	$(PYTHON) scripts/record_ui14f81_monosynth_upper_step_banks_checkpoint.py test

apply-ui14f81-monosynth-upper-step-banks-checkpoint:
	$(PYTHON) scripts/record_ui14f81_monosynth_upper_step_banks_checkpoint.py apply

verify-ui14f81-monosynth-upper-step-banks-checkpoint:
	$(PYTHON) scripts/record_ui14f81_monosynth_upper_step_banks_checkpoint.py verify

.PHONY: plan-ui14f82-monosynth-bank-persistence-checkpoint test-ui14f82-monosynth-bank-persistence-checkpoint apply-ui14f82-monosynth-bank-persistence-checkpoint verify-ui14f82-monosynth-bank-persistence-checkpoint
plan-ui14f82-monosynth-bank-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14f82_monosynth_bank_persistence_checkpoint.py plan

test-ui14f82-monosynth-bank-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14f82_monosynth_bank_persistence_checkpoint.py test

apply-ui14f82-monosynth-bank-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14f82_monosynth_bank_persistence_checkpoint.py apply

verify-ui14f82-monosynth-bank-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14f82_monosynth_bank_persistence_checkpoint.py verify

.PHONY: plan-ui14f83-monosynth-step-count-checkpoint test-ui14f83-monosynth-step-count-checkpoint apply-ui14f83-monosynth-step-count-checkpoint verify-ui14f83-monosynth-step-count-checkpoint
plan-ui14f83-monosynth-step-count-checkpoint:
	$(PYTHON) scripts/record_ui14f83_monosynth_step_count_checkpoint.py plan

test-ui14f83-monosynth-step-count-checkpoint:
	$(PYTHON) scripts/record_ui14f83_monosynth_step_count_checkpoint.py test

apply-ui14f83-monosynth-step-count-checkpoint:
	$(PYTHON) scripts/record_ui14f83_monosynth_step_count_checkpoint.py apply

verify-ui14f83-monosynth-step-count-checkpoint:
	$(PYTHON) scripts/record_ui14f83_monosynth_step_count_checkpoint.py verify

.PHONY: plan-ui14f84-monosynth-exact-value-checkpoint test-ui14f84-monosynth-exact-value-checkpoint apply-ui14f84-monosynth-exact-value-checkpoint verify-ui14f84-monosynth-exact-value-checkpoint
plan-ui14f84-monosynth-exact-value-checkpoint:
	$(PYTHON) scripts/record_ui14f84_monosynth_exact_value_checkpoint.py plan

test-ui14f84-monosynth-exact-value-checkpoint:
	$(PYTHON) scripts/record_ui14f84_monosynth_exact_value_checkpoint.py test

apply-ui14f84-monosynth-exact-value-checkpoint:
	$(PYTHON) scripts/record_ui14f84_monosynth_exact_value_checkpoint.py apply

verify-ui14f84-monosynth-exact-value-checkpoint:
	$(PYTHON) scripts/record_ui14f84_monosynth_exact_value_checkpoint.py verify

.PHONY: plan-ui14f85-monosynth-step-boundary-checkpoint test-ui14f85-monosynth-step-boundary-checkpoint apply-ui14f85-monosynth-step-boundary-checkpoint verify-ui14f85-monosynth-step-boundary-checkpoint
plan-ui14f85-monosynth-step-boundary-checkpoint:
	$(PYTHON) scripts/record_ui14f85_monosynth_step_boundary_checkpoint.py plan

test-ui14f85-monosynth-step-boundary-checkpoint:
	$(PYTHON) scripts/record_ui14f85_monosynth_step_boundary_checkpoint.py test

apply-ui14f85-monosynth-step-boundary-checkpoint:
	$(PYTHON) scripts/record_ui14f85_monosynth_step_boundary_checkpoint.py apply

verify-ui14f85-monosynth-step-boundary-checkpoint:
	$(PYTHON) scripts/record_ui14f85_monosynth_step_boundary_checkpoint.py verify

.PHONY: plan-ui14f86-monosynth-arp-timing-checkpoint test-ui14f86-monosynth-arp-timing-checkpoint apply-ui14f86-monosynth-arp-timing-checkpoint verify-ui14f86-monosynth-arp-timing-checkpoint
plan-ui14f86-monosynth-arp-timing-checkpoint:
	$(PYTHON) scripts/record_ui14f86_monosynth_arp_timing_checkpoint.py plan

test-ui14f86-monosynth-arp-timing-checkpoint:
	$(PYTHON) scripts/record_ui14f86_monosynth_arp_timing_checkpoint.py test

apply-ui14f86-monosynth-arp-timing-checkpoint:
	$(PYTHON) scripts/record_ui14f86_monosynth_arp_timing_checkpoint.py apply

verify-ui14f86-monosynth-arp-timing-checkpoint:
	$(PYTHON) scripts/record_ui14f86_monosynth_arp_timing_checkpoint.py verify

.PHONY: plan-ui14f87-monosynth-arp-division-checkpoint test-ui14f87-monosynth-arp-division-checkpoint apply-ui14f87-monosynth-arp-division-checkpoint verify-ui14f87-monosynth-arp-division-checkpoint
plan-ui14f87-monosynth-arp-division-checkpoint:
	$(PYTHON) scripts/record_ui14f87_monosynth_arp_division_checkpoint.py plan

test-ui14f87-monosynth-arp-division-checkpoint:
	$(PYTHON) scripts/record_ui14f87_monosynth_arp_division_checkpoint.py test

apply-ui14f87-monosynth-arp-division-checkpoint:
	$(PYTHON) scripts/record_ui14f87_monosynth_arp_division_checkpoint.py apply

verify-ui14f87-monosynth-arp-division-checkpoint:
	$(PYTHON) scripts/record_ui14f87_monosynth_arp_division_checkpoint.py verify

.PHONY: plan-ui14f88-monosynth-arp-free-division-checkpoint test-ui14f88-monosynth-arp-free-division-checkpoint apply-ui14f88-monosynth-arp-free-division-checkpoint verify-ui14f88-monosynth-arp-free-division-checkpoint
plan-ui14f88-monosynth-arp-free-division-checkpoint:
	$(PYTHON) scripts/record_ui14f88_monosynth_arp_free_division_checkpoint.py plan

test-ui14f88-monosynth-arp-free-division-checkpoint:
	$(PYTHON) scripts/record_ui14f88_monosynth_arp_free_division_checkpoint.py test

apply-ui14f88-monosynth-arp-free-division-checkpoint:
	$(PYTHON) scripts/record_ui14f88_monosynth_arp_free_division_checkpoint.py apply

verify-ui14f88-monosynth-arp-free-division-checkpoint:
	$(PYTHON) scripts/record_ui14f88_monosynth_arp_free_division_checkpoint.py verify

.PHONY: plan-ui14f89-monosynth-arp-synced-return-checkpoint test-ui14f89-monosynth-arp-synced-return-checkpoint apply-ui14f89-monosynth-arp-synced-return-checkpoint verify-ui14f89-monosynth-arp-synced-return-checkpoint
plan-ui14f89-monosynth-arp-synced-return-checkpoint:
	$(PYTHON) scripts/record_ui14f89_monosynth_arp_synced_return_checkpoint.py plan

test-ui14f89-monosynth-arp-synced-return-checkpoint:
	$(PYTHON) scripts/record_ui14f89_monosynth_arp_synced_return_checkpoint.py test

apply-ui14f89-monosynth-arp-synced-return-checkpoint:
	$(PYTHON) scripts/record_ui14f89_monosynth_arp_synced_return_checkpoint.py apply

verify-ui14f89-monosynth-arp-synced-return-checkpoint:
	$(PYTHON) scripts/record_ui14f89_monosynth_arp_synced_return_checkpoint.py verify

.PHONY: plan-ui14f90-monosynth-arp-enable-checkpoint test-ui14f90-monosynth-arp-enable-checkpoint apply-ui14f90-monosynth-arp-enable-checkpoint verify-ui14f90-monosynth-arp-enable-checkpoint
plan-ui14f90-monosynth-arp-enable-checkpoint:
	$(PYTHON) scripts/record_ui14f90_monosynth_arp_enable_checkpoint.py plan

test-ui14f90-monosynth-arp-enable-checkpoint:
	$(PYTHON) scripts/record_ui14f90_monosynth_arp_enable_checkpoint.py test

apply-ui14f90-monosynth-arp-enable-checkpoint:
	$(PYTHON) scripts/record_ui14f90_monosynth_arp_enable_checkpoint.py apply

verify-ui14f90-monosynth-arp-enable-checkpoint:
	$(PYTHON) scripts/record_ui14f90_monosynth_arp_enable_checkpoint.py verify

.PHONY: plan-ui14f91-monosynth-arp-release-checkpoint test-ui14f91-monosynth-arp-release-checkpoint apply-ui14f91-monosynth-arp-release-checkpoint verify-ui14f91-monosynth-arp-release-checkpoint
plan-ui14f91-monosynth-arp-release-checkpoint:
	$(PYTHON) scripts/record_ui14f91_monosynth_arp_release_checkpoint.py plan

test-ui14f91-monosynth-arp-release-checkpoint:
	$(PYTHON) scripts/record_ui14f91_monosynth_arp_release_checkpoint.py test

apply-ui14f91-monosynth-arp-release-checkpoint:
	$(PYTHON) scripts/record_ui14f91_monosynth_arp_release_checkpoint.py apply

verify-ui14f91-monosynth-arp-release-checkpoint:
	$(PYTHON) scripts/record_ui14f91_monosynth_arp_release_checkpoint.py verify

.PHONY: plan-ui14f92-monosynth-arp-accessibility-checkpoint test-ui14f92-monosynth-arp-accessibility-checkpoint apply-ui14f92-monosynth-arp-accessibility-checkpoint verify-ui14f92-monosynth-arp-accessibility-checkpoint
plan-ui14f92-monosynth-arp-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f92_monosynth_arp_accessibility_checkpoint.py plan

test-ui14f92-monosynth-arp-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f92_monosynth_arp_accessibility_checkpoint.py test

apply-ui14f92-monosynth-arp-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f92_monosynth_arp_accessibility_checkpoint.py apply

verify-ui14f92-monosynth-arp-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f92_monosynth_arp_accessibility_checkpoint.py verify

.PHONY: plan-ui14f93-monosynth-arp-free-accessibility-checkpoint test-ui14f93-monosynth-arp-free-accessibility-checkpoint apply-ui14f93-monosynth-arp-free-accessibility-checkpoint verify-ui14f93-monosynth-arp-free-accessibility-checkpoint
plan-ui14f93-monosynth-arp-free-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f93_monosynth_arp_free_accessibility_checkpoint.py plan

test-ui14f93-monosynth-arp-free-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f93_monosynth_arp_free_accessibility_checkpoint.py test

apply-ui14f93-monosynth-arp-free-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f93_monosynth_arp_free_accessibility_checkpoint.py apply

verify-ui14f93-monosynth-arp-free-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f93_monosynth_arp_free_accessibility_checkpoint.py verify

.PHONY: plan-ui14f94-monosynth-bank-accessibility-checkpoint test-ui14f94-monosynth-bank-accessibility-checkpoint apply-ui14f94-monosynth-bank-accessibility-checkpoint verify-ui14f94-monosynth-bank-accessibility-checkpoint
plan-ui14f94-monosynth-bank-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f94_monosynth_bank_accessibility_checkpoint.py plan

test-ui14f94-monosynth-bank-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f94_monosynth_bank_accessibility_checkpoint.py test

apply-ui14f94-monosynth-bank-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f94_monosynth_bank_accessibility_checkpoint.py apply

verify-ui14f94-monosynth-bank-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f94_monosynth_bank_accessibility_checkpoint.py verify

.PHONY: plan-ui14f95-perform-accessibility-checkpoint test-ui14f95-perform-accessibility-checkpoint apply-ui14f95-perform-accessibility-checkpoint verify-ui14f95-perform-accessibility-checkpoint
plan-ui14f95-perform-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f95_perform_accessibility_checkpoint.py plan

test-ui14f95-perform-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f95_perform_accessibility_checkpoint.py test

apply-ui14f95-perform-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f95_perform_accessibility_checkpoint.py apply

verify-ui14f95-perform-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f95_perform_accessibility_checkpoint.py verify

.PHONY: plan-ui14f96-monosynth-page-accessibility-checkpoint test-ui14f96-monosynth-page-accessibility-checkpoint apply-ui14f96-monosynth-page-accessibility-checkpoint verify-ui14f96-monosynth-page-accessibility-checkpoint
plan-ui14f96-monosynth-page-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f96_monosynth_page_accessibility_checkpoint.py plan

test-ui14f96-monosynth-page-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f96_monosynth_page_accessibility_checkpoint.py test

apply-ui14f96-monosynth-page-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f96_monosynth_page_accessibility_checkpoint.py apply

verify-ui14f96-monosynth-page-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f96_monosynth_page_accessibility_checkpoint.py verify

.PHONY: plan-ui14f97-preset-export-compact-checkpoint test-ui14f97-preset-export-compact-checkpoint apply-ui14f97-preset-export-compact-checkpoint verify-ui14f97-preset-export-compact-checkpoint
plan-ui14f97-preset-export-compact-checkpoint:
	$(PYTHON) scripts/record_ui14f97_preset_export_compact_checkpoint.py plan

test-ui14f97-preset-export-compact-checkpoint:
	$(PYTHON) scripts/record_ui14f97_preset_export_compact_checkpoint.py test

apply-ui14f97-preset-export-compact-checkpoint:
	$(PYTHON) scripts/record_ui14f97_preset_export_compact_checkpoint.py apply

verify-ui14f97-preset-export-compact-checkpoint:
	$(PYTHON) scripts/record_ui14f97_preset_export_compact_checkpoint.py verify

.PHONY: plan-ui14f98-preset-import-compact-checkpoint test-ui14f98-preset-import-compact-checkpoint apply-ui14f98-preset-import-compact-checkpoint verify-ui14f98-preset-import-compact-checkpoint
plan-ui14f98-preset-import-compact-checkpoint:
	$(PYTHON) scripts/record_ui14f98_preset_import_compact_checkpoint.py plan

test-ui14f98-preset-import-compact-checkpoint:
	$(PYTHON) scripts/record_ui14f98_preset_import_compact_checkpoint.py test

apply-ui14f98-preset-import-compact-checkpoint:
	$(PYTHON) scripts/record_ui14f98_preset_import_compact_checkpoint.py apply

verify-ui14f98-preset-import-compact-checkpoint:
	$(PYTHON) scripts/record_ui14f98_preset_import_compact_checkpoint.py verify

.PHONY: plan-ui14f99-f100-compact-preset-checkpoint test-ui14f99-f100-compact-preset-checkpoint apply-ui14f99-f100-compact-preset-checkpoint verify-ui14f99-f100-compact-preset-checkpoint
plan-ui14f99-f100-compact-preset-checkpoint:
	$(PYTHON) scripts/record_ui14f99_f100_compact_preset_checkpoint.py plan

test-ui14f99-f100-compact-preset-checkpoint:
	$(PYTHON) scripts/record_ui14f99_f100_compact_preset_checkpoint.py test

apply-ui14f99-f100-compact-preset-checkpoint:
	$(PYTHON) scripts/record_ui14f99_f100_compact_preset_checkpoint.py apply

verify-ui14f99-f100-compact-preset-checkpoint:
	$(PYTHON) scripts/record_ui14f99_f100_compact_preset_checkpoint.py verify

# Guarded closeout for the compact saved-preset browser accessibility review.
.PHONY: plan-ui14f101-preset-accessibility-checkpoint test-ui14f101-preset-accessibility-checkpoint apply-ui14f101-preset-accessibility-checkpoint verify-ui14f101-preset-accessibility-checkpoint
plan-ui14f101-preset-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f101_preset_accessibility_checkpoint.py plan

test-ui14f101-preset-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f101_preset_accessibility_checkpoint.py test

apply-ui14f101-preset-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f101_preset_accessibility_checkpoint.py apply

verify-ui14f101-preset-accessibility-checkpoint:
	$(PYTHON) scripts/record_ui14f101_preset_accessibility_checkpoint.py verify

# Guarded closeout for the compact A/B phrase-practice browser review.
.PHONY: plan-ui14f102-compact-practice-loop-checkpoint test-ui14f102-compact-practice-loop-checkpoint apply-ui14f102-compact-practice-loop-checkpoint verify-ui14f102-compact-practice-loop-checkpoint
plan-ui14f102-compact-practice-loop-checkpoint:
	$(PYTHON) scripts/record_ui14f102_compact_practice_loop_checkpoint.py plan

test-ui14f102-compact-practice-loop-checkpoint:
	$(PYTHON) scripts/record_ui14f102_compact_practice_loop_checkpoint.py test

apply-ui14f102-compact-practice-loop-checkpoint:
	$(PYTHON) scripts/record_ui14f102_compact_practice_loop_checkpoint.py apply

verify-ui14f102-compact-practice-loop-checkpoint:
	$(PYTHON) scripts/record_ui14f102_compact_practice_loop_checkpoint.py verify

# Guarded closeout for the compact DeFormer stem-selection browser review.
.PHONY: plan-ui14f103-compact-deformer-checkpoint test-ui14f103-compact-deformer-checkpoint apply-ui14f103-compact-deformer-checkpoint verify-ui14f103-compact-deformer-checkpoint
plan-ui14f103-compact-deformer-checkpoint:
	$(PYTHON) scripts/record_ui14f103_compact_deformer_checkpoint.py plan

test-ui14f103-compact-deformer-checkpoint:
	$(PYTHON) scripts/record_ui14f103_compact_deformer_checkpoint.py test

apply-ui14f103-compact-deformer-checkpoint:
	$(PYTHON) scripts/record_ui14f103_compact_deformer_checkpoint.py apply

verify-ui14f103-compact-deformer-checkpoint:
	$(PYTHON) scripts/record_ui14f103_compact_deformer_checkpoint.py verify

# Guarded closeout for the compact DeFormer unavailable/retry browser review.
plan-ui14f104-compact-deformer-recovery-checkpoint:
	$(PYTHON) scripts/record_ui14f104_compact_deformer_recovery_checkpoint.py plan

test-ui14f104-compact-deformer-recovery-checkpoint:
	$(PYTHON) scripts/record_ui14f104_compact_deformer_recovery_checkpoint.py test

apply-ui14f104-compact-deformer-recovery-checkpoint:
	$(PYTHON) scripts/record_ui14f104_compact_deformer_recovery_checkpoint.py apply

verify-ui14f104-compact-deformer-recovery-checkpoint:
	$(PYTHON) scripts/record_ui14f104_compact_deformer_recovery_checkpoint.py verify

# Guarded closeout for browser/WASM evidence across the flagship flow crosswalk.
plan-ui14f105-crosswalk-closeout-checkpoint:
	$(PYTHON) scripts/record_ui14f105_crosswalk_closeout_checkpoint.py plan

test-ui14f105-crosswalk-closeout-checkpoint:
	$(PYTHON) scripts/record_ui14f105_crosswalk_closeout_checkpoint.py test

apply-ui14f105-crosswalk-closeout-checkpoint:
	$(PYTHON) scripts/record_ui14f105_crosswalk_closeout_checkpoint.py apply

verify-ui14f105-crosswalk-closeout-checkpoint:
	$(PYTHON) scripts/record_ui14f105_crosswalk_closeout_checkpoint.py verify

.PHONY: plan-ui14f106-noise-gate-keyboard-checkpoint test-ui14f106-noise-gate-keyboard-checkpoint apply-ui14f106-noise-gate-keyboard-checkpoint verify-ui14f106-noise-gate-keyboard-checkpoint
plan-ui14f106-noise-gate-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f106_noise_gate_keyboard_checkpoint.py plan

test-ui14f106-noise-gate-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f106_noise_gate_keyboard_checkpoint.py test

apply-ui14f106-noise-gate-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f106_noise_gate_keyboard_checkpoint.py apply

verify-ui14f106-noise-gate-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f106_noise_gate_keyboard_checkpoint.py verify

.PHONY: plan-ui14f107-pedal-comp-keyboard-checkpoint test-ui14f107-pedal-comp-keyboard-checkpoint apply-ui14f107-pedal-comp-keyboard-checkpoint verify-ui14f107-pedal-comp-keyboard-checkpoint
plan-ui14f107-pedal-comp-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f107_pedal_comp_keyboard_checkpoint.py plan

test-ui14f107-pedal-comp-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f107_pedal_comp_keyboard_checkpoint.py test

apply-ui14f107-pedal-comp-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f107_pedal_comp_keyboard_checkpoint.py apply

verify-ui14f107-pedal-comp-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f107_pedal_comp_keyboard_checkpoint.py verify

# Optical Compressor fractional-threshold keyboard review and responsive closeout.
.PHONY: plan-ui14f108-optical-keyboard-checkpoint test-ui14f108-optical-keyboard-checkpoint apply-ui14f108-optical-keyboard-checkpoint verify-ui14f108-optical-keyboard-checkpoint
plan-ui14f108-optical-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f108_optical_keyboard_checkpoint.py plan

test-ui14f108-optical-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f108_optical_keyboard_checkpoint.py test

apply-ui14f108-optical-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f108_optical_keyboard_checkpoint.py apply

verify-ui14f108-optical-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f108_optical_keyboard_checkpoint.py verify

# Auto Swell Attack keyboard review, distinct from its earlier DSP audit.
.PHONY: plan-ui14f109-auto-swell-keyboard-checkpoint test-ui14f109-auto-swell-keyboard-checkpoint apply-ui14f109-auto-swell-keyboard-checkpoint verify-ui14f109-auto-swell-keyboard-checkpoint
plan-ui14f109-auto-swell-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f109_auto_swell_keyboard_checkpoint.py plan

test-ui14f109-auto-swell-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f109_auto_swell_keyboard_checkpoint.py test

apply-ui14f109-auto-swell-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f109_auto_swell_keyboard_checkpoint.py apply

verify-ui14f109-auto-swell-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f109_auto_swell_keyboard_checkpoint.py verify

# Clean Boost exact-gain keyboard review, comparison-selector synchronization, and closeout.
.PHONY: plan-ui14f110-clean-boost-keyboard-checkpoint test-ui14f110-clean-boost-keyboard-checkpoint apply-ui14f110-clean-boost-keyboard-checkpoint verify-ui14f110-clean-boost-keyboard-checkpoint
plan-ui14f110-clean-boost-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f110_clean_boost_keyboard_checkpoint.py plan

test-ui14f110-clean-boost-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f110_clean_boost_keyboard_checkpoint.py test

apply-ui14f110-clean-boost-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f110_clean_boost_keyboard_checkpoint.py apply

verify-ui14f110-clean-boost-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f110_clean_boost_keyboard_checkpoint.py verify

# Treble Booster five-control keyboard review and responsive browser closeout.
.PHONY: plan-ui14f111-treble-keyboard-checkpoint test-ui14f111-treble-keyboard-checkpoint apply-ui14f111-treble-keyboard-checkpoint verify-ui14f111-treble-keyboard-checkpoint
plan-ui14f111-treble-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f111_treble_keyboard_checkpoint.py plan

test-ui14f111-treble-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f111_treble_keyboard_checkpoint.py test

apply-ui14f111-treble-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f111_treble_keyboard_checkpoint.py apply

verify-ui14f111-treble-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f111_treble_keyboard_checkpoint.py verify

# Wide desktop categorized Add/Keep browser review and crosswalk closeout.
.PHONY: plan-ui14f112-desktop-add-keep-checkpoint test-ui14f112-desktop-add-keep-checkpoint apply-ui14f112-desktop-add-keep-checkpoint verify-ui14f112-desktop-add-keep-checkpoint
plan-ui14f112-desktop-add-keep-checkpoint:
	$(PYTHON) scripts/record_ui14f112_desktop_add_keep_checkpoint.py plan

test-ui14f112-desktop-add-keep-checkpoint:
	$(PYTHON) scripts/record_ui14f112_desktop_add_keep_checkpoint.py test

apply-ui14f112-desktop-add-keep-checkpoint:
	$(PYTHON) scripts/record_ui14f112_desktop_add_keep_checkpoint.py apply

verify-ui14f112-desktop-add-keep-checkpoint:
	$(PYTHON) scripts/record_ui14f112_desktop_add_keep_checkpoint.py verify

# Vibrato keyboard editing and responsive browser closeout.
.PHONY: plan-ui14f113-vibrato-keyboard-checkpoint test-ui14f113-vibrato-keyboard-checkpoint apply-ui14f113-vibrato-keyboard-checkpoint verify-ui14f113-vibrato-keyboard-checkpoint
plan-ui14f113-vibrato-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f113_vibrato_keyboard_checkpoint.py plan

test-ui14f113-vibrato-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f113_vibrato_keyboard_checkpoint.py test

apply-ui14f113-vibrato-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f113_vibrato_keyboard_checkpoint.py apply

verify-ui14f113-vibrato-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f113_vibrato_keyboard_checkpoint.py verify

# Tube Bias Tremolo discrete-control keyboard and responsive browser closeout.
.PHONY: plan-ui14f114-tbt-discrete-control-checkpoint test-ui14f114-tbt-discrete-control-checkpoint apply-ui14f114-tbt-discrete-control-checkpoint verify-ui14f114-tbt-discrete-control-checkpoint
plan-ui14f114-tbt-discrete-control-checkpoint:
	$(PYTHON) scripts/record_ui14f114_tbt_discrete_control_checkpoint.py plan

test-ui14f114-tbt-discrete-control-checkpoint:
	$(PYTHON) scripts/record_ui14f114_tbt_discrete_control_checkpoint.py test

apply-ui14f114-tbt-discrete-control-checkpoint:
	$(PYTHON) scripts/record_ui14f114_tbt_discrete_control_checkpoint.py apply

verify-ui14f114-tbt-discrete-control-checkpoint:
	$(PYTHON) scripts/record_ui14f114_tbt_discrete_control_checkpoint.py verify

# Envelope Wah page-navigation and Play-status browser closeout.
.PHONY: plan-ui14f115-envelope-wah-pages-checkpoint test-ui14f115-envelope-wah-pages-checkpoint apply-ui14f115-envelope-wah-pages-checkpoint verify-ui14f115-envelope-wah-pages-checkpoint
plan-ui14f115-envelope-wah-pages-checkpoint:
	$(PYTHON) scripts/record_ui14f115_envelope_wah_pages_checkpoint.py plan

test-ui14f115-envelope-wah-pages-checkpoint:
	$(PYTHON) scripts/record_ui14f115_envelope_wah_pages_checkpoint.py test

apply-ui14f115-envelope-wah-pages-checkpoint:
	$(PYTHON) scripts/record_ui14f115_envelope_wah_pages_checkpoint.py apply

verify-ui14f115-envelope-wah-pages-checkpoint:
	$(PYTHON) scripts/record_ui14f115_envelope_wah_pages_checkpoint.py verify

# Notch Filter exact-value keyboard and compact action-row browser closeout.
.PHONY: plan-ui14f116-notch-keyboard-checkpoint test-ui14f116-notch-keyboard-checkpoint apply-ui14f116-notch-keyboard-checkpoint verify-ui14f116-notch-keyboard-checkpoint
plan-ui14f116-notch-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f116_notch_keyboard_checkpoint.py plan

test-ui14f116-notch-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f116_notch_keyboard_checkpoint.py test

apply-ui14f116-notch-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f116_notch_keyboard_checkpoint.py apply

verify-ui14f116-notch-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f116_notch_keyboard_checkpoint.py verify

.PHONY: plan-ui14f117-formant-keyboard-checkpoint test-ui14f117-formant-keyboard-checkpoint apply-ui14f117-formant-keyboard-checkpoint verify-ui14f117-formant-keyboard-checkpoint
plan-ui14f117-formant-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f117_formant_keyboard_checkpoint.py plan

test-ui14f117-formant-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f117_formant_keyboard_checkpoint.py test

apply-ui14f117-formant-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f117_formant_keyboard_checkpoint.py apply

verify-ui14f117-formant-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f117_formant_keyboard_checkpoint.py verify

.PHONY: plan-ui14f118-harmonic-keyboard-checkpoint test-ui14f118-harmonic-keyboard-checkpoint apply-ui14f118-harmonic-keyboard-checkpoint verify-ui14f118-harmonic-keyboard-checkpoint
plan-ui14f118-harmonic-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f118_harmonic_keyboard_checkpoint.py plan

test-ui14f118-harmonic-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f118_harmonic_keyboard_checkpoint.py test

apply-ui14f118-harmonic-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f118_harmonic_keyboard_checkpoint.py apply

verify-ui14f118-harmonic-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f118_harmonic_keyboard_checkpoint.py verify

.PHONY: plan-ui14f119-bitcrusher-keyboard-checkpoint test-ui14f119-bitcrusher-keyboard-checkpoint apply-ui14f119-bitcrusher-keyboard-checkpoint verify-ui14f119-bitcrusher-keyboard-checkpoint
plan-ui14f119-bitcrusher-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f119_bitcrusher_keyboard_checkpoint.py plan

test-ui14f119-bitcrusher-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f119_bitcrusher_keyboard_checkpoint.py test

apply-ui14f119-bitcrusher-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f119_bitcrusher_keyboard_checkpoint.py apply

verify-ui14f119-bitcrusher-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f119_bitcrusher_keyboard_checkpoint.py verify

.PHONY: plan-ui14f120-mbc-keyboard-checkpoint test-ui14f120-mbc-keyboard-checkpoint apply-ui14f120-mbc-keyboard-checkpoint verify-ui14f120-mbc-keyboard-checkpoint
plan-ui14f120-mbc-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f120_mbc_keyboard_checkpoint.py plan

test-ui14f120-mbc-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f120_mbc_keyboard_checkpoint.py test

apply-ui14f120-mbc-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f120_mbc_keyboard_checkpoint.py apply

verify-ui14f120-mbc-keyboard-checkpoint:
	$(PYTHON) scripts/record_ui14f120_mbc_keyboard_checkpoint.py verify

.PHONY: plan-ui14d90-mercator-persistence-checkpoint test-ui14d90-mercator-persistence-checkpoint apply-ui14d90-mercator-persistence-checkpoint verify-ui14d90-mercator-persistence-checkpoint
plan-ui14d90-mercator-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d90_mercator_persistence_checkpoint.py plan

test-ui14d90-mercator-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d90_mercator_persistence_checkpoint.py test

apply-ui14d90-mercator-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d90_mercator_persistence_checkpoint.py apply

verify-ui14d90-mercator-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d90_mercator_persistence_checkpoint.py verify

.PHONY: plan-ui14d91-tzf-persistence-checkpoint test-ui14d91-tzf-persistence-checkpoint apply-ui14d91-tzf-persistence-checkpoint verify-ui14d91-tzf-persistence-checkpoint
plan-ui14d91-tzf-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d91_tzf_persistence_checkpoint.py plan

test-ui14d91-tzf-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d91_tzf_persistence_checkpoint.py test

apply-ui14d91-tzf-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d91_tzf_persistence_checkpoint.py apply

verify-ui14d91-tzf-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d91_tzf_persistence_checkpoint.py verify

.PHONY: plan-ui14d92-octobot-persistence-checkpoint test-ui14d92-octobot-persistence-checkpoint apply-ui14d92-octobot-persistence-checkpoint verify-ui14d92-octobot-persistence-checkpoint
plan-ui14d92-octobot-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d92_octobot_persistence_checkpoint.py plan

test-ui14d92-octobot-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d92_octobot_persistence_checkpoint.py test

apply-ui14d92-octobot-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d92_octobot_persistence_checkpoint.py apply

verify-ui14d92-octobot-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d92_octobot_persistence_checkpoint.py verify

.PHONY: plan-ui14d93-am-ring-mod-persistence-checkpoint test-ui14d93-am-ring-mod-persistence-checkpoint apply-ui14d93-am-ring-mod-persistence-checkpoint verify-ui14d93-am-ring-mod-persistence-checkpoint
plan-ui14d93-am-ring-mod-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d93_am_ring_mod_persistence_checkpoint.py plan

test-ui14d93-am-ring-mod-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d93_am_ring_mod_persistence_checkpoint.py test

apply-ui14d93-am-ring-mod-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d93_am_ring_mod_persistence_checkpoint.py apply

verify-ui14d93-am-ring-mod-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d93_am_ring_mod_persistence_checkpoint.py verify

.PHONY: plan-ui14d94-tape-echo-persistence-checkpoint test-ui14d94-tape-echo-persistence-checkpoint apply-ui14d94-tape-echo-persistence-checkpoint verify-ui14d94-tape-echo-persistence-checkpoint
plan-ui14d94-tape-echo-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d94_tape_echo_persistence_checkpoint.py plan

test-ui14d94-tape-echo-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d94_tape_echo_persistence_checkpoint.py test

apply-ui14d94-tape-echo-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d94_tape_echo_persistence_checkpoint.py apply

verify-ui14d94-tape-echo-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d94_tape_echo_persistence_checkpoint.py verify

.PHONY: plan-ui14d95-octave-fuzz-persistence-checkpoint test-ui14d95-octave-fuzz-persistence-checkpoint apply-ui14d95-octave-fuzz-persistence-checkpoint verify-ui14d95-octave-fuzz-persistence-checkpoint
plan-ui14d95-octave-fuzz-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d95_octave_fuzz_persistence_checkpoint.py plan

test-ui14d95-octave-fuzz-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d95_octave_fuzz_persistence_checkpoint.py test

apply-ui14d95-octave-fuzz-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d95_octave_fuzz_persistence_checkpoint.py apply

verify-ui14d95-octave-fuzz-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d95_octave_fuzz_persistence_checkpoint.py verify

.PHONY: plan-ui14d96-stereo-crossover-persistence-checkpoint test-ui14d96-stereo-crossover-persistence-checkpoint apply-ui14d96-stereo-crossover-persistence-checkpoint verify-ui14d96-stereo-crossover-persistence-checkpoint
plan-ui14d96-stereo-crossover-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d96_stereo_crossover_persistence_checkpoint.py plan

test-ui14d96-stereo-crossover-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d96_stereo_crossover_persistence_checkpoint.py test

apply-ui14d96-stereo-crossover-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d96_stereo_crossover_persistence_checkpoint.py apply

verify-ui14d96-stereo-crossover-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d96_stereo_crossover_persistence_checkpoint.py verify

.PHONY: plan-ui14d97-asheville-persistence-checkpoint test-ui14d97-asheville-persistence-checkpoint apply-ui14d97-asheville-persistence-checkpoint verify-ui14d97-asheville-persistence-checkpoint
plan-ui14d97-asheville-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d97_asheville_persistence_checkpoint.py plan

test-ui14d97-asheville-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d97_asheville_persistence_checkpoint.py test

apply-ui14d97-asheville-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d97_asheville_persistence_checkpoint.py apply

verify-ui14d97-asheville-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d97_asheville_persistence_checkpoint.py verify

.PHONY: plan-ui14d98-rock-box-dist-persistence-checkpoint test-ui14d98-rock-box-dist-persistence-checkpoint apply-ui14d98-rock-box-dist-persistence-checkpoint verify-ui14d98-rock-box-dist-persistence-checkpoint
plan-ui14d98-rock-box-dist-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d98_rock_box_dist_persistence_checkpoint.py plan

test-ui14d98-rock-box-dist-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d98_rock_box_dist_persistence_checkpoint.py test

apply-ui14d98-rock-box-dist-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d98_rock_box_dist_persistence_checkpoint.py apply

verify-ui14d98-rock-box-dist-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d98_rock_box_dist_persistence_checkpoint.py verify

.PHONY: plan-ui14d99-rock-box-boost-persistence-checkpoint test-ui14d99-rock-box-boost-persistence-checkpoint apply-ui14d99-rock-box-boost-persistence-checkpoint verify-ui14d99-rock-box-boost-persistence-checkpoint
plan-ui14d99-rock-box-boost-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d99_rock_box_boost_persistence_checkpoint.py plan

test-ui14d99-rock-box-boost-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d99_rock_box_boost_persistence_checkpoint.py test

apply-ui14d99-rock-box-boost-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d99_rock_box_boost_persistence_checkpoint.py apply

verify-ui14d99-rock-box-boost-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d99_rock_box_boost_persistence_checkpoint.py verify

.PHONY: plan-ui14d100-stereo-panner-persistence-checkpoint test-ui14d100-stereo-panner-persistence-checkpoint apply-ui14d100-stereo-panner-persistence-checkpoint verify-ui14d100-stereo-panner-persistence-checkpoint
plan-ui14d100-stereo-panner-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d100_stereo_panner_persistence_checkpoint.py plan

test-ui14d100-stereo-panner-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d100_stereo_panner_persistence_checkpoint.py test

apply-ui14d100-stereo-panner-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d100_stereo_panner_persistence_checkpoint.py apply

verify-ui14d100-stereo-panner-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d100_stereo_panner_persistence_checkpoint.py verify

.PHONY: plan-ui14d101-poly-sustain-persistence-checkpoint test-ui14d101-poly-sustain-persistence-checkpoint apply-ui14d101-poly-sustain-persistence-checkpoint verify-ui14d101-poly-sustain-persistence-checkpoint
plan-ui14d101-poly-sustain-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d101_poly_sustain_persistence_checkpoint.py plan

test-ui14d101-poly-sustain-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d101_poly_sustain_persistence_checkpoint.py test

apply-ui14d101-poly-sustain-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d101_poly_sustain_persistence_checkpoint.py apply

verify-ui14d101-poly-sustain-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d101_poly_sustain_persistence_checkpoint.py verify

.PHONY: plan-ui14d102-step-filter-delay-persistence-checkpoint test-ui14d102-step-filter-delay-persistence-checkpoint apply-ui14d102-step-filter-delay-persistence-checkpoint verify-ui14d102-step-filter-delay-persistence-checkpoint
plan-ui14d102-step-filter-delay-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d102_step_filter_delay_persistence_checkpoint.py plan

test-ui14d102-step-filter-delay-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d102_step_filter_delay_persistence_checkpoint.py test

apply-ui14d102-step-filter-delay-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d102_step_filter_delay_persistence_checkpoint.py apply

verify-ui14d102-step-filter-delay-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d102_step_filter_delay_persistence_checkpoint.py verify

.PHONY: plan-ui14d103-volume-pan-persistence-checkpoint test-ui14d103-volume-pan-persistence-checkpoint apply-ui14d103-volume-pan-persistence-checkpoint verify-ui14d103-volume-pan-persistence-checkpoint
plan-ui14d103-volume-pan-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d103_volume_pan_persistence_checkpoint.py plan

test-ui14d103-volume-pan-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d103_volume_pan_persistence_checkpoint.py test

apply-ui14d103-volume-pan-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d103_volume_pan_persistence_checkpoint.py apply

verify-ui14d103-volume-pan-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d103_volume_pan_persistence_checkpoint.py verify

.PHONY: plan-ui14d104-stereo-filter-persistence-checkpoint test-ui14d104-stereo-filter-persistence-checkpoint apply-ui14d104-stereo-filter-persistence-checkpoint verify-ui14d104-stereo-filter-persistence-checkpoint
plan-ui14d104-stereo-filter-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d104_stereo_filter_persistence_checkpoint.py plan

test-ui14d104-stereo-filter-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d104_stereo_filter_persistence_checkpoint.py test

apply-ui14d104-stereo-filter-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d104_stereo_filter_persistence_checkpoint.py apply

verify-ui14d104-stereo-filter-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d104_stereo_filter_persistence_checkpoint.py verify

.PHONY: plan-ui14d105-step-tremolo-persistence-checkpoint test-ui14d105-step-tremolo-persistence-checkpoint apply-ui14d105-step-tremolo-persistence-checkpoint verify-ui14d105-step-tremolo-persistence-checkpoint
plan-ui14d105-step-tremolo-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d105_step_tremolo_persistence_checkpoint.py plan

test-ui14d105-step-tremolo-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d105_step_tremolo_persistence_checkpoint.py test

apply-ui14d105-step-tremolo-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d105_step_tremolo_persistence_checkpoint.py apply

verify-ui14d105-step-tremolo-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d105_step_tremolo_persistence_checkpoint.py verify

.PHONY: plan-ui14d106-deluxe-looper-persistence-checkpoint test-ui14d106-deluxe-looper-persistence-checkpoint apply-ui14d106-deluxe-looper-persistence-checkpoint verify-ui14d106-deluxe-looper-persistence-checkpoint
plan-ui14d106-deluxe-looper-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d106_deluxe_looper_persistence_checkpoint.py plan

test-ui14d106-deluxe-looper-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d106_deluxe_looper_persistence_checkpoint.py test

apply-ui14d106-deluxe-looper-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d106_deluxe_looper_persistence_checkpoint.py apply

verify-ui14d106-deluxe-looper-persistence-checkpoint:
	$(PYTHON) scripts/record_ui14d106_deluxe_looper_persistence_checkpoint.py verify

.PHONY: plan-prime-drum-mute-checkpoint apply-prime-drum-mute-checkpoint verify-prime-drum-mute-checkpoint test-prime-drum-mute-checkpoint
plan-prime-drum-mute-checkpoint:
	$(PYTHON) scripts/record_prime_drum_mute_checkpoint.py plan

apply-prime-drum-mute-checkpoint:
	$(PYTHON) scripts/record_prime_drum_mute_checkpoint.py apply

verify-prime-drum-mute-checkpoint:
	$(PYTHON) scripts/record_prime_drum_mute_checkpoint.py verify

test-prime-drum-mute-checkpoint:
	$(PYTHON) scripts/record_prime_drum_mute_checkpoint.py test

.PHONY: plan-prime-rig-width-checkpoint apply-prime-rig-width-checkpoint verify-prime-rig-width-checkpoint
plan-prime-rig-width-checkpoint:
	$(PYTHON) scripts/record_prime_rig_width_checkpoint.py plan

apply-prime-rig-width-checkpoint:
	$(PYTHON) scripts/record_prime_rig_width_checkpoint.py apply

verify-prime-rig-width-checkpoint:
	$(PYTHON) scripts/record_prime_rig_width_checkpoint.py verify

.PHONY: plan-stadium-auto-swell-sidechain-checkpoint apply-stadium-auto-swell-sidechain-checkpoint verify-stadium-auto-swell-sidechain-checkpoint
plan-stadium-auto-swell-sidechain-checkpoint:
	$(PYTHON) scripts/record_stadium_auto_swell_sidechain_checkpoint.py plan

apply-stadium-auto-swell-sidechain-checkpoint:
	$(PYTHON) scripts/record_stadium_auto_swell_sidechain_checkpoint.py apply

verify-stadium-auto-swell-sidechain-checkpoint:
	$(PYTHON) scripts/record_stadium_auto_swell_sidechain_checkpoint.py verify

.PHONY: plan-stadium-tap-phaser-checkpoint apply-stadium-tap-phaser-checkpoint verify-stadium-tap-phaser-checkpoint
plan-stadium-tap-phaser-checkpoint:
	$(PYTHON) scripts/record_stadium_tap_phaser_checkpoint.py plan

apply-stadium-tap-phaser-checkpoint:
	$(PYTHON) scripts/record_stadium_tap_phaser_checkpoint.py apply

verify-stadium-tap-phaser-checkpoint:
	$(PYTHON) scripts/record_stadium_tap_phaser_checkpoint.py verify

.PHONY: plan-stadium-tap-chorus-checkpoint apply-stadium-tap-chorus-checkpoint verify-stadium-tap-chorus-checkpoint test-stadium-tap-chorus-checkpoint
plan-stadium-tap-chorus-checkpoint:
	$(PYTHON) scripts/record_stadium_tap_chorus_checkpoint.py plan

apply-stadium-tap-chorus-checkpoint:
	$(PYTHON) scripts/record_stadium_tap_chorus_checkpoint.py apply

verify-stadium-tap-chorus-checkpoint:
	$(PYTHON) scripts/record_stadium_tap_chorus_checkpoint.py verify

test-stadium-tap-chorus-checkpoint:
	$(PYTHON) scripts/record_stadium_tap_chorus_checkpoint.py test

.PHONY: plan-stadium-tap-modulation-wasapi-checkpoint apply-stadium-tap-modulation-wasapi-checkpoint verify-stadium-tap-modulation-wasapi-checkpoint test-stadium-tap-modulation-wasapi-checkpoint
plan-stadium-tap-modulation-wasapi-checkpoint:
	$(PYTHON) scripts/record_stadium_tap_modulation_wasapi_checkpoint.py plan

apply-stadium-tap-modulation-wasapi-checkpoint:
	$(PYTHON) scripts/record_stadium_tap_modulation_wasapi_checkpoint.py apply

verify-stadium-tap-modulation-wasapi-checkpoint:
	$(PYTHON) scripts/record_stadium_tap_modulation_wasapi_checkpoint.py verify

test-stadium-tap-modulation-wasapi-checkpoint:
	$(PYTHON) scripts/record_stadium_tap_modulation_wasapi_checkpoint.py test

.PHONY: plan-stadium-source-audit-checkpoint apply-stadium-source-audit-checkpoint verify-stadium-source-audit-checkpoint test-stadium-source-audit-checkpoint
plan-stadium-source-audit-checkpoint:
	$(PYTHON) scripts/record_stadium_source_audit_checkpoint.py plan

apply-stadium-source-audit-checkpoint:
	$(PYTHON) scripts/record_stadium_source_audit_checkpoint.py apply

verify-stadium-source-audit-checkpoint:
	$(PYTHON) scripts/record_stadium_source_audit_checkpoint.py verify

test-stadium-source-audit-checkpoint:
	$(PYTHON) scripts/test_stadium_source_audit_checkpoint.py

.PHONY: plan-stadium-v15-distortion-audit apply-stadium-v15-distortion-audit verify-stadium-v15-distortion-audit test-stadium-v15-distortion-audit
plan-stadium-v15-distortion-audit:
	$(PYTHON) scripts/record_stadium_v15_distortion_audit.py plan

apply-stadium-v15-distortion-audit:
	$(PYTHON) scripts/record_stadium_v15_distortion_audit.py apply --documentation-commit $(DOCS_COMMIT)

verify-stadium-v15-distortion-audit:
	$(PYTHON) scripts/record_stadium_v15_distortion_audit.py verify --documentation-commit $(DOCS_COMMIT)

test-stadium-v15-distortion-audit:
	$(PYTHON) scripts/test_stadium_v15_distortion_audit.py

.PHONY: plan-stadium-reel-distorted-checkpoint apply-stadium-reel-distorted-checkpoint verify-stadium-reel-distorted-checkpoint test-stadium-reel-distorted-checkpoint
plan-stadium-reel-distorted-checkpoint:
	$(PYTHON) scripts/record_stadium_reel_distorted_checkpoint.py plan

apply-stadium-reel-distorted-checkpoint:
	$(PYTHON) scripts/record_stadium_reel_distorted_checkpoint.py apply --implementation-commit $(IMPLEMENTATION_COMMIT)

verify-stadium-reel-distorted-checkpoint:
	$(PYTHON) scripts/record_stadium_reel_distorted_checkpoint.py verify --implementation-commit $(IMPLEMENTATION_COMMIT)

test-stadium-reel-distorted-checkpoint:
	$(PYTHON) scripts/test_stadium_reel_distorted_checkpoint.py

.PHONY: plan-stadium-shuffling-looper-wasapi-checkpoint apply-stadium-shuffling-looper-wasapi-checkpoint verify-stadium-shuffling-looper-wasapi-checkpoint test-stadium-shuffling-looper-wasapi-checkpoint
plan-stadium-shuffling-looper-wasapi-checkpoint:
	$(PYTHON) scripts/record_stadium_shuffling_looper_wasapi_checkpoint.py plan

apply-stadium-shuffling-looper-wasapi-checkpoint:
	$(PYTHON) scripts/record_stadium_shuffling_looper_wasapi_checkpoint.py apply

verify-stadium-shuffling-looper-wasapi-checkpoint:
	$(PYTHON) scripts/record_stadium_shuffling_looper_wasapi_checkpoint.py verify

test-stadium-shuffling-looper-wasapi-checkpoint:
	$(PYTHON) scripts/record_stadium_shuffling_looper_wasapi_checkpoint.py test

.PHONY: plan-prime-looper-speed-quantization apply-prime-looper-speed-quantization
.PHONY: plan-prime-looper-speed-quantization-ledger apply-prime-looper-speed-quantization-ledger
plan-prime-looper-speed-quantization:
	$(PYTHON) scripts/record_prime_looper_speed_quantization.py prepare-plan

apply-prime-looper-speed-quantization:
	$(PYTHON) scripts/record_prime_looper_speed_quantization.py prepare-apply

plan-prime-looper-speed-quantization-ledger:
	$(PYTHON) scripts/record_prime_looper_speed_quantization.py ledger-plan

apply-prime-looper-speed-quantization-ledger:
	$(PYTHON) scripts/record_prime_looper_speed_quantization.py ledger-apply

.PHONY: plan-prime-looper-double-speed-checkpoint apply-prime-looper-double-speed-checkpoint verify-prime-looper-double-speed-checkpoint record-published-prime-looper-double-speed-checkpoint
plan-prime-looper-double-speed-checkpoint:
	$(PYTHON) scripts/update_prime_looper_double_speed.py plan

apply-prime-looper-double-speed-checkpoint:
	$(PYTHON) scripts/update_prime_looper_double_speed.py apply

verify-prime-looper-double-speed-checkpoint:
	$(PYTHON) scripts/update_prime_looper_double_speed.py verify

record-published-prime-looper-double-speed-checkpoint:
	$(PYTHON) scripts/update_prime_looper_double_speed.py record-published $(PRIME_LOOPER_DOUBLE_SPEED_IMPLEMENTATION_COMMIT)

.PHONY: research-verify
research-verify:
	$(PYTHON) scripts/validate_research_state.py

.PHONY: plan-mbc-peak-maximizer-checkpoint apply-mbc-peak-maximizer-checkpoint verify-mbc-peak-maximizer-checkpoint
plan-mbc-peak-maximizer-checkpoint:
	$(PYTHON) scripts/record_mbc_peak_maximizer_checkpoint.py plan

apply-mbc-peak-maximizer-checkpoint:
	$(PYTHON) scripts/record_mbc_peak_maximizer_checkpoint.py apply

verify-mbc-peak-maximizer-checkpoint:
	$(PYTHON) scripts/record_mbc_peak_maximizer_checkpoint.py verify

.PHONY: plan-mbc-browser-scene-checkpoint apply-mbc-browser-scene-checkpoint verify-mbc-browser-scene-checkpoint test-mbc-browser-scene-checkpoint
plan-mbc-browser-scene-checkpoint:
	$(PYTHON) scripts/record_mbc_browser_scene_checkpoint.py plan

apply-mbc-browser-scene-checkpoint:
	$(PYTHON) scripts/record_mbc_browser_scene_checkpoint.py apply

verify-mbc-browser-scene-checkpoint:
	$(PYTHON) scripts/record_mbc_browser_scene_checkpoint.py verify

test-mbc-browser-scene-checkpoint:
	$(PYTHON) scripts/test_mbc_browser_scene_checkpoint.py

.PHONY: plan-mbc-browser-scene-transition-fix-checkpoint apply-mbc-browser-scene-transition-fix-checkpoint verify-mbc-browser-scene-transition-fix-checkpoint
plan-mbc-browser-scene-transition-fix-checkpoint:
	$(PYTHON) scripts/record_mbc_browser_scene_checkpoint.py transition-plan

apply-mbc-browser-scene-transition-fix-checkpoint:
	$(PYTHON) scripts/record_mbc_browser_scene_checkpoint.py transition-apply

verify-mbc-browser-scene-transition-fix-checkpoint:
	$(PYTHON) scripts/record_mbc_browser_scene_checkpoint.py transition-verify

.PHONY: plan-mbc-mix-checkpoint apply-mbc-mix-checkpoint verify-mbc-mix-checkpoint test-mbc-mix-checkpoint
plan-mbc-mix-checkpoint:
	$(PYTHON) scripts/record_mbc_mix_checkpoint.py plan

apply-mbc-mix-checkpoint:
	$(PYTHON) scripts/record_mbc_mix_checkpoint.py apply

verify-mbc-mix-checkpoint:
	$(PYTHON) scripts/record_mbc_mix_checkpoint.py verify

test-mbc-mix-checkpoint:
	$(PYTHON) scripts/test_mbc_mix_checkpoint.py

.PHONY: plan-mbc-harmonic-modes-checkpoint apply-mbc-harmonic-modes-checkpoint verify-mbc-harmonic-modes-checkpoint test-mbc-harmonic-modes-checkpoint
plan-mbc-harmonic-modes-checkpoint:
	$(PYTHON) scripts/record_mbc_harmonic_modes_checkpoint.py plan

apply-mbc-harmonic-modes-checkpoint:
	$(PYTHON) scripts/record_mbc_harmonic_modes_checkpoint.py apply

verify-mbc-harmonic-modes-checkpoint:
	$(PYTHON) scripts/record_mbc_harmonic_modes_checkpoint.py verify

test-mbc-harmonic-modes-checkpoint:
	$(PYTHON) scripts/test_mbc_harmonic_modes_checkpoint.py

.PHONY: plan-fender-studio-delay-tap-tempo-checkpoint
.PHONY: apply-fender-studio-delay-tap-tempo-checkpoint
.PHONY: verify-fender-studio-delay-tap-tempo-checkpoint
plan-fender-studio-delay-tap-tempo-checkpoint:
	$(PYTHON) scripts/record_fender_studio_delay_tap_tempo_checkpoint.py plan

apply-fender-studio-delay-tap-tempo-checkpoint:
	$(PYTHON) scripts/record_fender_studio_delay_tap_tempo_checkpoint.py apply

verify-fender-studio-delay-tap-tempo-checkpoint:
	$(PYTHON) scripts/record_fender_studio_delay_tap_tempo_checkpoint.py verify

.PHONY: plan-fender-room-size-checkpoint apply-fender-room-size-checkpoint verify-fender-room-size-checkpoint
plan-fender-room-size-checkpoint:
	$(PYTHON) scripts/record_fender_room_size_checkpoint.py state-plan

apply-fender-room-size-checkpoint:
	$(PYTHON) scripts/record_fender_room_size_checkpoint.py state-apply

verify-fender-room-size-checkpoint:
	$(PYTHON) scripts/record_fender_room_size_checkpoint.py state-verify

.PHONY: plan-prime-block-mix-checkpoint apply-prime-block-mix-checkpoint verify-prime-block-mix-checkpoint
plan-prime-block-mix-checkpoint:
	$(PYTHON) scripts/record_prime_block_mix_checkpoint.py plan

apply-prime-block-mix-checkpoint:
	$(PYTHON) scripts/record_prime_block_mix_checkpoint.py apply

verify-prime-block-mix-checkpoint:
	$(PYTHON) scripts/record_prime_block_mix_checkpoint.py verify

.PHONY: plan-fractal-diatonic-quantize-checkpoint apply-fractal-diatonic-quantize-docs apply-fractal-diatonic-quantize-state verify-fractal-diatonic-quantize-checkpoint
plan-fractal-diatonic-quantize-checkpoint:
	$(PYTHON) scripts/record_fractal_diatonic_quantize_checkpoint.py plan

apply-fractal-diatonic-quantize-docs:
	$(PYTHON) scripts/record_fractal_diatonic_quantize_checkpoint.py apply-docs

apply-fractal-diatonic-quantize-state:
	$(PYTHON) scripts/record_fractal_diatonic_quantize_checkpoint.py apply-state

verify-fractal-diatonic-quantize-checkpoint:
	$(PYTHON) scripts/record_fractal_diatonic_quantize_checkpoint.py verify

.PHONY: plan-fractal-chromatic-pitch-balance-checkpoint apply-fractal-chromatic-pitch-balance-docs apply-fractal-chromatic-pitch-balance-state verify-fractal-chromatic-pitch-balance-checkpoint
plan-fractal-chromatic-pitch-balance-checkpoint:
	$(PYTHON) scripts/record_fractal_chromatic_pitch_balance_checkpoint.py plan

apply-fractal-chromatic-pitch-balance-docs:
	$(PYTHON) scripts/record_fractal_chromatic_pitch_balance_checkpoint.py apply-docs

apply-fractal-chromatic-pitch-balance-state:
	$(PYTHON) scripts/record_fractal_chromatic_pitch_balance_checkpoint.py apply-state

verify-fractal-chromatic-pitch-balance-checkpoint:
	$(PYTHON) scripts/record_fractal_chromatic_pitch_balance_checkpoint.py verify

.PHONY: plan-fractal-pitch-block-level-checkpoint apply-fractal-pitch-block-level-checkpoint verify-fractal-pitch-block-level-checkpoint
plan-fractal-pitch-block-level-checkpoint:
	$(PYTHON) scripts/record_fractal_chromatic_pitch_block_level_checkpoint.py plan

apply-fractal-pitch-block-level-checkpoint:
	$(PYTHON) scripts/record_fractal_chromatic_pitch_block_level_checkpoint.py apply

verify-fractal-pitch-block-level-checkpoint:
	$(PYTHON) scripts/record_fractal_chromatic_pitch_block_level_checkpoint.py verify

.PHONY: plan-fractal-pitch-global-mix-checkpoint apply-fractal-pitch-global-mix-checkpoint verify-fractal-pitch-global-mix-checkpoint
plan-fractal-pitch-global-mix-checkpoint:
	$(PYTHON) scripts/record_fractal_chromatic_pitch_global_mix_checkpoint.py plan

apply-fractal-pitch-global-mix-checkpoint:
	$(PYTHON) scripts/record_fractal_chromatic_pitch_global_mix_checkpoint.py apply

verify-fractal-pitch-global-mix-checkpoint:
	$(PYTHON) scripts/record_fractal_chromatic_pitch_global_mix_checkpoint.py verify

.PHONY: plan-fractal-pitch-bypass-docs apply-fractal-pitch-bypass-docs close-fractal-pitch-bypass-docs verify-fractal-pitch-bypass-docs plan-fractal-pitch-bypass-state apply-fractal-pitch-bypass-state verify-fractal-pitch-bypass-state
plan-fractal-pitch-bypass-docs:
	$(PYTHON) scripts/record_fractal_chromatic_pitch_bypass_checkpoint.py plan-docs

apply-fractal-pitch-bypass-docs:
	$(PYTHON) scripts/record_fractal_chromatic_pitch_bypass_checkpoint.py apply-docs

close-fractal-pitch-bypass-docs:
	$(PYTHON) scripts/record_fractal_chromatic_pitch_bypass_checkpoint.py close-docs

verify-fractal-pitch-bypass-docs:
	$(PYTHON) scripts/record_fractal_chromatic_pitch_bypass_checkpoint.py verify-docs

plan-fractal-pitch-bypass-state:
	$(PYTHON) scripts/record_fractal_chromatic_pitch_bypass_checkpoint.py plan-state

apply-fractal-pitch-bypass-state:
	$(PYTHON) scripts/record_fractal_chromatic_pitch_bypass_checkpoint.py apply-state

verify-fractal-pitch-bypass-state:
	$(PYTHON) scripts/record_fractal_chromatic_pitch_bypass_checkpoint.py verify-state

.PHONY: plan-fractal-pitch-tracking-source-gap-docs apply-fractal-pitch-tracking-source-gap-docs verify-fractal-pitch-tracking-source-gap-docs
.PHONY: plan-fractal-pitch-tracking-source-gap-state apply-fractal-pitch-tracking-source-gap-state verify-fractal-pitch-tracking-source-gap-state
plan-fractal-pitch-tracking-source-gap-docs:
	$(PYTHON) scripts/record_fractal_pitch_tracking_source_audit.py plan-docs

apply-fractal-pitch-tracking-source-gap-docs:
	$(PYTHON) scripts/record_fractal_pitch_tracking_source_audit.py apply-docs

verify-fractal-pitch-tracking-source-gap-docs:
	$(PYTHON) scripts/record_fractal_pitch_tracking_source_audit.py verify-docs

plan-fractal-pitch-tracking-source-gap-state:
	$(PYTHON) scripts/record_fractal_pitch_tracking_source_audit.py plan-state

apply-fractal-pitch-tracking-source-gap-state:
	$(PYTHON) scripts/record_fractal_pitch_tracking_source_audit.py apply-state

verify-fractal-pitch-tracking-source-gap-state:
	$(PYTHON) scripts/record_fractal_pitch_tracking_source_audit.py verify-state

.PHONY: plan-convolution-ir-opus-checkpoint apply-convolution-ir-opus-checkpoint
plan-convolution-ir-opus-checkpoint:
	$(PYTHON) scripts/record_convolution_ir_opus_checkpoint.py plan

apply-convolution-ir-opus-checkpoint:
	$(PYTHON) scripts/record_convolution_ir_opus_checkpoint.py apply

.PHONY: plan-six-model-source-reconciliation apply-six-model-source-reconciliation
plan-six-model-source-reconciliation:
	$(PYTHON) scripts/record_six_model_source_reconciliation.py plan

apply-six-model-source-reconciliation:
	$(PYTHON) scripts/record_six_model_source_reconciliation.py apply

.PHONY: plan-plate-low-damp-checkpoint apply-plate-low-damp-checkpoint
plan-plate-low-damp-checkpoint:
	$(PYTHON) scripts/record_plate_low_damp_checkpoint.py plan

apply-plate-low-damp-checkpoint:
	$(PYTHON) scripts/record_plate_low_damp_checkpoint.py apply

.PHONY: plan-fractal-rhythm-tap-checkpoint apply-fractal-rhythm-tap-checkpoint
plan-fractal-rhythm-tap-checkpoint:
	$(PYTHON) scripts/record_fractal_rhythm_tap_checkpoint.py plan

apply-fractal-rhythm-tap-checkpoint:
	$(PYTHON) scripts/record_fractal_rhythm_tap_checkpoint.py apply

.PHONY: plan-fractal-rhythm-tap-routing-fix apply-fractal-rhythm-tap-routing-fix
plan-fractal-rhythm-tap-routing-fix:
	$(PYTHON) scripts/record_fractal_rhythm_tap_checkpoint.py routing-plan

apply-fractal-rhythm-tap-routing-fix:
	$(PYTHON) scripts/record_fractal_rhythm_tap_checkpoint.py routing-apply

.PHONY: plan-fractal-rhythm-tap-input-gain apply-fractal-rhythm-tap-input-gain
plan-fractal-rhythm-tap-input-gain:
	$(PYTHON) scripts/record_fractal_rhythm_tap_input_gain_checkpoint.py plan

apply-fractal-rhythm-tap-input-gain:
	$(PYTHON) scripts/record_fractal_rhythm_tap_input_gain_checkpoint.py apply

.PHONY: plan-fractal-rhythm-tap-global-mix apply-fractal-rhythm-tap-global-mix
plan-fractal-rhythm-tap-global-mix:
	$(PYTHON) scripts/record_fractal_rhythm_tap_global_mix_checkpoint.py plan

apply-fractal-rhythm-tap-global-mix:
	$(PYTHON) scripts/record_fractal_rhythm_tap_global_mix_checkpoint.py apply

.PHONY: plan-fractal-rhythm-tap-balance apply-fractal-rhythm-tap-balance
plan-fractal-rhythm-tap-balance:
	$(PYTHON) scripts/record_fractal_rhythm_tap_balance_checkpoint.py plan

apply-fractal-rhythm-tap-balance:
	$(PYTHON) scripts/record_fractal_rhythm_tap_balance_checkpoint.py apply

.PHONY: plan-fractal-rhythm-tap-bypass apply-fractal-rhythm-tap-bypass
plan-fractal-rhythm-tap-bypass:
	$(PYTHON) scripts/record_fractal_rhythm_tap_bypass_checkpoint.py plan

apply-fractal-rhythm-tap-bypass:
	$(PYTHON) scripts/record_fractal_rhythm_tap_bypass_checkpoint.py apply

.PHONY: plan-fender-large-room-eq-checkpoint apply-fender-large-room-eq-checkpoint
plan-fender-large-room-eq-checkpoint:
	$(PYTHON) scripts/record_fender_large_room_eq_checkpoint.py plan

apply-fender-large-room-eq-checkpoint:
	$(PYTHON) scripts/record_fender_large_room_eq_checkpoint.py apply

.PHONY: plan-fender-room-dispersion-checkpoint apply-fender-room-dispersion-checkpoint
plan-fender-room-dispersion-checkpoint:
	$(PYTHON) scripts/record_fender_room_dispersion_checkpoint.py plan

apply-fender-room-dispersion-checkpoint:
	$(PYTHON) scripts/record_fender_room_dispersion_checkpoint.py apply

.PHONY: plan-fender-hall-diffuse-checkpoint apply-fender-hall-diffuse-checkpoint
plan-fender-hall-diffuse-checkpoint:
	$(PYTHON) scripts/record_fender_hall_diffuse_checkpoint.py plan

apply-fender-hall-diffuse-checkpoint:
	$(PYTHON) scripts/record_fender_hall_diffuse_checkpoint.py apply

.PHONY: plan-fender-hall-size-checkpoint apply-fender-hall-size-checkpoint verify-fender-hall-size-checkpoint
plan-fender-hall-size-checkpoint:
	$(PYTHON) scripts/record_fender_hall_size_checkpoint.py plan

apply-fender-hall-size-checkpoint:
	$(PYTHON) scripts/record_fender_hall_size_checkpoint.py apply

verify-fender-hall-size-checkpoint:
	$(PYTHON) scripts/record_fender_hall_size_checkpoint.py verify

.PHONY: plan-fender-hall-eq-checkpoint apply-fender-hall-eq-checkpoint verify-fender-hall-eq-checkpoint
plan-fender-hall-eq-checkpoint:
	$(PYTHON) scripts/record_fender_hall_eq_checkpoint.py plan

apply-fender-hall-eq-checkpoint:
	$(PYTHON) scripts/record_fender_hall_eq_checkpoint.py apply

verify-fender-hall-eq-checkpoint:
	$(PYTHON) scripts/record_fender_hall_eq_checkpoint.py verify

.PHONY: plan-fender-hall-dispersion-checkpoint apply-fender-hall-dispersion-checkpoint verify-fender-hall-dispersion-checkpoint test-fender-hall-dispersion-checkpoint
plan-fender-hall-dispersion-checkpoint:
	$(PYTHON) scripts/record_fender_hall_dispersion_checkpoint.py plan

apply-fender-hall-dispersion-checkpoint:
	$(PYTHON) scripts/record_fender_hall_dispersion_checkpoint.py apply

verify-fender-hall-dispersion-checkpoint:
	$(PYTHON) scripts/record_fender_hall_dispersion_checkpoint.py verify

test-fender-hall-dispersion-checkpoint:
	$(PYTHON) scripts/test_fender_hall_dispersion_checkpoint.py

.PHONY: plan-fender-hall-mod-depth-checkpoint apply-fender-hall-mod-depth-checkpoint verify-fender-hall-mod-depth-checkpoint test-fender-hall-mod-depth-checkpoint
plan-fender-hall-mod-depth-checkpoint:
	$(PYTHON) scripts/record_fender_hall_mod_depth_checkpoint.py plan

apply-fender-hall-mod-depth-checkpoint:
	$(PYTHON) scripts/record_fender_hall_mod_depth_checkpoint.py apply

verify-fender-hall-mod-depth-checkpoint:
	$(PYTHON) scripts/record_fender_hall_mod_depth_checkpoint.py verify

test-fender-hall-mod-depth-checkpoint:
	$(PYTHON) scripts/test_fender_hall_mod_depth_checkpoint.py

.PHONY: plan-fractal-three-voice-synth-wasapi-checkpoint apply-fractal-three-voice-synth-wasapi-checkpoint verify-fractal-three-voice-synth-wasapi-checkpoint
plan-fractal-three-voice-synth-wasapi-checkpoint:
	$(PYTHON) scripts/record_fractal_three_voice_synth_wasapi_checkpoint.py plan

apply-fractal-three-voice-synth-wasapi-checkpoint:
	$(PYTHON) scripts/record_fractal_three_voice_synth_wasapi_checkpoint.py apply

verify-fractal-three-voice-synth-wasapi-checkpoint:
	$(PYTHON) scripts/record_fractal_three_voice_synth_wasapi_checkpoint.py verify

.PHONY: test-glooper-pitch-shift-checkpoint plan-glooper-pitch-shift-checkpoint apply-glooper-pitch-shift-checkpoint verify-glooper-pitch-shift-checkpoint
test-glooper-pitch-shift-checkpoint:
	$(PYTHON) scripts/test_glooper_pitch_shift_checkpoint.py

plan-glooper-pitch-shift-checkpoint:
	$(PYTHON) scripts/record_glooper_pitch_shift_checkpoint.py plan

apply-glooper-pitch-shift-checkpoint:
	$(PYTHON) scripts/record_glooper_pitch_shift_checkpoint.py apply $(GLOOPER_PITCH_IMPLEMENTATION_COMMIT)

verify-glooper-pitch-shift-checkpoint:
	$(PYTHON) scripts/record_glooper_pitch_shift_checkpoint.py verify $(GLOOPER_PITCH_IMPLEMENTATION_COMMIT)

.PHONY: plan-fractal-plex-delay-lfo-checkpoint apply-fractal-plex-delay-lfo-checkpoint
plan-fractal-plex-delay-lfo-checkpoint:
	$(PYTHON) scripts/record_fractal_plex_delay_lfo_checkpoint.py plan

apply-fractal-plex-delay-lfo-checkpoint:
	$(PYTHON) scripts/record_fractal_plex_delay_lfo_checkpoint.py apply

.PHONY: plan-fractal-plex-bypass-revalidation apply-fractal-plex-bypass-revalidation
plan-fractal-plex-bypass-revalidation:
	$(PYTHON) scripts/record_fractal_plex_bypass_browser_revalidation.py plan

apply-fractal-plex-bypass-revalidation:
	$(PYTHON) scripts/record_fractal_plex_bypass_browser_revalidation.py apply

.PHONY: plan-fractal-room-reverb-decay-checkpoint apply-fractal-room-reverb-decay-checkpoint
plan-fractal-room-reverb-decay-checkpoint:
	$(PYTHON) scripts/record_fractal_room_reverb_decay_checkpoint.py plan

apply-fractal-room-reverb-decay-checkpoint:
	$(PYTHON) scripts/record_fractal_room_reverb_decay_checkpoint.py apply

.PHONY: plan-fractal-chorus-phase-reverse-checkpoint apply-fractal-chorus-phase-reverse-checkpoint
plan-fractal-chorus-phase-reverse-checkpoint:
	$(PYTHON) scripts/record_fractal_chorus_phase_reverse_checkpoint.py plan

apply-fractal-chorus-phase-reverse-checkpoint:
	$(PYTHON) scripts/record_fractal_chorus_phase_reverse_checkpoint.py apply

.PHONY: plan-fractal-chorus-lfo-phase-checkpoint apply-fractal-chorus-lfo-phase-checkpoint test-fractal-chorus-lfo-phase-checkpoint
plan-fractal-chorus-lfo-phase-checkpoint:
	$(PYTHON) scripts/record_fractal_chorus_lfo_phase_checkpoint.py plan

apply-fractal-chorus-lfo-phase-checkpoint:
	$(PYTHON) scripts/record_fractal_chorus_lfo_phase_checkpoint.py apply

test-fractal-chorus-lfo-phase-checkpoint:
	$(PYTHON) scripts/test_fractal_chorus_lfo_phase_checkpoint.py

.PHONY: plan-fractal-chorus-right-delay-width-checkpoint apply-fractal-chorus-right-delay-width-checkpoint test-fractal-chorus-right-delay-width-checkpoint
plan-fractal-chorus-right-delay-width-checkpoint:
	$(PYTHON) scripts/record_fractal_chorus_right_delay_width_checkpoint.py plan

apply-fractal-chorus-right-delay-width-checkpoint:
	$(PYTHON) scripts/record_fractal_chorus_right_delay_width_checkpoint.py apply

test-fractal-chorus-right-delay-width-checkpoint:
	$(PYTHON) scripts/test_fractal_chorus_right_delay_width_checkpoint.py

.PHONY: plan-step-tremolo-windows-checkpoint apply-step-tremolo-windows-checkpoint
plan-step-tremolo-windows-checkpoint:
	$(PYTHON) scripts/record_step_tremolo_windows_checkpoint.py plan

apply-step-tremolo-windows-checkpoint:
	$(PYTHON) scripts/record_step_tremolo_windows_checkpoint.py apply

.PHONY: plan-standard-delay-repeat-filter-checkpoint apply-standard-delay-repeat-filter-checkpoint
plan-standard-delay-repeat-filter-checkpoint:
	$(PYTHON) scripts/record_standard_delay_repeat_filter_checkpoint.py plan

apply-standard-delay-repeat-filter-checkpoint:
	$(PYTHON) scripts/record_standard_delay_repeat_filter_checkpoint.py apply

.PHONY: plan-standard-delay-range-checkpoint apply-standard-delay-range-checkpoint
plan-standard-delay-range-checkpoint:
	$(PYTHON) scripts/record_standard_delay_range_checkpoint.py plan

apply-standard-delay-range-checkpoint:
	$(PYTHON) scripts/record_standard_delay_range_checkpoint.py apply

.PHONY: plan-standard-delay-cursor-checkpoint apply-standard-delay-cursor-checkpoint verify-standard-delay-cursor-checkpoint test-standard-delay-cursor-checkpoint
plan-standard-delay-cursor-checkpoint:
	$(PYTHON) scripts/record_standard_delay_cursor_checkpoint.py plan

apply-standard-delay-cursor-checkpoint:
	$(PYTHON) scripts/record_standard_delay_cursor_checkpoint.py apply

verify-standard-delay-cursor-checkpoint:
	$(PYTHON) scripts/record_standard_delay_cursor_checkpoint.py verify

test-standard-delay-cursor-checkpoint:
	$(PYTHON) scripts/test_standard_delay_cursor_checkpoint.py

.PHONY: plan-fractal-tzf-square-lfo-checkpoint apply-fractal-tzf-square-lfo-checkpoint
plan-fractal-tzf-square-lfo-checkpoint:
	$(PYTHON) scripts/record_fractal_tzf_square_lfo_checkpoint.py plan

apply-fractal-tzf-square-lfo-checkpoint:
	$(PYTHON) scripts/record_fractal_tzf_square_lfo_checkpoint.py apply

.PHONY: plan-xr1-playback-level-checkpoint apply-xr1-playback-level-checkpoint
plan-xr1-playback-level-checkpoint:
	$(PYTHON) scripts/record_xr1_playback_level_checkpoint.py plan

apply-xr1-playback-level-checkpoint:
	$(PYTHON) scripts/record_xr1_playback_level_checkpoint.py apply

.PHONY: plan-xr1-looper-cut-filters-checkpoint apply-xr1-looper-cut-filters-checkpoint
plan-xr1-looper-cut-filters-checkpoint:
	$(PYTHON) scripts/record_xr1_looper_cut_filters_checkpoint.py plan

apply-xr1-looper-cut-filters-checkpoint:
	$(PYTHON) scripts/record_xr1_looper_cut_filters_checkpoint.py apply

.PHONY: plan-xr1-looper-slots-checkpoint apply-xr1-looper-slots-checkpoint test-xr1-looper-slots-checkpoint
plan-xr1-looper-slots-checkpoint:
	$(PYTHON) scripts/record_xr1_looper_slots_checkpoint.py plan

apply-xr1-looper-slots-checkpoint:
	$(PYTHON) scripts/record_xr1_looper_slots_checkpoint.py apply

test-xr1-looper-slots-checkpoint:
	$(PYTHON) scripts/test_xr1_looper_slots_checkpoint.py

.PHONY: plan-xr1-phrase-looper-layers-ledger apply-xr1-phrase-looper-layers-ledger verify-xr1-phrase-looper-layers-ledger
plan-xr1-phrase-looper-layers-ledger:
	$(PYTHON) scripts/record_xr1_phrase_looper_layers_checkpoint.py plan

apply-xr1-phrase-looper-layers-ledger:
	$(PYTHON) scripts/record_xr1_phrase_looper_layers_checkpoint.py apply

verify-xr1-phrase-looper-layers-ledger:
	$(PYTHON) scripts/record_xr1_phrase_looper_layers_checkpoint.py verify

.PHONY: plan-xr1-phrase-looper-base-import-checkpoint apply-xr1-phrase-looper-base-import-checkpoint verify-xr1-phrase-looper-base-import-checkpoint
plan-xr1-phrase-looper-base-import-checkpoint:
	$(PYTHON) scripts/record_xr1_phrase_looper_base_import_checkpoint.py plan

apply-xr1-phrase-looper-base-import-checkpoint:
	$(PYTHON) scripts/record_xr1_phrase_looper_base_import_checkpoint.py apply

verify-xr1-phrase-looper-base-import-checkpoint:
	$(PYTHON) scripts/record_xr1_phrase_looper_base_import_checkpoint.py verify

.PHONY: plan-xr1-phrase-looper-double-cut apply-xr1-phrase-looper-double-cut verify-xr1-phrase-looper-double-cut test-xr1-phrase-looper-double-cut
plan-xr1-phrase-looper-double-cut:
	$(PYTHON) scripts/record_xr1_phrase_looper_double_cut_checkpoint.py plan

apply-xr1-phrase-looper-double-cut:
	$(PYTHON) scripts/record_xr1_phrase_looper_double_cut_checkpoint.py apply

verify-xr1-phrase-looper-double-cut:
	$(PYTHON) scripts/record_xr1_phrase_looper_double_cut_checkpoint.py verify

test-xr1-phrase-looper-double-cut:
	$(PYTHON) scripts/test_xr1_phrase_looper_double_cut_checkpoint.py

.PHONY: plan-xr1-phrase-looper-doubler-level-checkpoint apply-xr1-phrase-looper-doubler-level-checkpoint verify-xr1-phrase-looper-doubler-level-checkpoint test-xr1-phrase-looper-doubler-level-checkpoint
plan-xr1-phrase-looper-doubler-level-checkpoint:
	$(PYTHON) scripts/record_xr1_phrase_looper_doubler_level_checkpoint.py plan

apply-xr1-phrase-looper-doubler-level-checkpoint:
	$(PYTHON) scripts/record_xr1_phrase_looper_doubler_level_checkpoint.py apply

verify-xr1-phrase-looper-doubler-level-checkpoint:
	$(PYTHON) scripts/record_xr1_phrase_looper_doubler_level_checkpoint.py verify

test-xr1-phrase-looper-doubler-level-checkpoint:
	$(PYTHON) scripts/test_xr1_phrase_looper_doubler_level_checkpoint.py

.PHONY: plan-xr1-long-overdub-checkpoint apply-xr1-long-overdub-checkpoint verify-xr1-long-overdub-checkpoint test-xr1-long-overdub-checkpoint
plan-xr1-long-overdub-checkpoint:
	$(PYTHON) scripts/record_xr1_long_overdub_checkpoint.py plan

apply-xr1-long-overdub-checkpoint:
	$(PYTHON) scripts/record_xr1_long_overdub_checkpoint.py apply

verify-xr1-long-overdub-checkpoint:
	$(PYTHON) scripts/record_xr1_long_overdub_checkpoint.py verify

test-xr1-long-overdub-checkpoint:
	$(PYTHON) scripts/test_xr1_long_overdub_checkpoint.py

.PHONY: plan-xr1-first-pass-double-checkpoint apply-xr1-first-pass-double-checkpoint verify-xr1-first-pass-double-checkpoint
plan-xr1-first-pass-double-checkpoint:
	$(PYTHON) scripts/record_xr1_phrase_looper_first_pass_double_checkpoint.py plan

apply-xr1-first-pass-double-checkpoint:
	$(PYTHON) scripts/record_xr1_phrase_looper_first_pass_double_checkpoint.py apply

verify-xr1-first-pass-double-checkpoint:
	$(PYTHON) scripts/record_xr1_phrase_looper_first_pass_double_checkpoint.py verify

.PHONY: plan-xr1-stopped-double-checkpoint apply-xr1-stopped-double-checkpoint verify-xr1-stopped-double-checkpoint
plan-xr1-stopped-double-checkpoint:
	$(PYTHON) scripts/record_xr1_stopped_double_checkpoint.py plan

apply-xr1-stopped-double-checkpoint:
	$(PYTHON) scripts/record_xr1_stopped_double_checkpoint.py apply

verify-xr1-stopped-double-checkpoint:
	$(PYTHON) scripts/record_xr1_stopped_double_checkpoint.py verify

.PHONY: plan-xr1-effect-list-refresh apply-xr1-effect-list-refresh verify-xr1-effect-list-refresh test-xr1-effect-list-refresh
plan-xr1-effect-list-refresh:
	$(PYTHON) scripts/record_xr1_effect_list_refresh.py plan

apply-xr1-effect-list-refresh:
	$(PYTHON) scripts/record_xr1_effect_list_refresh.py apply

verify-xr1-effect-list-refresh:
	$(PYTHON) scripts/record_xr1_effect_list_refresh.py verify

test-xr1-effect-list-refresh:
	$(PYTHON) scripts/record_xr1_effect_list_refresh.py test

.PHONY: plan-xr1-wow-flutter-wasapi-checkpoint apply-xr1-wow-flutter-wasapi-checkpoint
plan-xr1-wow-flutter-wasapi-checkpoint:
	$(PYTHON) scripts/record_xr1_wow_flutter_wasapi_checkpoint.py plan

apply-xr1-wow-flutter-wasapi-checkpoint:
	$(PYTHON) scripts/record_xr1_wow_flutter_wasapi_checkpoint.py apply

.PHONY: plan-tesselator-wasapi-checkpoint apply-tesselator-wasapi-checkpoint
plan-tesselator-wasapi-checkpoint:
	$(PYTHON) scripts/record_tesselator_wasapi_checkpoint.py plan

apply-tesselator-wasapi-checkpoint:
	$(PYTHON) scripts/record_tesselator_wasapi_checkpoint.py apply

.PHONY: plan-poly-sustain-wasapi-checkpoint apply-poly-sustain-wasapi-checkpoint
plan-poly-sustain-wasapi-checkpoint:
	$(PYTHON) scripts/record_poly_sustain_wasapi_checkpoint.py plan

apply-poly-sustain-wasapi-checkpoint:
	$(PYTHON) scripts/record_poly_sustain_wasapi_checkpoint.py apply

.PHONY: plan-prime-bbd-wasapi-checkpoint apply-prime-bbd-wasapi-checkpoint
plan-prime-bbd-wasapi-checkpoint:
	$(PYTHON) scripts/record_prime_bbd_wasapi_checkpoint.py plan

apply-prime-bbd-wasapi-checkpoint:
	$(PYTHON) scripts/record_prime_bbd_wasapi_checkpoint.py apply

.PHONY: plan-prime-compressor-meter-checkpoint apply-prime-compressor-meter-checkpoint
plan-prime-compressor-meter-checkpoint:
	$(PYTHON) scripts/record_prime_compressor_meter_checkpoint.py plan

apply-prime-compressor-meter-checkpoint:
	$(PYTHON) scripts/record_prime_compressor_meter_checkpoint.py apply

.PHONY: inspect-fractal-dual-chromatic-context
inspect-fractal-dual-chromatic-context:
	$(PYTHON) scripts/inspect_source_lines.py include/tabletfx/effects/fractal_chromatic_pitch.hpp 1 180
	$(PYTHON) scripts/inspect_source_lines.py src/effects/fractal_chromatic_pitch.cpp 1 480
	$(PYTHON) scripts/inspect_source_lines.py tests/test_fractal_chromatic_pitch.cpp 1 420
## Verify, preview, and apply byte-preserving research-state queue updates.
.PHONY: plan-tremolo-research-queue apply-tremolo-research-queue test-research-queue-item
plan-tremolo-research-queue:
	$(PYTHON) scripts/update_research_queue_item.py plan

apply-tremolo-research-queue:
	$(PYTHON) scripts/update_research_queue_item.py apply

.PHONY: plan-pitch-sequence-windows-research-queue apply-pitch-sequence-windows-research-queue
plan-pitch-sequence-windows-research-queue:
	$(PYTHON) scripts/update_research_queue_item.py plan pitch-sequence-windows

apply-pitch-sequence-windows-research-queue:
	$(PYTHON) scripts/update_research_queue_item.py apply pitch-sequence-windows

test-research-queue-item:
	$(PYTHON) scripts/test_research_queue_item.py

.PHONY: inspect-fender-tremolo-isolated-inputs inspect-fender-tremolo-metrics plan-fender-tremolo-controls publish-fender-tremolo-controls test-fender-tremolo-isolated-publisher
inspect-fender-tremolo-isolated-inputs:
	$(PYTHON) scripts/fender_tremolo_isolated.py inspect

inspect-fender-tremolo-metrics:
	$(PYTHON) scripts/fender_tremolo_isolated.py metrics

plan-fender-tremolo-controls:
	$(PYTHON) scripts/fender_tremolo_isolated.py plan

publish-fender-tremolo-controls:
	$(PYTHON) scripts/fender_tremolo_isolated.py publish

test-fender-tremolo-isolated-publisher:
	$(PYTHON) scripts/test_fender_tremolo_isolated.py
# Read-only identity/status inspection before repository research checkpoints.
.PHONY: inspect-research-worktree
inspect-research-worktree:
	python3 scripts/inspect_research_worktree.py

.PHONY: research-fetch-primary
research-fetch-primary:
	python3 scripts/fetch_research_primary.py

.PHONY: inspect-isolated-publisher
inspect-isolated-publisher:
	python3 scripts/inspect_source_lines.py make/publish.mk 1 180
	python3 scripts/inspect_source_lines.py scripts/publish_isolated_checkpoint.py 1 240
	python3 scripts/inspect_source_lines.py scripts/publish_checkpoint.py 1 230
	python3 scripts/inspect_source_lines.py scripts/checkpoint_line_selectors.py 1 250

.PHONY: inspect-fractal-chromatic-publish-scope
inspect-fractal-chromatic-publish-scope:
	python3 scripts/inspect_fractal_chromatic_publish_scope.py

# Temporary narrow inspection target for the Fractal Dual Chromatic checkpoint.
.PHONY: inspect-fractal-dual-core
inspect-fractal-dual-core:
	python3 scripts/inspect_source_lines.py brand/FRACTAL.md 61 105
	python3 scripts/inspect_source_lines.py RESEARCH.md 1018 1038
	python3 scripts/inspect_source_lines.py IMPLEMENTATION_CHECKLIST.md 15 23
	python3 scripts/inspect_source_lines.py research-state.json 1 80
	python3 scripts/inspect_source_lines.py research-state.json 3570 3710

.PHONY: inspect-fractal-chromatic-doc-context
inspect-fractal-chromatic-doc-context:
	python3 scripts/inspect_effect_context.py 'LATENCY_AND_QUALITY.md::Chromatic Pitch' 'FLAGSHIP_EFFECT_COMPARISON.md::Fractal FM9-family Chromatic Pitch' 'EFFECTS_MATRIX.md::Chromatic Pitch'

.PHONY: inspect-fractal-chromatic-publisher-config
inspect-fractal-chromatic-publisher-config:
	python3 scripts/inspect_effect_context.py 'scripts/publish_checkpoint.py::FRACTAL_CHROMATIC_PITCH' 'scripts/checkpoint_line_selectors.py::fractal-chromatic-pitch' 'scripts/publish_isolated_checkpoint.py::fractal-chromatic-pitch' 'make/publish.mk::fractal-chromatic-pitch' 'make/effects.mk::fractal-chromatic-pitch'

.PHONY: inspect-prime-v52-manual
inspect-prime-v52-manual:
	$(PYTHON) scripts/inspect_prime_v52_manual.py
inspect-prime-docs:
	python3 scripts/inspect_prime_docs.py $(INSPECT_FILES)

.PHONY: inspect-prime-docs

inspect-prime-brand:
	python3 scripts/inspect_prime_docs.py brand/HEADRUSH.md

.PHONY: inspect-prime-brand

inspect-prime-brand-all:
	python3 scripts/inspect_prime_docs.py --all brand/HEADRUSH.md

.PHONY: inspect-prime-brand-all

inspect-prime-comparison-all:
	python3 scripts/inspect_prime_docs.py --all FLAGSHIP_EFFECT_COMPARISON.md

.PHONY: inspect-prime-comparison-all

inspect-prime-state-all:
	python3 scripts/inspect_prime_docs.py --all research-state.json

.PHONY: inspect-prime-state-all

inspect-prime-checklist:
	python3 scripts/inspect_prime_docs.py IMPLEMENTATION_CHECKLIST.md

.PHONY: inspect-prime-checklist

inspect-prime-checklist-all:
	python3 scripts/inspect_prime_docs.py --all IMPLEMENTATION_CHECKLIST.md

.PHONY: inspect-prime-checklist-all

inspect-prime-helper:
	python3 scripts/inspect_source_lines.py scripts/inspect_prime_docs.py 1 120

.PHONY: inspect-prime-helper

inspect-publisher-registration:
	python3 scripts/inspect_prime_docs.py --publisher

.PHONY: inspect-publisher-registration

inspect-publisher-doc-flow:
	python3 scripts/inspect_source_lines.py scripts/publish_isolated_checkpoint.py 560 650

.PHONY: inspect-publisher-doc-flow

inspect-publisher-prepare:
	python3 scripts/inspect_source_lines.py scripts/publish_isolated_checkpoint.py 265 315

.PHONY: inspect-publisher-prepare

inspect-publisher-doc-flow-end:
	python3 scripts/inspect_source_lines.py scripts/publish_isolated_checkpoint.py 647 780

.PHONY: inspect-publisher-doc-flow-end

inspect-publish-targets:
	python3 scripts/inspect_source_lines.py make/publish.mk 430 560

.PHONY: inspect-publish-targets

inspect-publish-rule-names:
	python3 scripts/inspect_prime_docs.py --publish-make

.PHONY: inspect-publish-rule-names

inspect-publish-generic-rules:
	python3 scripts/inspect_source_lines.py make/publish.mk 185 205

.PHONY: inspect-publish-generic-rules

inspect-publish-selector-core:
	python3 scripts/inspect_prime_docs.py --selector-core

.PHONY: inspect-publish-selector-core

inspect-line-selector-module:
	python3 scripts/inspect_prime_docs.py --line-selector-module

.PHONY: inspect-line-selector-module

inspect-line-selector-operations:
	python3 scripts/inspect_source_lines.py scripts/checkpoint_line_selectors.py 1385 1485

.PHONY: inspect-line-selector-operations


.PHONY: plan-prime-v52-manual-audit apply-prime-v52-manual-audit verify-prime-v52-manual-audit
.PHONY: plan-prime-v52-manual-audit-ledger apply-prime-v52-manual-audit-ledger verify-prime-v52-manual-audit-ledger
.PHONY: test-prime-v52-manual-audit record-prime-v52-manual-audit

plan-prime-v52-manual-audit:
	$(PYTHON) scripts/record_prime_v52_manual_audit.py plan

apply-prime-v52-manual-audit:
	$(PYTHON) scripts/record_prime_v52_manual_audit.py apply

verify-prime-v52-manual-audit:
	$(PYTHON) scripts/record_prime_v52_manual_audit.py verify

plan-prime-v52-manual-audit-ledger:
	$(PYTHON) scripts/record_prime_v52_manual_audit.py ledger-plan

apply-prime-v52-manual-audit-ledger:
	$(PYTHON) scripts/record_prime_v52_manual_audit.py ledger-apply

verify-prime-v52-manual-audit-ledger:
	$(PYTHON) scripts/record_prime_v52_manual_audit.py ledger-verify

test-prime-v52-manual-audit:
	$(PYTHON) scripts/record_prime_v52_manual_audit.py test

record-prime-v52-manual-audit: apply-prime-v52-manual-audit

inspect-prime-diff-lines:
	python3 scripts/inspect_prime_diff_lines.py

.PHONY: inspect-prime-diff-lines

inspect-prime-diff-lines-narrow:
	python3 scripts/inspect_prime_diff_lines_narrow.py

.PHONY: inspect-prime-diff-lines-narrow

inspect-prime-diff-script:
	python3 scripts/inspect_source_lines.py scripts/inspect_prime_diff_lines.py 1 80

.PHONY: inspect-prime-diff-script

isolated-headrush-v52-manual-audit-plan:
	python3 scripts/publish_isolated_checkpoint.py plan headrush-v52-manual-audit

.PHONY: isolated-headrush-v52-manual-audit-plan

isolated-headrush-v52-manual-audit-publish:
	python3 scripts/publish_isolated_checkpoint.py publish headrush-v52-manual-audit

.PHONY: isolated-headrush-v52-manual-audit-publish

isolated-fractal-tzf-quantize-revalidation-plan:
	python3 scripts/publish_isolated_checkpoint.py plan fractal-tzf-quantize-revalidation

.PHONY: isolated-fractal-tzf-quantize-revalidation-plan

isolated-fractal-tzf-quantize-revalidation-publish:
	python3 scripts/publish_isolated_checkpoint.py publish fractal-tzf-quantize-revalidation

.PHONY: isolated-fractal-tzf-quantize-revalidation-publish

inspect-xr1-looper:
	python3 scripts/inspect_xr1_checkpoint.py

.PHONY: apply-xr1-half-time-docs
apply-xr1-half-time-docs:
	python3 scripts/apply_xr1_half_time_docs.py

.PHONY: inspect-xr1-looper

update-prime-v52-docs:
	python3 scripts/update_prime_v52_docs.py

.PHONY: update-prime-v52-docs

.PHONY: plan-fractal-diffusor-capacity-checkpoint apply-fractal-diffusor-capacity-checkpoint
plan-fractal-diffusor-capacity-checkpoint:
	$(PYTHON) scripts/record_fractal_diffusor_capacity_checkpoint.py plan

apply-fractal-diffusor-capacity-checkpoint:
	$(PYTHON) scripts/record_fractal_diffusor_capacity_checkpoint.py apply

.PHONY: plan-fractal-formant-expression-checkpoint apply-fractal-formant-expression-checkpoint
plan-fractal-formant-expression-checkpoint:
	$(PYTHON) scripts/record_fractal_formant_expression_checkpoint.py plan

apply-fractal-formant-expression-checkpoint:
	$(PYTHON) scripts/record_fractal_formant_expression_checkpoint.py apply

.PHONY: plan-stadium-dynamics-sidechain-checkpoint apply-stadium-dynamics-sidechain-checkpoint
plan-stadium-dynamics-sidechain-checkpoint:
	$(PYTHON) scripts/record_stadium_dynamics_sidechain_checkpoint.py plan

apply-stadium-dynamics-sidechain-checkpoint:
	$(PYTHON) scripts/record_stadium_dynamics_sidechain_checkpoint.py apply

.PHONY: plan-prime-vocal-guide-checkpoint apply-prime-vocal-guide-checkpoint
plan-prime-vocal-guide-checkpoint:
	$(PYTHON) scripts/record_prime_vocal_guide_checkpoint.py plan

apply-prime-vocal-guide-checkpoint:
	$(PYTHON) scripts/record_prime_vocal_guide_checkpoint.py apply

.PHONY: plan-fractal-lfo1-sync-docs apply-fractal-lfo1-sync-docs
plan-fractal-lfo1-sync-docs:
	$(PYTHON) scripts/update_fractal_lfo1_sync_docs.py plan

apply-fractal-lfo1-sync-docs:
	$(PYTHON) scripts/update_fractal_lfo1_sync_docs.py apply

.PHONY: plan-fractal-lfo1-sync-checkpoint apply-fractal-lfo1-sync-checkpoint
plan-fractal-lfo1-sync-checkpoint:
	$(PYTHON) scripts/record_fractal_lfo1_sync_checkpoint.py plan

apply-fractal-lfo1-sync-checkpoint:
	$(PYTHON) scripts/record_fractal_lfo1_sync_checkpoint.py apply

.PHONY: plan-fender-spring-wet-tone-docs apply-fender-spring-wet-tone-docs verify-fender-spring-wet-tone-docs
plan-fender-spring-wet-tone-docs:
	$(PYTHON) scripts/record_fender_spring_wet_tone_checkpoint.py docs-plan

apply-fender-spring-wet-tone-docs:
	$(PYTHON) scripts/record_fender_spring_wet_tone_checkpoint.py docs-apply

verify-fender-spring-wet-tone-docs:
	$(PYTHON) scripts/record_fender_spring_wet_tone_checkpoint.py docs-verify

.PHONY: plan-fender-spring-wet-tone-ledger apply-fender-spring-wet-tone-ledger verify-fender-spring-wet-tone-ledger
plan-fender-spring-wet-tone-ledger:
	$(PYTHON) scripts/record_fender_spring_wet_tone_checkpoint.py ledger-plan

apply-fender-spring-wet-tone-ledger:
	$(PYTHON) scripts/record_fender_spring_wet_tone_checkpoint.py ledger-apply

verify-fender-spring-wet-tone-ledger:
	$(PYTHON) scripts/record_fender_spring_wet_tone_checkpoint.py ledger-verify

.PHONY: plan-stadium-fast-hard-gate-sidechain-ledger apply-stadium-fast-hard-gate-sidechain-ledger verify-stadium-fast-hard-gate-sidechain-ledger
plan-stadium-fast-hard-gate-sidechain-ledger:
	$(PYTHON) scripts/record_stadium_fast_hard_gate_sidechain_checkpoint.py plan

apply-stadium-fast-hard-gate-sidechain-ledger:
	$(PYTHON) scripts/record_stadium_fast_hard_gate_sidechain_checkpoint.py apply

verify-stadium-fast-hard-gate-sidechain-ledger:
	$(PYTHON) scripts/record_stadium_fast_hard_gate_sidechain_checkpoint.py verify

.PHONY: plan-stadium-noise-gate-sidechain-ledger apply-stadium-noise-gate-sidechain-ledger verify-stadium-noise-gate-sidechain-ledger
plan-stadium-noise-gate-sidechain-ledger:
	$(PYTHON) scripts/record_stadium_noise_gate_sidechain_checkpoint.py plan

apply-stadium-noise-gate-sidechain-ledger:
	$(PYTHON) scripts/record_stadium_noise_gate_sidechain_checkpoint.py apply

verify-stadium-noise-gate-sidechain-ledger:
	$(PYTHON) scripts/record_stadium_noise_gate_sidechain_checkpoint.py verify

.PHONY: plan-stadium-gate-expander-sidechain-ledger apply-stadium-gate-expander-sidechain-ledger verify-stadium-gate-expander-sidechain-ledger
plan-stadium-gate-expander-sidechain-ledger:
	$(PYTHON) scripts/record_stadium_gate_expander_sidechain_checkpoint.py plan $(if $(STADIUM_GATE_EXPANDER_IMPLEMENTATION_COMMIT),--implementation-commit $(STADIUM_GATE_EXPANDER_IMPLEMENTATION_COMMIT),)

apply-stadium-gate-expander-sidechain-ledger:
	$(PYTHON) scripts/record_stadium_gate_expander_sidechain_checkpoint.py apply $(if $(STADIUM_GATE_EXPANDER_IMPLEMENTATION_COMMIT),--implementation-commit $(STADIUM_GATE_EXPANDER_IMPLEMENTATION_COMMIT),)

verify-stadium-gate-expander-sidechain-ledger:
	$(PYTHON) scripts/record_stadium_gate_expander_sidechain_checkpoint.py verify $(if $(STADIUM_GATE_EXPANDER_IMPLEMENTATION_COMMIT),--implementation-commit $(STADIUM_GATE_EXPANDER_IMPLEMENTATION_COMMIT),)

.PHONY: plan-stadium-pedal-compressor-sidechain-ledger apply-stadium-pedal-compressor-sidechain-ledger verify-stadium-pedal-compressor-sidechain-ledger
plan-stadium-pedal-compressor-sidechain-ledger:
	$(PYTHON) scripts/record_stadium_pedal_compressor_sidechain_checkpoint.py plan $(if $(PEDAL_COMPRESSOR_SIDECHAIN_IMPLEMENTATION_COMMIT),--implementation-commit $(PEDAL_COMPRESSOR_SIDECHAIN_IMPLEMENTATION_COMMIT),)

apply-stadium-pedal-compressor-sidechain-ledger:
	$(PYTHON) scripts/record_stadium_pedal_compressor_sidechain_checkpoint.py apply $(if $(PEDAL_COMPRESSOR_SIDECHAIN_IMPLEMENTATION_COMMIT),--implementation-commit $(PEDAL_COMPRESSOR_SIDECHAIN_IMPLEMENTATION_COMMIT),)

verify-stadium-pedal-compressor-sidechain-ledger:
	$(PYTHON) scripts/record_stadium_pedal_compressor_sidechain_checkpoint.py verify $(if $(PEDAL_COMPRESSOR_SIDECHAIN_IMPLEMENTATION_COMMIT),--implementation-commit $(PEDAL_COMPRESSOR_SIDECHAIN_IMPLEMENTATION_COMMIT),)

.PHONY: plan-stadium-optical-compressor-sidechain-ledger apply-stadium-optical-compressor-sidechain-ledger verify-stadium-optical-compressor-sidechain-ledger
plan-stadium-optical-compressor-sidechain-ledger:
	$(PYTHON) scripts/record_stadium_optical_compressor_sidechain_checkpoint.py plan $(if $(OPTICAL_COMPRESSOR_SIDECHAIN_IMPLEMENTATION_COMMIT),--implementation-commit $(OPTICAL_COMPRESSOR_SIDECHAIN_IMPLEMENTATION_COMMIT),)

apply-stadium-optical-compressor-sidechain-ledger:
	$(PYTHON) scripts/record_stadium_optical_compressor_sidechain_checkpoint.py apply $(if $(OPTICAL_COMPRESSOR_SIDECHAIN_IMPLEMENTATION_COMMIT),--implementation-commit $(OPTICAL_COMPRESSOR_SIDECHAIN_IMPLEMENTATION_COMMIT),)

verify-stadium-optical-compressor-sidechain-ledger:
	$(PYTHON) scripts/record_stadium_optical_compressor_sidechain_checkpoint.py verify $(if $(OPTICAL_COMPRESSOR_SIDECHAIN_IMPLEMENTATION_COMMIT),--implementation-commit $(OPTICAL_COMPRESSOR_SIDECHAIN_IMPLEMENTATION_COMMIT),)

.PHONY: plan-stadium-fet-compressor-sidechain-ledger apply-stadium-fet-compressor-sidechain-ledger verify-stadium-fet-compressor-sidechain-ledger
plan-stadium-fet-compressor-sidechain-ledger:
	$(PYTHON) scripts/record_stadium_fet_compressor_sidechain_checkpoint.py plan $(if $(FET_COMPRESSOR_SIDECHAIN_IMPLEMENTATION_COMMIT),--implementation-commit $(FET_COMPRESSOR_SIDECHAIN_IMPLEMENTATION_COMMIT),)

apply-stadium-fet-compressor-sidechain-ledger:
	$(PYTHON) scripts/record_stadium_fet_compressor_sidechain_checkpoint.py apply $(if $(FET_COMPRESSOR_SIDECHAIN_IMPLEMENTATION_COMMIT),--implementation-commit $(FET_COMPRESSOR_SIDECHAIN_IMPLEMENTATION_COMMIT),)

verify-stadium-fet-compressor-sidechain-ledger:
	$(PYTHON) scripts/record_stadium_fet_compressor_sidechain_checkpoint.py verify $(if $(FET_COMPRESSOR_SIDECHAIN_IMPLEMENTATION_COMMIT),--implementation-commit $(FET_COMPRESSOR_SIDECHAIN_IMPLEMENTATION_COMMIT),)

.PHONY: plan-stadium-multiband-compressor-sidechain-ledger apply-stadium-multiband-compressor-sidechain-ledger verify-stadium-multiband-compressor-sidechain-ledger
plan-stadium-multiband-compressor-sidechain-ledger:
	$(PYTHON) scripts/record_multiband_compressor_sidechain_checkpoint.py plan $(if $(MBC_SIDECHAIN_IMPLEMENTATION_COMMIT),--implementation-commit $(MBC_SIDECHAIN_IMPLEMENTATION_COMMIT),)

apply-stadium-multiband-compressor-sidechain-ledger:
	$(PYTHON) scripts/record_multiband_compressor_sidechain_checkpoint.py apply $(if $(MBC_SIDECHAIN_IMPLEMENTATION_COMMIT),--implementation-commit $(MBC_SIDECHAIN_IMPLEMENTATION_COMMIT),)

verify-stadium-multiband-compressor-sidechain-ledger:
	$(PYTHON) scripts/record_multiband_compressor_sidechain_checkpoint.py verify $(if $(MBC_SIDECHAIN_IMPLEMENTATION_COMMIT),--implementation-commit $(MBC_SIDECHAIN_IMPLEMENTATION_COMMIT),)

# HeadRush Prime C-Verb bounded Windows live-host checkpoint.
.PHONY: plan-prime-convolution-wasapi-checkpoint apply-prime-convolution-wasapi-checkpoint
plan-prime-convolution-wasapi-checkpoint:
	$(PYTHON) scripts/record_prime_convolution_wasapi_checkpoint.py plan

apply-prime-convolution-wasapi-checkpoint:
	$(PYTHON) scripts/record_prime_convolution_wasapi_checkpoint.py apply

# Fender Tone Master Pro continuous polyphonic Pedal Shifter checkpoint.
.PHONY: plan-poly-pitch-shifter-checkpoint apply-poly-pitch-shifter-checkpoint verify-poly-pitch-shifter-checkpoint
plan-poly-pitch-shifter-checkpoint:
	$(PYTHON) scripts/record_poly_pitch_shifter_checkpoint.py plan

apply-poly-pitch-shifter-checkpoint:
	$(PYTHON) scripts/record_poly_pitch_shifter_checkpoint.py apply

verify-poly-pitch-shifter-checkpoint:
	$(PYTHON) scripts/record_poly_pitch_shifter_checkpoint.py verify

# Keep current Prime C-Verb platform limits synchronized across comparison docs.
.PHONY: plan-prime-convolution-platform-docs apply-prime-convolution-platform-docs verify-prime-convolution-platform-docs
plan-prime-convolution-platform-docs:
	$(PYTHON) scripts/update_prime_convolution_platform_docs.py plan

apply-prime-convolution-platform-docs:
	$(PYTHON) scripts/update_prime_convolution_platform_docs.py apply

verify-prime-convolution-platform-docs:
	$(PYTHON) scripts/update_prime_convolution_platform_docs.py verify

# Shared browser Project Tap Tempo checkpoint for Standard and Studio Pan Delay.
.PHONY: plan-project-tap-tempo-checkpoint apply-project-tap-tempo-checkpoint verify-project-tap-tempo-checkpoint
plan-project-tap-tempo-checkpoint:
	$(PYTHON) scripts/record_project_tap_tempo_checkpoint.py plan

apply-project-tap-tempo-checkpoint:
	$(PYTHON) scripts/record_project_tap_tempo_checkpoint.py apply

verify-project-tap-tempo-checkpoint:
	$(PYTHON) scripts/record_project_tap_tempo_checkpoint.py verify

# Published Grunt Boost implementation checkpoint and flagship-queue cursor.
.PHONY: plan-grunt-boost-checkpoint apply-grunt-boost-checkpoint verify-grunt-boost-checkpoint
plan-grunt-boost-checkpoint:
	$(PYTHON) scripts/record_grunt_boost_checkpoint.py plan

apply-grunt-boost-checkpoint:
	$(PYTHON) scripts/record_grunt_boost_checkpoint.py apply

verify-grunt-boost-checkpoint:
	$(PYTHON) scripts/record_grunt_boost_checkpoint.py verify

# Stereo Filter All-Pass research and performance documentation.
.PHONY: plan-stereo-filter-allpass-docs apply-stereo-filter-allpass-docs verify-stereo-filter-allpass-docs
plan-stereo-filter-allpass-docs:
	$(PYTHON) scripts/update_stereo_filter_allpass_docs.py plan

apply-stereo-filter-allpass-docs:
	$(PYTHON) scripts/update_stereo_filter_allpass_docs.py apply

verify-stereo-filter-allpass-docs:
	$(PYTHON) scripts/update_stereo_filter_allpass_docs.py verify

# Published Stereo Filter All-Pass research ledger checkpoint.
.PHONY: plan-stereo-filter-allpass-checkpoint apply-stereo-filter-allpass-checkpoint verify-stereo-filter-allpass-checkpoint
plan-stereo-filter-allpass-checkpoint:
	$(PYTHON) scripts/record_stereo_filter_allpass_checkpoint.py plan

apply-stereo-filter-allpass-checkpoint:
	$(PYTHON) scripts/record_stereo_filter_allpass_checkpoint.py apply

verify-stereo-filter-allpass-checkpoint:
	$(PYTHON) scripts/record_stereo_filter_allpass_checkpoint.py verify

# Published Stereo Filter All-Pass LFO research ledger checkpoint.
.PHONY: plan-stereo-filter-allpass-lfo-checkpoint apply-stereo-filter-allpass-lfo-checkpoint verify-stereo-filter-allpass-lfo-checkpoint
plan-stereo-filter-allpass-lfo-checkpoint:
	$(PYTHON) scripts/record_stereo_filter_allpass_lfo_checkpoint.py plan

apply-stereo-filter-allpass-lfo-checkpoint:
	$(PYTHON) scripts/record_stereo_filter_allpass_lfo_checkpoint.py apply

verify-stereo-filter-allpass-lfo-checkpoint:
	$(PYTHON) scripts/record_stereo_filter_allpass_lfo_checkpoint.py verify

# Published Stereo Filter All-Pass Feedback research ledger checkpoint.
.PHONY: plan-stereo-filter-allpass-feedback-checkpoint apply-stereo-filter-allpass-feedback-checkpoint verify-stereo-filter-allpass-feedback-checkpoint
plan-stereo-filter-allpass-feedback-checkpoint:
	$(PYTHON) scripts/record_stereo_filter_allpass_feedback_checkpoint.py plan

apply-stereo-filter-allpass-feedback-checkpoint:
	$(PYTHON) scripts/record_stereo_filter_allpass_feedback_checkpoint.py apply

verify-stereo-filter-allpass-feedback-checkpoint:
	$(PYTHON) scripts/record_stereo_filter_allpass_feedback_checkpoint.py verify

# Stereo Filter LFO Quantize bridge documentation and publication checkpoint.
.PHONY: plan-stereo-filter-lfo-quantize-bridge \
	apply-stereo-filter-lfo-quantize-bridge-docs \
	apply-stereo-filter-lfo-quantize-bridge-state \
	verify-stereo-filter-lfo-quantize-bridge-docs \
	verify-stereo-filter-lfo-quantize-bridge-checkpoint
plan-stereo-filter-lfo-quantize-bridge:
	$(PYTHON) scripts/record_stereo_filter_lfo_quantize_bridge_checkpoint.py plan

apply-stereo-filter-lfo-quantize-bridge-docs:
	$(PYTHON) scripts/record_stereo_filter_lfo_quantize_bridge_checkpoint.py apply-docs

apply-stereo-filter-lfo-quantize-bridge-state:
	$(PYTHON) scripts/record_stereo_filter_lfo_quantize_bridge_checkpoint.py apply-state

verify-stereo-filter-lfo-quantize-bridge-docs:
	$(PYTHON) scripts/record_stereo_filter_lfo_quantize_bridge_checkpoint.py verify-docs

verify-stereo-filter-lfo-quantize-bridge-checkpoint:
	$(PYTHON) scripts/record_stereo_filter_lfo_quantize_bridge_checkpoint.py verify-state

# Fractal Random Filter LFO documentation and publication checkpoint.
.PHONY: plan-fractal-random-filter-checkpoint \
	apply-fractal-random-filter-docs \
	apply-fractal-random-filter-state \
	verify-fractal-random-filter-docs \
	verify-fractal-random-filter-checkpoint
plan-fractal-random-filter-checkpoint:
	$(PYTHON) scripts/record_fractal_random_filter_checkpoint.py plan

apply-fractal-random-filter-docs:
	$(PYTHON) scripts/record_fractal_random_filter_checkpoint.py apply-docs

apply-fractal-random-filter-state:
	$(PYTHON) scripts/record_fractal_random_filter_checkpoint.py apply-state

verify-fractal-random-filter-docs:
	$(PYTHON) scripts/record_fractal_random_filter_checkpoint.py verify-docs

verify-fractal-random-filter-checkpoint:
	$(PYTHON) scripts/record_fractal_random_filter_checkpoint.py verify-state

# Fractal Multi-Delay Echo Drive research ledger and publication checkpoint.
.PHONY: plan-fractal-echo-drive-ledger apply-fractal-echo-drive-ledger \
	verify-fractal-echo-drive-ledger test-fractal-echo-drive-ledger \
	record-published-fractal-echo-drive-ledger
plan-fractal-echo-drive-ledger:
	$(PYTHON) scripts/record_fractal_echo_drive_checkpoint.py plan

apply-fractal-echo-drive-ledger:
	$(PYTHON) scripts/record_fractal_echo_drive_checkpoint.py apply

verify-fractal-echo-drive-ledger:
	$(PYTHON) scripts/record_fractal_echo_drive_checkpoint.py verify

test-fractal-echo-drive-ledger:
	$(PYTHON) scripts/test_fractal_echo_drive_checkpoint.py

record-published-fractal-echo-drive-ledger:
	$(PYTHON) scripts/record_fractal_echo_drive_checkpoint.py record-published $(ECHO_DRIVE_LEDGER_COMMIT)

# Fractal Multi-Delay Kill Dry research ledger and publication checkpoint.
.PHONY: plan-fractal-multi-delay-kill-dry-ledger \
	apply-fractal-multi-delay-kill-dry-ledger \
	verify-fractal-multi-delay-kill-dry-ledger \
	test-fractal-multi-delay-kill-dry-ledger \
	record-published-fractal-multi-delay-kill-dry-ledger
plan-fractal-multi-delay-kill-dry-ledger:
	$(PYTHON) scripts/record_fractal_multi_delay_kill_dry_checkpoint.py plan

apply-fractal-multi-delay-kill-dry-ledger:
	$(PYTHON) scripts/record_fractal_multi_delay_kill_dry_checkpoint.py apply $(KILL_DRY_LEDGER_ELAPSED)

verify-fractal-multi-delay-kill-dry-ledger:
	$(PYTHON) scripts/record_fractal_multi_delay_kill_dry_checkpoint.py verify

test-fractal-multi-delay-kill-dry-ledger:
	$(PYTHON) scripts/test_fractal_multi_delay_kill_dry_checkpoint.py

record-published-fractal-multi-delay-kill-dry-ledger:
	$(PYTHON) scripts/record_fractal_multi_delay_kill_dry_checkpoint.py record-published $(KILL_DRY_LEDGER_COMMIT) $(KILL_DRY_PUBLISH_ELAPSED)

# Fractal Filter LFO waveform implementation ledger and publication check.
.PHONY: plan-fractal-filter-waveforms-checkpoint \
	apply-fractal-filter-waveforms-state \
	verify-fractal-filter-waveforms-checkpoint \
	test-fractal-filter-waveforms-checkpoint
plan-fractal-filter-waveforms-checkpoint:
	$(PYTHON) scripts/record_fractal_filter_waveforms_checkpoint.py plan

apply-fractal-filter-waveforms-state:
	$(PYTHON) scripts/record_fractal_filter_waveforms_checkpoint.py apply-state

verify-fractal-filter-waveforms-checkpoint:
	$(PYTHON) scripts/record_fractal_filter_waveforms_checkpoint.py verify-state

test-fractal-filter-waveforms-checkpoint:
	$(PYTHON) scripts/test_fractal_filter_waveforms_checkpoint.py

# Treble Booster implementation documentation and post-publication ledger.
.PHONY: plan-treble-booster-checkpoint apply-treble-booster-docs \
	verify-treble-booster-docs apply-treble-booster-state \
	verify-treble-booster-checkpoint
plan-treble-booster-checkpoint:
	$(PYTHON) scripts/record_treble_booster_checkpoint.py plan

apply-treble-booster-docs:
	$(PYTHON) scripts/record_treble_booster_checkpoint.py apply-docs

verify-treble-booster-docs:
	$(PYTHON) scripts/record_treble_booster_checkpoint.py verify-docs

apply-treble-booster-state:
	$(PYTHON) scripts/record_treble_booster_checkpoint.py apply-state

verify-treble-booster-checkpoint:
	$(PYTHON) scripts/record_treble_booster_checkpoint.py verify-state

# ToneGrid source-inspired DSP implementation history; independent of the
# active flagship research cursor and its general research queue.
.PHONY: plan-tonegrid-source-adoption-checkpoint \
	apply-tonegrid-source-adoption-checkpoint \
	verify-tonegrid-source-adoption-checkpoint \
	test-tonegrid-source-adoption-checkpoint
plan-tonegrid-source-adoption-checkpoint:
	$(PYTHON) scripts/record_tonegrid_source_adoption_checkpoint.py plan

apply-tonegrid-source-adoption-checkpoint:
	$(PYTHON) scripts/record_tonegrid_source_adoption_checkpoint.py apply

verify-tonegrid-source-adoption-checkpoint:
	$(PYTHON) scripts/record_tonegrid_source_adoption_checkpoint.py verify

test-tonegrid-source-adoption-checkpoint:
	$(PYTHON) scripts/test_tonegrid_source_adoption_checkpoint.py

# Refresh the pinned ToneGrid main effect-gap audit without advancing the
# independent flagship or general research cursors.
.PHONY: plan-tonegrid-current-main-gap-checkpoint \
	apply-tonegrid-current-main-gap-checkpoint \
	verify-tonegrid-current-main-gap-checkpoint \
	test-tonegrid-current-main-gap-checkpoint
plan-tonegrid-current-main-gap-checkpoint:
	$(PYTHON) scripts/record_tonegrid_current_main_gap_checkpoint.py plan

apply-tonegrid-current-main-gap-checkpoint:
	$(PYTHON) scripts/record_tonegrid_current_main_gap_checkpoint.py apply

verify-tonegrid-current-main-gap-checkpoint:
	$(PYTHON) scripts/record_tonegrid_current_main_gap_checkpoint.py verify

test-tonegrid-current-main-gap-checkpoint:
	$(PYTHON) scripts/test_tonegrid_current_main_gap_checkpoint.py

# Record the published final-output correlation meter inspired by pinned main.
.PHONY: plan-tonegrid-correlation-checkpoint \
	apply-tonegrid-correlation-checkpoint \
	verify-tonegrid-correlation-checkpoint \
	test-tonegrid-correlation-checkpoint
plan-tonegrid-correlation-checkpoint:
	$(PYTHON) scripts/record_tonegrid_correlation_checkpoint.py plan

apply-tonegrid-correlation-checkpoint:
	$(PYTHON) scripts/record_tonegrid_correlation_checkpoint.py apply

verify-tonegrid-correlation-checkpoint:
	$(PYTHON) scripts/record_tonegrid_correlation_checkpoint.py verify

test-tonegrid-correlation-checkpoint:
	$(PYTHON) scripts/test_tonegrid_correlation_checkpoint.py

# Guard published Linux/JACK and Windows typed parameter Save As checkpoints.
.PHONY: plan-tonegrid-linux-parameter-edit-checkpoint \
	apply-tonegrid-linux-parameter-edit-checkpoint \
	verify-tonegrid-linux-parameter-edit-checkpoint \
	test-tonegrid-linux-parameter-edit-checkpoint
plan-tonegrid-linux-parameter-edit-checkpoint:
	$(PYTHON) scripts/record_tonegrid_linux_parameter_edit_checkpoint.py plan

apply-tonegrid-linux-parameter-edit-checkpoint:
	$(PYTHON) scripts/record_tonegrid_linux_parameter_edit_checkpoint.py apply

verify-tonegrid-linux-parameter-edit-checkpoint:
	$(PYTHON) scripts/record_tonegrid_linux_parameter_edit_checkpoint.py verify

test-tonegrid-linux-parameter-edit-checkpoint:
	$(PYTHON) scripts/test_tonegrid_linux_parameter_edit_checkpoint.py

.PHONY: plan-tonegrid-windows-parameter-edit-checkpoint \
	apply-tonegrid-windows-parameter-edit-checkpoint \
	verify-tonegrid-windows-parameter-edit-checkpoint \
	test-tonegrid-windows-parameter-edit-checkpoint
plan-tonegrid-windows-parameter-edit-checkpoint:
	$(PYTHON) scripts/record_tonegrid_windows_parameter_edit_checkpoint.py plan

apply-tonegrid-windows-parameter-edit-checkpoint:
	$(PYTHON) scripts/record_tonegrid_windows_parameter_edit_checkpoint.py apply

verify-tonegrid-windows-parameter-edit-checkpoint:
	$(PYTHON) scripts/record_tonegrid_windows_parameter_edit_checkpoint.py verify

test-tonegrid-windows-parameter-edit-checkpoint:
	$(PYTHON) scripts/test_tonegrid_windows_parameter_edit_checkpoint.py

# ToneGrid TRI-DRIVE source bounds audit.
.PHONY: plan-tonegrid-tridrive-bounds-checkpoint \
	apply-tonegrid-tridrive-bounds-checkpoint \
	verify-tonegrid-tridrive-bounds-checkpoint \
	test-tonegrid-tridrive-bounds-checkpoint
plan-tonegrid-tridrive-bounds-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_bounds_checkpoint.py plan

apply-tonegrid-tridrive-bounds-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_bounds_checkpoint.py apply

verify-tonegrid-tridrive-bounds-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_bounds_checkpoint.py verify

test-tonegrid-tridrive-bounds-checkpoint:
	$(PYTHON) scripts/test_tonegrid_tridrive_bounds_checkpoint.py

.PHONY: plan-tonegrid-output-ceiling-decision apply-tonegrid-output-ceiling-decision verify-tonegrid-output-ceiling-decision test-tonegrid-output-ceiling-decision
plan-tonegrid-output-ceiling-decision:
	$(PYTHON) scripts/record_tonegrid_output_ceiling_decision.py plan

apply-tonegrid-output-ceiling-decision:
	$(PYTHON) scripts/record_tonegrid_output_ceiling_decision.py apply

verify-tonegrid-output-ceiling-decision:
	$(PYTHON) scripts/record_tonegrid_output_ceiling_decision.py verify

test-tonegrid-output-ceiling-decision:
	$(PYTHON) scripts/test_tonegrid_output_ceiling_decision.py

# Reconcile the source-wide ToneGrid status with already-published features.
.PHONY: plan-tonegrid-status-refresh apply-tonegrid-status-refresh \
	verify-tonegrid-status-refresh test-tonegrid-status-refresh
plan-tonegrid-status-refresh:
	$(PYTHON) scripts/record_tonegrid_status_refresh.py plan

apply-tonegrid-status-refresh:
	$(PYTHON) scripts/record_tonegrid_status_refresh.py apply

verify-tonegrid-status-refresh:
	$(PYTHON) scripts/record_tonegrid_status_refresh.py verify

test-tonegrid-status-refresh:
	$(PYTHON) scripts/test_tonegrid_status_refresh.py

# Record the partial, independently authored ToneGrid TRI-DRIVE native core.
.PHONY: plan-tonegrid-tridrive-core-checkpoint \
	apply-tonegrid-tridrive-core-checkpoint \
	verify-tonegrid-tridrive-core-checkpoint \
	test-tonegrid-tridrive-core-checkpoint
plan-tonegrid-tridrive-core-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_core_checkpoint.py plan

apply-tonegrid-tridrive-core-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_core_checkpoint.py apply

verify-tonegrid-tridrive-core-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_core_checkpoint.py verify

test-tonegrid-tridrive-core-checkpoint:
	$(PYTHON) scripts/test_tonegrid_tridrive_core_checkpoint.py

# Record the published ThreeBandDrive Windows live-host route.
.PHONY: plan-tonegrid-tridrive-windows-checkpoint \
	apply-tonegrid-tridrive-windows-checkpoint \
	verify-tonegrid-tridrive-windows-checkpoint \
	test-tonegrid-tridrive-windows-checkpoint
plan-tonegrid-tridrive-windows-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_windows_checkpoint.py plan

apply-tonegrid-tridrive-windows-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_windows_checkpoint.py apply

verify-tonegrid-tridrive-windows-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_windows_checkpoint.py verify

test-tonegrid-tridrive-windows-checkpoint:
	$(PYTHON) scripts/test_tonegrid_tridrive_windows_checkpoint.py

# Record the published ThreeBandDrive browser/WASM picker route.
.PHONY: plan-tonegrid-tridrive-browser-checkpoint \
	apply-tonegrid-tridrive-browser-checkpoint \
	verify-tonegrid-tridrive-browser-checkpoint \
	test-tonegrid-tridrive-browser-checkpoint
plan-tonegrid-tridrive-browser-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_browser_checkpoint.py plan

apply-tonegrid-tridrive-browser-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_browser_checkpoint.py apply

verify-tonegrid-tridrive-browser-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_browser_checkpoint.py verify

test-tonegrid-tridrive-browser-checkpoint:
	$(PYTHON) scripts/test_tonegrid_tridrive_browser_checkpoint.py

# Record the published ThreeBandDrive native-preset and browser-scene state.
.PHONY: plan-tonegrid-tridrive-persistence-checkpoint \
	apply-tonegrid-tridrive-persistence-checkpoint \
	verify-tonegrid-tridrive-persistence-checkpoint \
	test-tonegrid-tridrive-persistence-checkpoint
plan-tonegrid-tridrive-persistence-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_persistence_checkpoint.py plan

apply-tonegrid-tridrive-persistence-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_persistence_checkpoint.py apply

verify-tonegrid-tridrive-persistence-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_persistence_checkpoint.py verify

test-tonegrid-tridrive-persistence-checkpoint:
	$(PYTHON) scripts/test_tonegrid_tridrive_persistence_checkpoint.py

# Record tested, project-authored TRI-DRIVE-inspired Mid/High voice modes.
.PHONY: plan-tonegrid-tridrive-modes-checkpoint \
	apply-tonegrid-tridrive-modes-checkpoint \
	verify-tonegrid-tridrive-modes-checkpoint \
	test-tonegrid-tridrive-modes-checkpoint
plan-tonegrid-tridrive-modes-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_modes_checkpoint.py plan

apply-tonegrid-tridrive-modes-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_modes_checkpoint.py apply

verify-tonegrid-tridrive-modes-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_modes_checkpoint.py verify

test-tonegrid-tridrive-modes-checkpoint:
	$(PYTHON) scripts/test_tonegrid_tridrive_modes_checkpoint.py

# Record the measured, aligned ThreeBandDrive 4x processing checkpoint.
.PHONY: plan-tonegrid-tridrive-oversampling-checkpoint \
	apply-tonegrid-tridrive-oversampling-checkpoint \
	verify-tonegrid-tridrive-oversampling-checkpoint \
	test-tonegrid-tridrive-oversampling-checkpoint
plan-tonegrid-tridrive-oversampling-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_oversampling_checkpoint.py plan

apply-tonegrid-tridrive-oversampling-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_oversampling_checkpoint.py apply

verify-tonegrid-tridrive-oversampling-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_oversampling_checkpoint.py verify

test-tonegrid-tridrive-oversampling-checkpoint:
	$(PYTHON) scripts/test_tonegrid_tridrive_oversampling_checkpoint.py

# Record the published native ThreeBandDrive bounded custom-FIR core.
.PHONY: plan-tonegrid-tridrive-fir-checkpoint \
	apply-tonegrid-tridrive-fir-checkpoint \
	verify-tonegrid-tridrive-fir-checkpoint \
	test-tonegrid-tridrive-fir-checkpoint
plan-tonegrid-tridrive-fir-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_fir_checkpoint.py plan

apply-tonegrid-tridrive-fir-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_fir_checkpoint.py apply

verify-tonegrid-tridrive-fir-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_fir_checkpoint.py verify

test-tonegrid-tridrive-fir-checkpoint:
	$(PYTHON) scripts/test_tonegrid_tridrive_fir_checkpoint.py

# Record persisted native ThreeBandDrive custom cabinet FIR stage v2.
.PHONY: plan-tonegrid-tridrive-native-fir-preset-checkpoint \
	apply-tonegrid-tridrive-native-fir-preset-checkpoint \
	verify-tonegrid-tridrive-native-fir-preset-checkpoint \
	test-tonegrid-tridrive-native-fir-preset-checkpoint
plan-tonegrid-tridrive-native-fir-preset-checkpoint:
	$(PYTHON) scripts/record_three_band_drive_native_fir_preset_checkpoint.py plan

apply-tonegrid-tridrive-native-fir-preset-checkpoint:
	$(PYTHON) scripts/record_three_band_drive_native_fir_preset_checkpoint.py apply

verify-tonegrid-tridrive-native-fir-preset-checkpoint:
	$(PYTHON) scripts/record_three_band_drive_native_fir_preset_checkpoint.py verify

test-tonegrid-tridrive-native-fir-preset-checkpoint:
	$(PYTHON) scripts/test_three_band_drive_native_fir_preset_checkpoint.py

# Record the published offline Linux/Windows FIR WAV-to-preset authoring route.
.PHONY: plan-tonegrid-tridrive-fir-authoring-checkpoint \
	apply-tonegrid-tridrive-fir-authoring-checkpoint \
	verify-tonegrid-tridrive-fir-authoring-checkpoint \
	test-tonegrid-tridrive-fir-authoring-checkpoint
TRIDRIVE_FIR_AUTHORING_COMMIT ?=
plan-tonegrid-tridrive-fir-authoring-checkpoint:
	$(PYTHON) scripts/record_three_band_drive_fir_authoring_checkpoint.py plan \
		--implementation-commit $(TRIDRIVE_FIR_AUTHORING_COMMIT)

apply-tonegrid-tridrive-fir-authoring-checkpoint:
	$(PYTHON) scripts/record_three_band_drive_fir_authoring_checkpoint.py apply \
		--implementation-commit $(TRIDRIVE_FIR_AUTHORING_COMMIT)

verify-tonegrid-tridrive-fir-authoring-checkpoint:
	$(PYTHON) scripts/record_three_band_drive_fir_authoring_checkpoint.py verify \
		--implementation-commit $(TRIDRIVE_FIR_AUTHORING_COMMIT)

test-tonegrid-tridrive-fir-authoring-checkpoint:
	$(PYTHON) scripts/test_three_band_drive_fir_authoring_checkpoint.py

# Record the published browser WAV-to-preset authoring route.
.PHONY: plan-tonegrid-tridrive-browser-fir-authoring-checkpoint \
	apply-tonegrid-tridrive-browser-fir-authoring-checkpoint \
	verify-tonegrid-tridrive-browser-fir-authoring-checkpoint \
	test-tonegrid-tridrive-browser-fir-authoring-checkpoint
TRIDRIVE_BROWSER_FIR_AUTHORING_COMMIT ?=
plan-tonegrid-tridrive-browser-fir-authoring-checkpoint:
	$(PYTHON) scripts/record_three_band_drive_browser_fir_authoring_checkpoint.py plan \
		--implementation-commit $(TRIDRIVE_BROWSER_FIR_AUTHORING_COMMIT)

apply-tonegrid-tridrive-browser-fir-authoring-checkpoint:
	$(PYTHON) scripts/record_three_band_drive_browser_fir_authoring_checkpoint.py apply \
		--implementation-commit $(TRIDRIVE_BROWSER_FIR_AUTHORING_COMMIT)

verify-tonegrid-tridrive-browser-fir-authoring-checkpoint:
	$(PYTHON) scripts/record_three_band_drive_browser_fir_authoring_checkpoint.py verify \
		--implementation-commit $(TRIDRIVE_BROWSER_FIR_AUTHORING_COMMIT)

test-tonegrid-tridrive-browser-fir-authoring-checkpoint:
	$(PYTHON) scripts/test_three_band_drive_browser_fir_authoring_checkpoint.py

# Record the published FIR phase-alignment limits evaluation.
.PHONY: plan-tonegrid-tridrive-phase-alignment-audit \
	apply-tonegrid-tridrive-phase-alignment-audit \
	verify-tonegrid-tridrive-phase-alignment-audit \
	test-tonegrid-tridrive-phase-alignment-audit
TRIDRIVE_PHASE_ALIGNMENT_AUDIT_COMMIT ?=
plan-tonegrid-tridrive-phase-alignment-audit:
	$(PYTHON) scripts/record_three_band_drive_phase_alignment_audit.py plan \
		--audit-commit $(TRIDRIVE_PHASE_ALIGNMENT_AUDIT_COMMIT)

apply-tonegrid-tridrive-phase-alignment-audit:
	$(PYTHON) scripts/record_three_band_drive_phase_alignment_audit.py apply \
		--audit-commit $(TRIDRIVE_PHASE_ALIGNMENT_AUDIT_COMMIT)

verify-tonegrid-tridrive-phase-alignment-audit:
	$(PYTHON) scripts/record_three_band_drive_phase_alignment_audit.py verify \
		--audit-commit $(TRIDRIVE_PHASE_ALIGNMENT_AUDIT_COMMIT)

test-tonegrid-tridrive-phase-alignment-audit:
	$(PYTHON) scripts/test_three_band_drive_phase_alignment_audit.py

# Record the independently implemented TRI-DRIVE-inspired seven-band EQ.
.PHONY: plan-tonegrid-tridrive-post-eq-checkpoint \
	apply-tonegrid-tridrive-post-eq-checkpoint \
	verify-tonegrid-tridrive-post-eq-checkpoint \
	test-tonegrid-tridrive-post-eq-checkpoint
TONEGRID_TRIDRIVE_POST_EQ_COMMIT ?=
plan-tonegrid-tridrive-post-eq-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_post_eq_checkpoint.py plan --implementation-commit "$(TONEGRID_TRIDRIVE_POST_EQ_COMMIT)"

apply-tonegrid-tridrive-post-eq-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_post_eq_checkpoint.py apply --implementation-commit "$(TONEGRID_TRIDRIVE_POST_EQ_COMMIT)"

verify-tonegrid-tridrive-post-eq-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tridrive_post_eq_checkpoint.py verify --implementation-commit "$(TONEGRID_TRIDRIVE_POST_EQ_COMMIT)"

test-tonegrid-tridrive-post-eq-checkpoint:
	$(PYTHON) scripts/test_tonegrid_tridrive_post_eq_checkpoint.py

# Local LEARN notebook publication ledger; does not advance the independent
# flagship checkpoint, cursors, or general research queue.
.PHONY: plan-tonegrid-learn-notebook-checkpoint \
	apply-tonegrid-learn-notebook-checkpoint \
	verify-tonegrid-learn-notebook-checkpoint \
	test-tonegrid-learn-notebook-checkpoint
plan-tonegrid-learn-notebook-checkpoint:
	$(PYTHON) scripts/record_tonegrid_learn_notebook_checkpoint.py plan

apply-tonegrid-learn-notebook-checkpoint:
	$(PYTHON) scripts/record_tonegrid_learn_notebook_checkpoint.py apply

verify-tonegrid-learn-notebook-checkpoint:
	$(PYTHON) scripts/record_tonegrid_learn_notebook_checkpoint.py verify

test-tonegrid-learn-notebook-checkpoint:
	$(PYTHON) scripts/test_tonegrid_learn_notebook_checkpoint.py

# Local-only JAM player publication ledger; preserves the research queues and cursors.
.PHONY: plan-tonegrid-jam-tracks-checkpoint \
	apply-tonegrid-jam-tracks-checkpoint \
	verify-tonegrid-jam-tracks-checkpoint \
	test-tonegrid-jam-tracks-checkpoint
plan-tonegrid-jam-tracks-checkpoint:
	$(PYTHON) scripts/record_tonegrid_jam_tracks_checkpoint.py plan

apply-tonegrid-jam-tracks-checkpoint:
	$(PYTHON) scripts/record_tonegrid_jam_tracks_checkpoint.py apply

verify-tonegrid-jam-tracks-checkpoint:
	$(PYTHON) scripts/record_tonegrid_jam_tracks_checkpoint.py verify

test-tonegrid-jam-tracks-checkpoint:
	$(PYTHON) scripts/test_tonegrid_jam_tracks_checkpoint.py

# Append-only ledger for the project-authored local JAM metadata catalogue.
.PHONY: plan-tonegrid-jam-catalogue-checkpoint \
	apply-tonegrid-jam-catalogue-checkpoint \
	verify-tonegrid-jam-catalogue-checkpoint \
	test-tonegrid-jam-catalogue-checkpoint
plan-tonegrid-jam-catalogue-checkpoint:
	$(PYTHON) scripts/record_tonegrid_jam_catalogue_checkpoint.py plan

apply-tonegrid-jam-catalogue-checkpoint:
	$(PYTHON) scripts/record_tonegrid_jam_catalogue_checkpoint.py apply

verify-tonegrid-jam-catalogue-checkpoint:
	$(PYTHON) scripts/record_tonegrid_jam_catalogue_checkpoint.py verify

test-tonegrid-jam-catalogue-checkpoint:
	$(PYTHON) scripts/test_tonegrid_jam_catalogue_checkpoint.py

# Append-only ledger and stale-roadmap reconciliation for the RECORD backing lane.
.PHONY: plan-tonegrid-session-backing-checkpoint \
	apply-tonegrid-session-backing-checkpoint \
	verify-tonegrid-session-backing-checkpoint \
	test-tonegrid-session-backing-checkpoint
plan-tonegrid-session-backing-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_backing_checkpoint.py plan

apply-tonegrid-session-backing-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_backing_checkpoint.py apply

verify-tonegrid-session-backing-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_backing_checkpoint.py verify

test-tonegrid-session-backing-checkpoint:
	$(PYTHON) scripts/test_tonegrid_session_backing_checkpoint.py

# Pinned-source pedal-slot and output-DSP crosswalk; preserves the independent
# flagship checkpoint, both research cursors, and the general research queue.
.PHONY: plan-tonegrid-source-crosswalk-checkpoint \
	apply-tonegrid-source-crosswalk-checkpoint \
	verify-tonegrid-source-crosswalk-checkpoint \
	test-tonegrid-source-crosswalk-checkpoint
plan-tonegrid-source-crosswalk-checkpoint:
	$(PYTHON) scripts/record_tonegrid_source_crosswalk_checkpoint.py plan

apply-tonegrid-source-crosswalk-checkpoint:
	$(PYTHON) scripts/record_tonegrid_source_crosswalk_checkpoint.py apply

verify-tonegrid-source-crosswalk-checkpoint:
	$(PYTHON) scripts/record_tonegrid_source_crosswalk_checkpoint.py verify

test-tonegrid-source-crosswalk-checkpoint:
	$(PYTHON) scripts/test_tonegrid_source_crosswalk_checkpoint.py

# Source-qualified Zoom B1on/B1Xon effect-list checkpoint.
.PHONY: plan-zoom-b1on-source-checkpoint apply-zoom-b1on-source-checkpoint verify-zoom-b1on-source-checkpoint
plan-zoom-b1on-source-checkpoint:
	$(PYTHON) scripts/record_zoom_b1on_source_checkpoint.py plan

apply-zoom-b1on-source-checkpoint:
	$(PYTHON) scripts/record_zoom_b1on_source_checkpoint.py apply

verify-zoom-b1on-source-checkpoint:
	$(PYTHON) scripts/record_zoom_b1on_source_checkpoint.py verify

# Source-qualified Zoom B1on/B1Xon role-to-project crosswalk checkpoint.
.PHONY: plan-zoom-b1on-role-crosswalk-checkpoint apply-zoom-b1on-role-crosswalk-checkpoint verify-zoom-b1on-role-crosswalk-checkpoint
plan-zoom-b1on-role-crosswalk-checkpoint:
	$(PYTHON) scripts/record_zoom_b1on_role_crosswalk_checkpoint.py plan

apply-zoom-b1on-role-crosswalk-checkpoint:
	$(PYTHON) scripts/record_zoom_b1on_role_crosswalk_checkpoint.py apply

verify-zoom-b1on-role-crosswalk-checkpoint:
	$(PYTHON) scripts/record_zoom_b1on_role_crosswalk_checkpoint.py verify

# Project-authored Mono Guitar Synth PWM checkpoint.
.PHONY: plan-mono-guitar-synth-pwm-checkpoint apply-mono-guitar-synth-pwm-checkpoint verify-mono-guitar-synth-pwm-checkpoint test-mono-guitar-synth-pwm-checkpoint
plan-mono-guitar-synth-pwm-checkpoint:
	$(PYTHON) scripts/record_mono_guitar_synth_pwm_checkpoint.py plan

apply-mono-guitar-synth-pwm-checkpoint:
	$(PYTHON) scripts/record_mono_guitar_synth_pwm_checkpoint.py apply

verify-mono-guitar-synth-pwm-checkpoint:
	$(PYTHON) scripts/record_mono_guitar_synth_pwm_checkpoint.py verify

test-mono-guitar-synth-pwm-checkpoint:
	$(PYTHON) scripts/record_mono_guitar_synth_pwm_checkpoint.py test

# Project-authored Mono Guitar Synth additive-organ functional checkpoint.
.PHONY: plan-mono-guitar-synth-organ-checkpoint apply-mono-guitar-synth-organ-checkpoint verify-mono-guitar-synth-organ-checkpoint test-mono-guitar-synth-organ-checkpoint
plan-mono-guitar-synth-organ-checkpoint:
	$(PYTHON) scripts/record_mono_guitar_synth_organ_checkpoint.py plan

apply-mono-guitar-synth-organ-checkpoint:
	$(PYTHON) scripts/record_mono_guitar_synth_organ_checkpoint.py apply

verify-mono-guitar-synth-organ-checkpoint:
	$(PYTHON) scripts/record_mono_guitar_synth_organ_checkpoint.py verify

test-mono-guitar-synth-organ-checkpoint:
	$(PYTHON) scripts/record_mono_guitar_synth_organ_checkpoint.py test

# Project-authored Bass Attack Softener native preset/graph checkpoint.
.PHONY: plan-bass-attack-softener-native-checkpoint apply-bass-attack-softener-native-checkpoint verify-bass-attack-softener-native-checkpoint test-bass-attack-softener-native-checkpoint
plan-bass-attack-softener-native-checkpoint:
	$(PYTHON) scripts/record_bass_attack_softener_native_checkpoint.py plan

apply-bass-attack-softener-native-checkpoint:
	$(PYTHON) scripts/record_bass_attack_softener_native_checkpoint.py apply

verify-bass-attack-softener-native-checkpoint:
	$(PYTHON) scripts/record_bass_attack_softener_native_checkpoint.py verify

test-bass-attack-softener-native-checkpoint:
	$(PYTHON) scripts/record_bass_attack_softener_native_checkpoint.py test
	$(PYTHON) scripts/test_bass_attack_softener_native_checkpoint.py

# Project-authored Bass Attack Softener browser scene/preset/share checkpoint.
.PHONY: plan-bass-attack-softener-browser-persistence-checkpoint apply-bass-attack-softener-browser-persistence-checkpoint verify-bass-attack-softener-browser-persistence-checkpoint test-bass-attack-softener-browser-persistence-checkpoint
plan-bass-attack-softener-browser-persistence-checkpoint:
	$(PYTHON) scripts/record_bass_attack_softener_browser_persistence_checkpoint.py plan

apply-bass-attack-softener-browser-persistence-checkpoint:
	$(PYTHON) scripts/record_bass_attack_softener_browser_persistence_checkpoint.py apply

verify-bass-attack-softener-browser-persistence-checkpoint:
	$(PYTHON) scripts/record_bass_attack_softener_browser_persistence_checkpoint.py verify

test-bass-attack-softener-browser-persistence-checkpoint:
	$(PYTHON) scripts/record_bass_attack_softener_browser_persistence_checkpoint.py test
	$(PYTHON) scripts/test_bass_attack_softener_browser_persistence_checkpoint.py

# Browser native-preset stage ordering within the existing Worklet passes.
.PHONY: plan-browser-preset-stage-order-checkpoint apply-browser-preset-stage-order-checkpoint verify-browser-preset-stage-order-checkpoint test-browser-preset-stage-order-checkpoint
plan-browser-preset-stage-order-checkpoint:
	$(PYTHON) scripts/record_browser_preset_stage_order_checkpoint.py plan

apply-browser-preset-stage-order-checkpoint:
	$(PYTHON) scripts/record_browser_preset_stage_order_checkpoint.py apply

verify-browser-preset-stage-order-checkpoint:
	$(PYTHON) scripts/record_browser_preset_stage_order_checkpoint.py verify

test-browser-preset-stage-order-checkpoint:
	$(PYTHON) scripts/record_browser_preset_stage_order_checkpoint.py test

# Plex Matrix Delay browser/native preset and scene recall checkpoint.
.PHONY: plan-plex-matrix-preset-checkpoint apply-plex-matrix-preset-checkpoint verify-plex-matrix-preset-checkpoint test-plex-matrix-preset-checkpoint
plan-plex-matrix-preset-checkpoint:
	$(PYTHON) scripts/record_plex_matrix_preset_checkpoint.py plan

apply-plex-matrix-preset-checkpoint:
	$(PYTHON) scripts/record_plex_matrix_preset_checkpoint.py apply

verify-plex-matrix-preset-checkpoint:
	$(PYTHON) scripts/record_plex_matrix_preset_checkpoint.py verify

test-plex-matrix-preset-checkpoint:
	$(PYTHON) scripts/record_plex_matrix_preset_checkpoint.py test

# Browser Poly Pitch preset and scene recall checkpoint.
.PHONY: plan-poly-pitch-preset-checkpoint apply-poly-pitch-preset-checkpoint verify-poly-pitch-preset-checkpoint test-poly-pitch-preset-checkpoint
plan-poly-pitch-preset-checkpoint:
	$(PYTHON) scripts/record_poly_pitch_preset_checkpoint.py plan

apply-poly-pitch-preset-checkpoint:
	$(PYTHON) scripts/record_poly_pitch_preset_checkpoint.py apply

verify-poly-pitch-preset-checkpoint:
	$(PYTHON) scripts/record_poly_pitch_preset_checkpoint.py verify

test-poly-pitch-preset-checkpoint:
	$(PYTHON) scripts/record_poly_pitch_preset_checkpoint.py test

# Browser Mono Guitar Synth v3 Save rig and portable state checkpoint.
.PHONY: plan-monosynth-save-rig-checkpoint apply-monosynth-save-rig-checkpoint verify-monosynth-save-rig-checkpoint test-monosynth-save-rig-checkpoint
plan-monosynth-save-rig-checkpoint:
	$(PYTHON) scripts/record_monosynth_save_rig_checkpoint.py plan

apply-monosynth-save-rig-checkpoint:
	$(PYTHON) scripts/record_monosynth_save_rig_checkpoint.py apply

verify-monosynth-save-rig-checkpoint:
	$(PYTHON) scripts/record_monosynth_save_rig_checkpoint.py verify

test-monosynth-save-rig-checkpoint:
	$(PYTHON) scripts/record_monosynth_save_rig_checkpoint.py test

# Project-authored Bass Attack Softener offline CLI checkpoint.
.PHONY: plan-bass-attack-softener-cli-checkpoint apply-bass-attack-softener-cli-checkpoint verify-bass-attack-softener-cli-checkpoint test-bass-attack-softener-cli-checkpoint
plan-bass-attack-softener-cli-checkpoint:
	$(PYTHON) scripts/record_bass_attack_softener_cli_checkpoint.py plan

apply-bass-attack-softener-cli-checkpoint:
	$(PYTHON) scripts/record_bass_attack_softener_cli_checkpoint.py apply

verify-bass-attack-softener-cli-checkpoint:
	$(PYTHON) scripts/record_bass_attack_softener_cli_checkpoint.py verify

test-bass-attack-softener-cli-checkpoint:
	$(PYTHON) scripts/record_bass_attack_softener_cli_checkpoint.py test
	$(PYTHON) scripts/test_bass_attack_softener_cli_checkpoint.py

# Project-authored Bass Attack Softener Windows live-host checkpoint.
.PHONY: plan-bass-attack-softener-windows-checkpoint apply-bass-attack-softener-windows-checkpoint verify-bass-attack-softener-windows-checkpoint test-bass-attack-softener-windows-checkpoint
plan-bass-attack-softener-windows-checkpoint:
	$(PYTHON) scripts/record_bass_attack_softener_windows_checkpoint.py plan

apply-bass-attack-softener-windows-checkpoint:
	$(PYTHON) scripts/record_bass_attack_softener_windows_checkpoint.py apply

verify-bass-attack-softener-windows-checkpoint:
	$(PYTHON) scripts/record_bass_attack_softener_windows_checkpoint.py verify

test-bass-attack-softener-windows-checkpoint:
	$(PYTHON) scripts/record_bass_attack_softener_windows_checkpoint.py test
	$(PYTHON) scripts/test_bass_attack_softener_windows_checkpoint.py

# Project-authored Pick Burst implementation and research checkpoint.
.PHONY: plan-pick-burst-checkpoint apply-pick-burst-checkpoint verify-pick-burst-checkpoint test-pick-burst-checkpoint
plan-pick-burst-checkpoint:
	$(PYTHON) scripts/record_pick_burst_checkpoint.py plan

apply-pick-burst-checkpoint:
	$(PYTHON) scripts/record_pick_burst_checkpoint.py apply

verify-pick-burst-checkpoint:
	$(PYTHON) scripts/record_pick_burst_checkpoint.py verify

test-pick-burst-checkpoint:
	$(PYTHON) scripts/record_pick_burst_checkpoint.py test

# Project-authored Mono Guitar Synth native/browser saved-state checkpoint.
.PHONY: plan-mono-guitar-synth-persistence-checkpoint apply-mono-guitar-synth-persistence-checkpoint verify-mono-guitar-synth-persistence-checkpoint test-mono-guitar-synth-persistence-checkpoint
plan-mono-guitar-synth-persistence-checkpoint:
	$(PYTHON) scripts/record_mono_guitar_synth_persistence_checkpoint.py plan

apply-mono-guitar-synth-persistence-checkpoint:
	$(PYTHON) scripts/record_mono_guitar_synth_persistence_checkpoint.py apply

verify-mono-guitar-synth-persistence-checkpoint:
	$(PYTHON) scripts/record_mono_guitar_synth_persistence_checkpoint.py verify

test-mono-guitar-synth-persistence-checkpoint:
	$(PYTHON) scripts/record_mono_guitar_synth_persistence_checkpoint.py test

# Published Celestial Reverb browser Save Rig persistence checkpoint.
.PHONY: plan-celestial-reverb-save-rig-checkpoint apply-celestial-reverb-save-rig-checkpoint verify-celestial-reverb-save-rig-checkpoint test-celestial-reverb-save-rig-checkpoint
plan-celestial-reverb-save-rig-checkpoint:
	$(PYTHON) scripts/record_celestial_reverb_save_rig_checkpoint.py plan

apply-celestial-reverb-save-rig-checkpoint:
	$(PYTHON) scripts/record_celestial_reverb_save_rig_checkpoint.py apply

verify-celestial-reverb-save-rig-checkpoint:
	$(PYTHON) scripts/record_celestial_reverb_save_rig_checkpoint.py verify

test-celestial-reverb-save-rig-checkpoint:
	$(PYTHON) scripts/record_celestial_reverb_save_rig_checkpoint.py test

# Browser Note Generator Save Rig, scene and local Play review checkpoint.
.PHONY: plan-note-generator-ui-checkpoint apply-note-generator-ui-checkpoint verify-note-generator-ui-checkpoint test-note-generator-ui-checkpoint
plan-note-generator-ui-checkpoint:
	$(PYTHON) scripts/record_note_generator_ui_checkpoint.py plan

apply-note-generator-ui-checkpoint:
	$(PYTHON) scripts/record_note_generator_ui_checkpoint.py apply

verify-note-generator-ui-checkpoint:
	$(PYTHON) scripts/record_note_generator_ui_checkpoint.py verify

test-note-generator-ui-checkpoint:
	$(PYTHON) scripts/record_note_generator_ui_checkpoint.py test

# Phone-width browser local-audio, output and Play/Stop UI review checkpoint.
.PHONY: plan-source-mobile-ui-checkpoint apply-source-mobile-ui-checkpoint verify-source-mobile-ui-checkpoint test-source-mobile-ui-checkpoint
plan-source-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_source_mobile_ui_checkpoint.py plan

apply-source-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_source_mobile_ui_checkpoint.py apply

verify-source-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_source_mobile_ui_checkpoint.py verify

test-source-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_source_mobile_ui_checkpoint.py test

# Phone-width browser rig and effect discovery review checkpoint.
.PHONY: plan-effect-discovery-mobile-ui-checkpoint apply-effect-discovery-mobile-ui-checkpoint verify-effect-discovery-mobile-ui-checkpoint test-effect-discovery-mobile-ui-checkpoint
plan-effect-discovery-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_effect_discovery_mobile_ui_checkpoint.py plan

apply-effect-discovery-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_effect_discovery_mobile_ui_checkpoint.py apply

verify-effect-discovery-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_effect_discovery_mobile_ui_checkpoint.py verify

test-effect-discovery-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_effect_discovery_mobile_ui_checkpoint.py test

# Phone-width browser keyboard path from effect discovery into a live-rig editor.
.PHONY: plan-rig-keyboard-edit-mobile-ui-checkpoint apply-rig-keyboard-edit-mobile-ui-checkpoint verify-rig-keyboard-edit-mobile-ui-checkpoint test-rig-keyboard-edit-mobile-ui-checkpoint
plan-rig-keyboard-edit-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_rig_keyboard_edit_mobile_ui_checkpoint.py plan

apply-rig-keyboard-edit-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_rig_keyboard_edit_mobile_ui_checkpoint.py apply

verify-rig-keyboard-edit-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_rig_keyboard_edit_mobile_ui_checkpoint.py verify

test-rig-keyboard-edit-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_rig_keyboard_edit_mobile_ui_checkpoint.py test

.PHONY: plan-rig-keyboard-bypass-mobile-ui-checkpoint apply-rig-keyboard-bypass-mobile-ui-checkpoint verify-rig-keyboard-bypass-mobile-ui-checkpoint test-rig-keyboard-bypass-mobile-ui-checkpoint
plan-rig-keyboard-bypass-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_rig_keyboard_bypass_mobile_ui_checkpoint.py plan

apply-rig-keyboard-bypass-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_rig_keyboard_bypass_mobile_ui_checkpoint.py apply

verify-rig-keyboard-bypass-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_rig_keyboard_bypass_mobile_ui_checkpoint.py verify

test-rig-keyboard-bypass-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_rig_keyboard_bypass_mobile_ui_checkpoint.py test

# Phone-width browser keyboard scene recall and safe Perform review.
.PHONY: plan-scene-keyboard-mobile-ui-checkpoint apply-scene-keyboard-mobile-ui-checkpoint verify-scene-keyboard-mobile-ui-checkpoint test-scene-keyboard-mobile-ui-checkpoint
plan-scene-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_scene_keyboard_mobile_ui_checkpoint.py plan

apply-scene-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_scene_keyboard_mobile_ui_checkpoint.py apply

verify-scene-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_scene_keyboard_mobile_ui_checkpoint.py verify

test-scene-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_scene_keyboard_mobile_ui_checkpoint.py test

# Phone-width keyboard switch assignment and reset review checkpoint.
.PHONY: plan-scene-assignment-keyboard-mobile-ui-checkpoint apply-scene-assignment-keyboard-mobile-ui-checkpoint verify-scene-assignment-keyboard-mobile-ui-checkpoint test-scene-assignment-keyboard-mobile-ui-checkpoint
plan-scene-assignment-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_scene_assignment_keyboard_mobile_ui_checkpoint.py plan

apply-scene-assignment-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_scene_assignment_keyboard_mobile_ui_checkpoint.py apply

verify-scene-assignment-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_scene_assignment_keyboard_mobile_ui_checkpoint.py verify

test-scene-assignment-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_scene_assignment_keyboard_mobile_ui_checkpoint.py test

# Phone-width keyboard scene save/load and overwrite confirmation review.
.PHONY: plan-scene-save-load-keyboard-mobile-ui-checkpoint apply-scene-save-load-keyboard-mobile-ui-checkpoint verify-scene-save-load-keyboard-mobile-ui-checkpoint test-scene-save-load-keyboard-mobile-ui-checkpoint
plan-scene-save-load-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_scene_save_load_keyboard_mobile_ui_checkpoint.py plan

apply-scene-save-load-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_scene_save_load_keyboard_mobile_ui_checkpoint.py apply

verify-scene-save-load-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_scene_save_load_keyboard_mobile_ui_checkpoint.py verify

test-scene-save-load-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_scene_save_load_keyboard_mobile_ui_checkpoint.py test

# Phone-width keyboard scene library export/import/restore preview review.
.PHONY: plan-scene-library-keyboard-mobile-ui-checkpoint apply-scene-library-keyboard-mobile-ui-checkpoint verify-scene-library-keyboard-mobile-ui-checkpoint test-scene-library-keyboard-mobile-ui-checkpoint
plan-scene-library-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_scene_library_keyboard_mobile_ui_checkpoint.py plan

apply-scene-library-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_scene_library_keyboard_mobile_ui_checkpoint.py apply

verify-scene-library-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_scene_library_keyboard_mobile_ui_checkpoint.py verify

test-scene-library-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_scene_library_keyboard_mobile_ui_checkpoint.py test

# Phone-width keyboard saved-preset dirty-copy, Open, and explicit-Apply review.
.PHONY: plan-preset-save-open-keyboard-mobile-ui-checkpoint apply-preset-save-open-keyboard-mobile-ui-checkpoint verify-preset-save-open-keyboard-mobile-ui-checkpoint test-preset-save-open-keyboard-mobile-ui-checkpoint
plan-preset-save-open-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_save_open_keyboard_mobile_ui_checkpoint.py plan

apply-preset-save-open-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_save_open_keyboard_mobile_ui_checkpoint.py apply

verify-preset-save-open-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_save_open_keyboard_mobile_ui_checkpoint.py verify

test-preset-save-open-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_save_open_keyboard_mobile_ui_checkpoint.py test

# Current-main verification record for the 780 px Mono Guitar Synth preset review.
.PHONY: plan-monosynth-preset-review-780-ui-checkpoint apply-monosynth-preset-review-780-ui-checkpoint verify-monosynth-preset-review-780-ui-checkpoint test-monosynth-preset-review-780-ui-checkpoint
plan-monosynth-preset-review-780-ui-checkpoint:
	$(PYTHON) scripts/record_monosynth_preset_review_780_ui_checkpoint.py plan

apply-monosynth-preset-review-780-ui-checkpoint:
	$(PYTHON) scripts/record_monosynth_preset_review_780_ui_checkpoint.py apply

verify-monosynth-preset-review-780-ui-checkpoint:
	$(PYTHON) scripts/record_monosynth_preset_review_780_ui_checkpoint.py verify

test-monosynth-preset-review-780-ui-checkpoint:
	$(PYTHON) scripts/record_monosynth_preset_review_780_ui_checkpoint.py test

# Phone-width browser catalog-to-live-rig handoff review checkpoint.
.PHONY: plan-catalog-rig-handoff-mobile-ui-checkpoint apply-catalog-rig-handoff-mobile-ui-checkpoint verify-catalog-rig-handoff-mobile-ui-checkpoint test-catalog-rig-handoff-mobile-ui-checkpoint
plan-catalog-rig-handoff-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_catalog_rig_handoff_mobile_ui_checkpoint.py plan

apply-catalog-rig-handoff-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_catalog_rig_handoff_mobile_ui_checkpoint.py apply

verify-catalog-rig-handoff-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_catalog_rig_handoff_mobile_ui_checkpoint.py verify

test-catalog-rig-handoff-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_catalog_rig_handoff_mobile_ui_checkpoint.py test

# Phone-width browser scenes, switch assignment and Perform review checkpoint.
.PHONY: plan-scene-mobile-ui-checkpoint apply-scene-mobile-ui-checkpoint verify-scene-mobile-ui-checkpoint test-scene-mobile-ui-checkpoint
plan-scene-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_scene_mobile_ui_checkpoint.py plan

apply-scene-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_scene_mobile_ui_checkpoint.py apply

verify-scene-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_scene_mobile_ui_checkpoint.py verify

test-scene-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_scene_mobile_ui_checkpoint.py test

.PHONY: plan-preset-mobile-ui-checkpoint apply-preset-mobile-ui-checkpoint verify-preset-mobile-ui-checkpoint test-preset-mobile-ui-checkpoint
plan-preset-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_mobile_ui_checkpoint.py plan

apply-preset-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_mobile_ui_checkpoint.py apply

verify-preset-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_mobile_ui_checkpoint.py verify

test-preset-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_mobile_ui_checkpoint.py test

.PHONY: plan-preset-share-mobile-ui-checkpoint apply-preset-share-mobile-ui-checkpoint verify-preset-share-mobile-ui-checkpoint test-preset-share-mobile-ui-checkpoint
plan-preset-share-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_share_mobile_ui_checkpoint.py plan

apply-preset-share-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_share_mobile_ui_checkpoint.py apply

verify-preset-share-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_share_mobile_ui_checkpoint.py verify

test-preset-share-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_share_mobile_ui_checkpoint.py test

.PHONY: plan-preset-share-import-mobile-ui-checkpoint apply-preset-share-import-mobile-ui-checkpoint verify-preset-share-import-mobile-ui-checkpoint test-preset-share-import-mobile-ui-checkpoint
plan-preset-share-import-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_share_import_mobile_ui_checkpoint.py plan

apply-preset-share-import-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_share_import_mobile_ui_checkpoint.py apply

verify-preset-share-import-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_share_import_mobile_ui_checkpoint.py verify

test-preset-share-import-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_share_import_mobile_ui_checkpoint.py test

.PHONY: plan-preset-share-keyboard-mobile-ui-checkpoint apply-preset-share-keyboard-mobile-ui-checkpoint verify-preset-share-keyboard-mobile-ui-checkpoint test-preset-share-keyboard-mobile-ui-checkpoint
plan-preset-share-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_share_keyboard_mobile_ui_checkpoint.py plan

apply-preset-share-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_share_keyboard_mobile_ui_checkpoint.py apply

verify-preset-share-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_share_keyboard_mobile_ui_checkpoint.py verify

test-preset-share-keyboard-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_share_keyboard_mobile_ui_checkpoint.py test

.PHONY: plan-preset-share-keyboard-export-mobile-ui-checkpoint apply-preset-share-keyboard-export-mobile-ui-checkpoint verify-preset-share-keyboard-export-mobile-ui-checkpoint test-preset-share-keyboard-export-mobile-ui-checkpoint
plan-preset-share-keyboard-export-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_share_keyboard_export_mobile_ui_checkpoint.py plan

apply-preset-share-keyboard-export-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_share_keyboard_export_mobile_ui_checkpoint.py apply

verify-preset-share-keyboard-export-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_share_keyboard_export_mobile_ui_checkpoint.py verify

test-preset-share-keyboard-export-mobile-ui-checkpoint:
	$(PYTHON) scripts/record_preset_share_keyboard_export_mobile_ui_checkpoint.py test

# Source-qualified Zoom B1on/B1Xon unmatched-role scope checkpoint.
.PHONY: plan-zoom-special-roles-scope-checkpoint apply-zoom-special-roles-scope-checkpoint verify-zoom-special-roles-scope-checkpoint test-zoom-special-roles-scope-checkpoint
plan-zoom-special-roles-scope-checkpoint:
	$(PYTHON) scripts/record_zoom_special_roles_scope_checkpoint.py plan

apply-zoom-special-roles-scope-checkpoint:
	$(PYTHON) scripts/record_zoom_special_roles_scope_checkpoint.py apply

verify-zoom-special-roles-scope-checkpoint:
	$(PYTHON) scripts/record_zoom_special_roles_scope_checkpoint.py verify

test-zoom-special-roles-scope-checkpoint:
	$(PYTHON) scripts/record_zoom_special_roles_scope_checkpoint.py test

# Pinned-source Cabinet IR library and NAM A2 quality gap audit.
.PHONY: plan-tonegrid-cabinet-nam-quality-audit-checkpoint \
	apply-tonegrid-cabinet-nam-quality-audit-checkpoint \
	verify-tonegrid-cabinet-nam-quality-audit-checkpoint \
	test-tonegrid-cabinet-nam-quality-audit-checkpoint
plan-tonegrid-cabinet-nam-quality-audit-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_nam_quality_audit.py plan

apply-tonegrid-cabinet-nam-quality-audit-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_nam_quality_audit.py apply

verify-tonegrid-cabinet-nam-quality-audit-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_nam_quality_audit.py verify

test-tonegrid-cabinet-nam-quality-audit-checkpoint:
	$(PYTHON) scripts/test_tonegrid_cabinet_nam_quality_audit.py

# Published native Cabinet IR persistent-index implementation record.
.PHONY: plan-tonegrid-cabinet-ir-index-checkpoint \
	apply-tonegrid-cabinet-ir-index-checkpoint \
	verify-tonegrid-cabinet-ir-index-checkpoint \
	test-tonegrid-cabinet-ir-index-checkpoint
plan-tonegrid-cabinet-ir-index-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_ir_index_checkpoint.py plan

apply-tonegrid-cabinet-ir-index-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_ir_index_checkpoint.py apply

verify-tonegrid-cabinet-ir-index-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_ir_index_checkpoint.py verify

test-tonegrid-cabinet-ir-index-checkpoint:
	$(PYTHON) scripts/test_tonegrid_cabinet_ir_index_checkpoint.py

# Published native exact-hash Cabinet IR recommendation preferences and lock.
.PHONY: plan-tonegrid-cabinet-ir-recommendation-checkpoint \
	apply-tonegrid-cabinet-ir-recommendation-checkpoint \
	verify-tonegrid-cabinet-ir-recommendation-checkpoint \
	test-tonegrid-cabinet-ir-recommendation-checkpoint
plan-tonegrid-cabinet-ir-recommendation-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_ir_recommendation_checkpoint.py plan

apply-tonegrid-cabinet-ir-recommendation-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_ir_recommendation_checkpoint.py apply

verify-tonegrid-cabinet-ir-recommendation-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_ir_recommendation_checkpoint.py verify

test-tonegrid-cabinet-ir-recommendation-checkpoint:
	$(PYTHON) scripts/test_tonegrid_cabinet_ir_recommendation_checkpoint.py

# Windows/Linux host integration for native exact-hash Cabinet IR preferences.
.PHONY: plan-tonegrid-cabinet-ir-host-recommendation-checkpoint \
	apply-tonegrid-cabinet-ir-host-recommendation-checkpoint \
	verify-tonegrid-cabinet-ir-host-recommendation-checkpoint \
	test-tonegrid-cabinet-ir-host-recommendation-checkpoint
plan-tonegrid-cabinet-ir-host-recommendation-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_ir_host_recommendation_checkpoint.py plan

apply-tonegrid-cabinet-ir-host-recommendation-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_ir_host_recommendation_checkpoint.py apply

verify-tonegrid-cabinet-ir-host-recommendation-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_ir_host_recommendation_checkpoint.py verify

test-tonegrid-cabinet-ir-host-recommendation-checkpoint:
	$(PYTHON) scripts/test_tonegrid_cabinet_ir_host_recommendation_checkpoint.py

# Portable asset-bearing Cabinet IR processor regression verification.
.PHONY: plan-cabinet-ir-portable-host-checkpoint \
	apply-cabinet-ir-portable-host-checkpoint \
	verify-cabinet-ir-portable-host-checkpoint \
	test-cabinet-ir-portable-host-checkpoint
plan-cabinet-ir-portable-host-checkpoint:
	$(PYTHON) scripts/record_cabinet_ir_portable_host_checkpoint.py plan

apply-cabinet-ir-portable-host-checkpoint:
	$(PYTHON) scripts/record_cabinet_ir_portable_host_checkpoint.py apply

verify-cabinet-ir-portable-host-checkpoint:
	$(PYTHON) scripts/record_cabinet_ir_portable_host_checkpoint.py verify

test-cabinet-ir-portable-host-checkpoint:
	$(PYTHON) scripts/test_cabinet_ir_portable_host_checkpoint.py

# Native Cabinet IR scan, index, and packaging resource results.
.PHONY: plan-tonegrid-cabinet-ir-resource-checkpoint \
	apply-tonegrid-cabinet-ir-resource-checkpoint \
	verify-tonegrid-cabinet-ir-resource-checkpoint \
	test-tonegrid-cabinet-ir-resource-checkpoint
plan-tonegrid-cabinet-ir-resource-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_ir_resource_checkpoint.py plan

apply-tonegrid-cabinet-ir-resource-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_ir_resource_checkpoint.py apply

verify-tonegrid-cabinet-ir-resource-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_ir_resource_checkpoint.py verify

test-tonegrid-cabinet-ir-resource-checkpoint:
	$(PYTHON) scripts/test_tonegrid_cabinet_ir_resource_checkpoint.py

# Published native Cabinet IR preset-asset packaging implementation record.
.PHONY: plan-tonegrid-cabinet-ir-packaging-checkpoint \
	apply-tonegrid-cabinet-ir-packaging-checkpoint \
	verify-tonegrid-cabinet-ir-packaging-checkpoint \
	test-tonegrid-cabinet-ir-packaging-checkpoint
plan-tonegrid-cabinet-ir-packaging-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_ir_packaging_checkpoint.py plan

apply-tonegrid-cabinet-ir-packaging-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_ir_packaging_checkpoint.py apply

verify-tonegrid-cabinet-ir-packaging-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_ir_packaging_checkpoint.py verify

test-tonegrid-cabinet-ir-packaging-checkpoint:
	$(PYTHON) scripts/test_tonegrid_cabinet_ir_packaging_checkpoint.py

# Published transactional native Cabinet IR preset-association checkpoint.
.PHONY: plan-tonegrid-cabinet-ir-attachment-checkpoint \
	apply-tonegrid-cabinet-ir-attachment-checkpoint \
	verify-tonegrid-cabinet-ir-attachment-checkpoint \
	test-tonegrid-cabinet-ir-attachment-checkpoint
plan-tonegrid-cabinet-ir-attachment-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_ir_attachment_checkpoint.py plan

apply-tonegrid-cabinet-ir-attachment-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_ir_attachment_checkpoint.py apply

verify-tonegrid-cabinet-ir-attachment-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_ir_attachment_checkpoint.py verify

test-tonegrid-cabinet-ir-attachment-checkpoint:
	$(PYTHON) scripts/test_tonegrid_cabinet_ir_attachment_checkpoint.py

# Published Windows WASAPI Cabinet IR library-selection checkpoint.
.PHONY: plan-tonegrid-windows-cabinet-ir-checkpoint \
	apply-tonegrid-windows-cabinet-ir-checkpoint \
	verify-tonegrid-windows-cabinet-ir-checkpoint \
	test-tonegrid-windows-cabinet-ir-checkpoint
plan-tonegrid-windows-cabinet-ir-checkpoint:
	$(PYTHON) scripts/record_tonegrid_windows_cabinet_ir_checkpoint.py plan $(TONEGRID_WINDOWS_CABINET_IR_COMMIT)

apply-tonegrid-windows-cabinet-ir-checkpoint:
	$(PYTHON) scripts/record_tonegrid_windows_cabinet_ir_checkpoint.py apply $(TONEGRID_WINDOWS_CABINET_IR_COMMIT)

verify-tonegrid-windows-cabinet-ir-checkpoint:
	$(PYTHON) scripts/record_tonegrid_windows_cabinet_ir_checkpoint.py verify $(TONEGRID_WINDOWS_CABINET_IR_COMMIT)

test-tonegrid-windows-cabinet-ir-checkpoint:
	$(PYTHON) scripts/test_tonegrid_windows_cabinet_ir_checkpoint.py

# Published Linux JACK Cabinet IR library-selection checkpoint.
.PHONY: plan-tonegrid-linux-cabinet-ir-checkpoint \
	apply-tonegrid-linux-cabinet-ir-checkpoint \
	verify-tonegrid-linux-cabinet-ir-checkpoint \
	test-tonegrid-linux-cabinet-ir-checkpoint
plan-tonegrid-linux-cabinet-ir-checkpoint:
	$(PYTHON) scripts/record_tonegrid_linux_cabinet_ir_checkpoint.py plan $(TONEGRID_LINUX_CABINET_IR_COMMIT)

apply-tonegrid-linux-cabinet-ir-checkpoint:
	$(PYTHON) scripts/record_tonegrid_linux_cabinet_ir_checkpoint.py apply $(TONEGRID_LINUX_CABINET_IR_COMMIT)

verify-tonegrid-linux-cabinet-ir-checkpoint:
	$(PYTHON) scripts/record_tonegrid_linux_cabinet_ir_checkpoint.py verify $(TONEGRID_LINUX_CABINET_IR_COMMIT)

test-tonegrid-linux-cabinet-ir-checkpoint:
	$(PYTHON) scripts/test_tonegrid_linux_cabinet_ir_checkpoint.py

# Published native per-slot NAM library storage checkpoint.
.PHONY: plan-tonegrid-native-nam-library-checkpoint \
	apply-tonegrid-native-nam-library-checkpoint \
	verify-tonegrid-native-nam-library-checkpoint \
	test-tonegrid-native-nam-library-checkpoint
plan-tonegrid-native-nam-library-checkpoint:
	$(PYTHON) scripts/record_tonegrid_native_nam_library_checkpoint.py plan $(TONEGRID_NATIVE_NAM_LIBRARY_COMMIT)

apply-tonegrid-native-nam-library-checkpoint:
	$(PYTHON) scripts/record_tonegrid_native_nam_library_checkpoint.py apply $(TONEGRID_NATIVE_NAM_LIBRARY_COMMIT)

verify-tonegrid-native-nam-library-checkpoint:
	$(PYTHON) scripts/record_tonegrid_native_nam_library_checkpoint.py verify $(TONEGRID_NATIVE_NAM_LIBRARY_COMMIT)

test-tonegrid-native-nam-library-checkpoint:
	$(PYTHON) scripts/test_tonegrid_native_nam_library_checkpoint.py

# Published native per-slot NAM library to preset-stage attachment checkpoint.
.PHONY: plan-tonegrid-native-nam-preset-attachment-checkpoint \
	apply-tonegrid-native-nam-preset-attachment-checkpoint \
	verify-tonegrid-native-nam-preset-attachment-checkpoint \
	test-tonegrid-native-nam-preset-attachment-checkpoint
plan-tonegrid-native-nam-preset-attachment-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_preset_attachment_checkpoint.py plan

apply-tonegrid-native-nam-preset-attachment-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_preset_attachment_checkpoint.py apply

verify-tonegrid-native-nam-preset-attachment-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_preset_attachment_checkpoint.py verify

test-tonegrid-native-nam-preset-attachment-checkpoint:
	$(PYTHON) scripts/test_tonegrid_nam_preset_attachment_checkpoint.py

# Published Windows/Linux NAM import provenance checkpoint.
.PHONY: plan-tonegrid-nam-cli-provenance-checkpoint \
	apply-tonegrid-nam-cli-provenance-checkpoint \
	verify-tonegrid-nam-cli-provenance-checkpoint \
	test-tonegrid-nam-cli-provenance-checkpoint
plan-tonegrid-nam-cli-provenance-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_cli_provenance_checkpoint.py plan

apply-tonegrid-nam-cli-provenance-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_cli_provenance_checkpoint.py apply

verify-tonegrid-nam-cli-provenance-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_cli_provenance_checkpoint.py verify

test-tonegrid-nam-cli-provenance-checkpoint:
	$(PYTHON) scripts/test_tonegrid_nam_cli_provenance_checkpoint.py

# Exact-hash provenance backfill and refreshed native Windows CLI evidence.
.PHONY: plan-tonegrid-nam-provenance-backfill-checkpoint \
	apply-tonegrid-nam-provenance-backfill-checkpoint \
	verify-tonegrid-nam-provenance-backfill-checkpoint \
	test-tonegrid-nam-provenance-backfill-checkpoint
plan-tonegrid-nam-provenance-backfill-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_provenance_backfill_checkpoint.py plan

apply-tonegrid-nam-provenance-backfill-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_provenance_backfill_checkpoint.py apply

verify-tonegrid-nam-provenance-backfill-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_provenance_backfill_checkpoint.py verify

test-tonegrid-nam-provenance-backfill-checkpoint:
	$(PYTHON) scripts/test_tonegrid_nam_provenance_backfill_checkpoint.py

# Record exact-hash user-owned metadata edits for one native NAM library entry.
.PHONY: plan-tonegrid-nam-metadata-edit-checkpoint \
	apply-tonegrid-nam-metadata-edit-checkpoint \
	verify-tonegrid-nam-metadata-edit-checkpoint \
	test-tonegrid-nam-metadata-edit-checkpoint
plan-tonegrid-nam-metadata-edit-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_metadata_edit_checkpoint.py plan

apply-tonegrid-nam-metadata-edit-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_metadata_edit_checkpoint.py apply

verify-tonegrid-nam-metadata-edit-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_metadata_edit_checkpoint.py verify

test-tonegrid-nam-metadata-edit-checkpoint:
	$(PYTHON) scripts/test_tonegrid_nam_metadata_edit_checkpoint.py

# Record published offline Windows/Linux exact-hash NAM sidecar edit commands.
.PHONY: plan-tonegrid-nam-metadata-cli-checkpoint \
	apply-tonegrid-nam-metadata-cli-checkpoint \
	verify-tonegrid-nam-metadata-cli-checkpoint \
	test-tonegrid-nam-metadata-cli-checkpoint
plan-tonegrid-nam-metadata-cli-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_metadata_cli_checkpoint.py plan

apply-tonegrid-nam-metadata-cli-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_metadata_cli_checkpoint.py apply

verify-tonegrid-nam-metadata-cli-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_metadata_cli_checkpoint.py verify

test-tonegrid-nam-metadata-cli-checkpoint:
	$(PYTHON) scripts/test_tonegrid_nam_metadata_cli_checkpoint.py

# Published NAM embedded calibration-metadata status checkpoint.
.PHONY: plan-tonegrid-nam-calibration-status \
	apply-tonegrid-nam-calibration-status \
	verify-tonegrid-nam-calibration-status \
	test-tonegrid-nam-calibration-status
plan-tonegrid-nam-calibration-status:
	$(PYTHON) scripts/record_tonegrid_nam_calibration_status.py plan

apply-tonegrid-nam-calibration-status:
	$(PYTHON) scripts/record_tonegrid_nam_calibration_status.py apply

verify-tonegrid-nam-calibration-status:
	$(PYTHON) scripts/record_tonegrid_nam_calibration_status.py verify

test-tonegrid-nam-calibration-status:
	$(PYTHON) scripts/test_tonegrid_nam_calibration_status.py

# Record the published per-user input-calibration profile defaults.
.PHONY: plan-tonegrid-input-calibration-defaults apply-tonegrid-input-calibration-defaults \
	verify-tonegrid-input-calibration-defaults test-tonegrid-input-calibration-defaults
plan-tonegrid-input-calibration-defaults:
	$(PYTHON) scripts/record_tonegrid_input_calibration_defaults_checkpoint.py plan

apply-tonegrid-input-calibration-defaults:
	$(PYTHON) scripts/record_tonegrid_input_calibration_defaults_checkpoint.py apply

verify-tonegrid-input-calibration-defaults:
	$(PYTHON) scripts/record_tonegrid_input_calibration_defaults_checkpoint.py verify

test-tonegrid-input-calibration-defaults:
	$(PYTHON) scripts/record_tonegrid_input_calibration_defaults_checkpoint.py test

# Published browser Cabinet IR recommendation, lock, and bypass checkpoint.
.PHONY: plan-tonegrid-cabinet-ir-browser-checkpoint \
	apply-tonegrid-cabinet-ir-browser-checkpoint \
	verify-tonegrid-cabinet-ir-browser-checkpoint \
	test-tonegrid-cabinet-ir-browser-checkpoint
plan-tonegrid-cabinet-ir-browser-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_ir_browser_checkpoint.py plan

apply-tonegrid-cabinet-ir-browser-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_ir_browser_checkpoint.py apply

verify-tonegrid-cabinet-ir-browser-checkpoint:
	$(PYTHON) scripts/record_tonegrid_cabinet_ir_browser_checkpoint.py verify

test-tonegrid-cabinet-ir-browser-checkpoint:
	$(PYTHON) scripts/test_tonegrid_cabinet_ir_browser_checkpoint.py

# Published native NAM A2 Full/Lite quality implementation record.
.PHONY: plan-tonegrid-nam-quality-implementation \
	apply-tonegrid-nam-quality-implementation \
	verify-tonegrid-nam-quality-implementation \
	test-tonegrid-nam-quality-implementation
plan-tonegrid-nam-quality-implementation:
	$(PYTHON) scripts/record_tonegrid_nam_quality_implementation.py plan

apply-tonegrid-nam-quality-implementation:
	$(PYTHON) scripts/record_tonegrid_nam_quality_implementation.py apply

verify-tonegrid-nam-quality-implementation:
	$(PYTHON) scripts/record_tonegrid_nam_quality_implementation.py verify

test-tonegrid-nam-quality-implementation:
	$(PYTHON) scripts/test_tonegrid_nam_quality_implementation.py

# Published browser NAM A2 Full/Lite selection and preset round-trip.
.PHONY: plan-tonegrid-nam-quality-browser-checkpoint \
	apply-tonegrid-nam-quality-browser-checkpoint \
	verify-tonegrid-nam-quality-browser-checkpoint \
	test-tonegrid-nam-quality-browser-checkpoint
plan-tonegrid-nam-quality-browser-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_quality_browser_checkpoint.py plan

apply-tonegrid-nam-quality-browser-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_quality_browser_checkpoint.py apply

verify-tonegrid-nam-quality-browser-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_quality_browser_checkpoint.py verify

test-tonegrid-nam-quality-browser-checkpoint:
	$(PYTHON) scripts/test_tonegrid_nam_quality_browser_checkpoint.py

# ToneGrid Auto Wah implementation result; preserves the source crosswalk and
# all independent research cursors when its voice-bank checkpoint is published.
.PHONY: plan-tonegrid-auto-wah-checkpoint \
	apply-tonegrid-auto-wah-checkpoint \
	verify-tonegrid-auto-wah-checkpoint \
	test-tonegrid-auto-wah-checkpoint
plan-tonegrid-auto-wah-checkpoint:
	$(PYTHON) scripts/record_tonegrid_auto_wah_checkpoint.py plan

apply-tonegrid-auto-wah-checkpoint:
	$(PYTHON) scripts/record_tonegrid_auto_wah_checkpoint.py apply

verify-tonegrid-auto-wah-checkpoint:
	$(PYTHON) scripts/record_tonegrid_auto_wah_checkpoint.py verify

test-tonegrid-auto-wah-checkpoint:
	$(PYTHON) scripts/test_tonegrid_auto_wah_checkpoint.py

# ToneGrid Studio Compressor comparison-bank implementation result.
.PHONY: plan-tonegrid-studio-compressor-checkpoint \
	apply-tonegrid-studio-compressor-checkpoint \
	verify-tonegrid-studio-compressor-checkpoint \
	test-tonegrid-studio-compressor-checkpoint
plan-tonegrid-studio-compressor-checkpoint:
	$(PYTHON) scripts/record_tonegrid_studio_compressor_checkpoint.py plan

apply-tonegrid-studio-compressor-checkpoint:
	$(PYTHON) scripts/record_tonegrid_studio_compressor_checkpoint.py apply

verify-tonegrid-studio-compressor-checkpoint:
	$(PYTHON) scripts/record_tonegrid_studio_compressor_checkpoint.py verify

test-tonegrid-studio-compressor-checkpoint:
	$(PYTHON) scripts/test_tonegrid_studio_compressor_checkpoint.py

# Project-authored multiband profile data; this is not ToneGrid macro parity.
.PHONY: plan-tonegrid-mbc-profile-bank-checkpoint \
	apply-tonegrid-mbc-profile-bank-checkpoint \
	verify-tonegrid-mbc-profile-bank-checkpoint \
	test-tonegrid-mbc-profile-bank-checkpoint
plan-tonegrid-mbc-profile-bank-checkpoint:
	$(PYTHON) scripts/record_tonegrid_mbc_profile_bank_checkpoint.py plan

apply-tonegrid-mbc-profile-bank-checkpoint:
	$(PYTHON) scripts/record_tonegrid_mbc_profile_bank_checkpoint.py apply

verify-tonegrid-mbc-profile-bank-checkpoint:
	$(PYTHON) scripts/record_tonegrid_mbc_profile_bank_checkpoint.py verify

test-tonegrid-mbc-profile-bank-checkpoint:
	$(PYTHON) scripts/test_tonegrid_mbc_profile_bank_checkpoint.py

# Published native Windows MBC profile controls; the independent Linux host
# integration is tracked as a separate checkpoint.
.PHONY: plan-tonegrid-mbc-windows-profile-checkpoint \
	apply-tonegrid-mbc-windows-profile-checkpoint \
	verify-tonegrid-mbc-windows-profile-checkpoint \
	test-tonegrid-mbc-windows-profile-checkpoint
plan-tonegrid-mbc-windows-profile-checkpoint:
	$(PYTHON) scripts/record_tonegrid_mbc_windows_profile_checkpoint.py plan

apply-tonegrid-mbc-windows-profile-checkpoint:
	$(PYTHON) scripts/record_tonegrid_mbc_windows_profile_checkpoint.py apply

verify-tonegrid-mbc-windows-profile-checkpoint:
	$(PYTHON) scripts/record_tonegrid_mbc_windows_profile_checkpoint.py verify

test-tonegrid-mbc-windows-profile-checkpoint:
	$(PYTHON) scripts/test_tonegrid_mbc_windows_profile_checkpoint.py

# Record the Linux/JACK live MBC profile and offline Save As checkpoints.
.PHONY: plan-tonegrid-mbc-linux-profile-checkpoint \
	apply-tonegrid-mbc-linux-profile-checkpoint \
	verify-tonegrid-mbc-linux-profile-checkpoint \
	test-tonegrid-mbc-linux-profile-checkpoint
plan-tonegrid-mbc-linux-profile-checkpoint:
	$(PYTHON) scripts/record_tonegrid_mbc_linux_profile_checkpoint.py plan

apply-tonegrid-mbc-linux-profile-checkpoint:
	$(PYTHON) scripts/record_tonegrid_mbc_linux_profile_checkpoint.py apply

verify-tonegrid-mbc-linux-profile-checkpoint:
	$(PYTHON) scripts/record_tonegrid_mbc_linux_profile_checkpoint.py verify

test-tonegrid-mbc-linux-profile-checkpoint:
	$(PYTHON) scripts/test_tonegrid_mbc_linux_profile_checkpoint.py

# Full MBC preset and browser-scene persistence research ledger.
.PHONY: plan-mbc-full-state-checkpoint apply-mbc-full-state-checkpoint \
	verify-mbc-full-state-checkpoint test-mbc-full-state-checkpoint
plan-mbc-full-state-checkpoint:
	$(PYTHON) scripts/record_mbc_full_state_checkpoint.py plan

apply-mbc-full-state-checkpoint:
	$(PYTHON) scripts/record_mbc_full_state_checkpoint.py apply

verify-mbc-full-state-checkpoint:
	$(PYTHON) scripts/record_mbc_full_state_checkpoint.py verify

test-mbc-full-state-checkpoint:
	$(PYTHON) scripts/test_mbc_full_state_checkpoint.py

# ToneGrid Guitar Graphic EQ comparison-bank implementation result.
.PHONY: plan-tonegrid-guitar-graphic-eq-checkpoint \
	apply-tonegrid-guitar-graphic-eq-checkpoint \
	verify-tonegrid-guitar-graphic-eq-checkpoint \
	test-tonegrid-guitar-graphic-eq-checkpoint
plan-tonegrid-guitar-graphic-eq-checkpoint:
	$(PYTHON) scripts/record_tonegrid_guitar_graphic_eq_checkpoint.py plan

apply-tonegrid-guitar-graphic-eq-checkpoint:
	$(PYTHON) scripts/record_tonegrid_guitar_graphic_eq_checkpoint.py apply

verify-tonegrid-guitar-graphic-eq-checkpoint:
	$(PYTHON) scripts/record_tonegrid_guitar_graphic_eq_checkpoint.py verify

test-tonegrid-guitar-graphic-eq-checkpoint:
	$(PYTHON) scripts/test_tonegrid_guitar_graphic_eq_checkpoint.py

# ToneGrid Clean Boost gain-bank publication record.
.PHONY: plan-tonegrid-clean-boost-checkpoint \
	apply-tonegrid-clean-boost-checkpoint \
	verify-tonegrid-clean-boost-checkpoint \
	test-tonegrid-clean-boost-checkpoint
plan-tonegrid-clean-boost-checkpoint:
	$(PYTHON) scripts/record_tonegrid_clean_boost_checkpoint.py plan

apply-tonegrid-clean-boost-checkpoint:
	$(PYTHON) scripts/record_tonegrid_clean_boost_checkpoint.py apply

verify-tonegrid-clean-boost-checkpoint:
	$(PYTHON) scripts/record_tonegrid_clean_boost_checkpoint.py verify

test-tonegrid-clean-boost-checkpoint:
	$(PYTHON) scripts/test_tonegrid_clean_boost_checkpoint.py

# ToneGrid native post-chain output modulation/delay implementation result.
.PHONY: plan-tonegrid-native-output-dsp-checkpoint \
	apply-tonegrid-native-output-dsp-checkpoint \
	verify-tonegrid-native-output-dsp-checkpoint \
	test-tonegrid-native-output-dsp-checkpoint
plan-tonegrid-native-output-dsp-checkpoint:
	$(PYTHON) scripts/record_tonegrid_native_output_dsp_checkpoint.py plan

apply-tonegrid-native-output-dsp-checkpoint:
	$(PYTHON) scripts/record_tonegrid_native_output_dsp_checkpoint.py apply

verify-tonegrid-native-output-dsp-checkpoint:
	$(PYTHON) scripts/record_tonegrid_native_output_dsp_checkpoint.py verify

test-tonegrid-native-output-dsp-checkpoint:
	$(PYTHON) scripts/test_tonegrid_native_output_dsp_checkpoint.py

# ToneGrid browser/WASM post-chain modulation and delay route result.
.PHONY: plan-tonegrid-browser-output-dsp-checkpoint \
	apply-tonegrid-browser-output-dsp-checkpoint \
	verify-tonegrid-browser-output-dsp-checkpoint \
	test-tonegrid-browser-output-dsp-checkpoint
plan-tonegrid-browser-output-dsp-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_output_dsp_checkpoint.py plan

apply-tonegrid-browser-output-dsp-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_output_dsp_checkpoint.py apply

verify-tonegrid-browser-output-dsp-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_output_dsp_checkpoint.py verify

test-tonegrid-browser-output-dsp-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_output_dsp_checkpoint.py

# ToneGrid browser/WASM separate output-reverb checkpoint.
.PHONY: plan-tonegrid-browser-output-reverb-checkpoint \
	apply-tonegrid-browser-output-reverb-checkpoint \
	verify-tonegrid-browser-output-reverb-checkpoint \
	test-tonegrid-browser-output-reverb-checkpoint
plan-tonegrid-browser-output-reverb-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_output_reverb_checkpoint.py plan

apply-tonegrid-browser-output-reverb-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_output_reverb_checkpoint.py apply

verify-tonegrid-browser-output-reverb-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_output_reverb_checkpoint.py verify

test-tonegrid-browser-output-reverb-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_output_reverb_checkpoint.py

# ToneGrid separate Spring output-route checkpoint.
.PHONY: plan-tonegrid-spring-output-checkpoint \
	apply-tonegrid-spring-output-checkpoint \
	verify-tonegrid-spring-output-checkpoint \
	test-tonegrid-spring-output-checkpoint
plan-tonegrid-spring-output-checkpoint:
	$(PYTHON) scripts/record_tonegrid_spring_output_checkpoint.py plan

apply-tonegrid-spring-output-checkpoint:
	$(PYTHON) scripts/record_tonegrid_spring_output_checkpoint.py apply

verify-tonegrid-spring-output-checkpoint:
	$(PYTHON) scripts/record_tonegrid_spring_output_checkpoint.py verify

test-tonegrid-spring-output-checkpoint:
	$(PYTHON) scripts/test_tonegrid_spring_output_checkpoint.py

# Record the published browser/WASM ToneGrid Stereo Spread output route.
.PHONY: plan-tonegrid-browser-spread-checkpoint \
	apply-tonegrid-browser-spread-checkpoint \
	verify-tonegrid-browser-spread-checkpoint \
	test-tonegrid-browser-spread-checkpoint
plan-tonegrid-browser-spread-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_spread_checkpoint.py plan

apply-tonegrid-browser-spread-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_spread_checkpoint.py apply

verify-tonegrid-browser-spread-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_spread_checkpoint.py verify

test-tonegrid-browser-spread-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_spread_checkpoint.py

# Correct the pinned ToneGrid per-NAM Tone Tilt and output Stereo Spread placement.
.PHONY: plan-tonegrid-placement-audit-checkpoint \
	apply-tonegrid-placement-audit-checkpoint \
	verify-tonegrid-placement-audit-checkpoint \
	test-tonegrid-placement-audit-checkpoint
plan-tonegrid-placement-audit-checkpoint:
	$(PYTHON) scripts/record_tonegrid_placement_audit_checkpoint.py plan

apply-tonegrid-placement-audit-checkpoint:
	$(PYTHON) scripts/record_tonegrid_placement_audit_checkpoint.py apply

verify-tonegrid-placement-audit-checkpoint:
	$(PYTHON) scripts/record_tonegrid_placement_audit_checkpoint.py verify

test-tonegrid-placement-audit-checkpoint:
	$(PYTHON) scripts/test_tonegrid_placement_audit_checkpoint.py

# Record the published native ToneGrid-style Stereo Spread output route.
.PHONY: plan-tonegrid-native-spread-checkpoint \
	apply-tonegrid-native-spread-checkpoint \
	verify-tonegrid-native-spread-checkpoint \
	test-tonegrid-native-spread-checkpoint
plan-tonegrid-native-spread-checkpoint:
	$(PYTHON) scripts/record_tonegrid_native_spread_checkpoint.py plan

apply-tonegrid-native-spread-checkpoint:
	$(PYTHON) scripts/record_tonegrid_native_spread_checkpoint.py apply

verify-tonegrid-native-spread-checkpoint:
	$(PYTHON) scripts/record_tonegrid_native_spread_checkpoint.py verify

test-tonegrid-native-spread-checkpoint:
	$(PYTHON) scripts/test_tonegrid_native_spread_checkpoint.py

# ToneGrid whole-tree tuner, TONEX, and app-support inventory extension.
.PHONY: plan-tonegrid-extended-inventory-checkpoint \
	apply-tonegrid-extended-inventory-checkpoint \
	verify-tonegrid-extended-inventory-checkpoint \
	test-tonegrid-extended-inventory-checkpoint
plan-tonegrid-extended-inventory-checkpoint:
	$(PYTHON) scripts/record_tonegrid_extended_inventory_checkpoint.py plan

apply-tonegrid-extended-inventory-checkpoint:
	$(PYTHON) scripts/record_tonegrid_extended_inventory_checkpoint.py apply

verify-tonegrid-extended-inventory-checkpoint:
	$(PYTHON) scripts/record_tonegrid_extended_inventory_checkpoint.py verify

test-tonegrid-extended-inventory-checkpoint:
	$(PYTHON) scripts/test_tonegrid_extended_inventory_checkpoint.py

# ToneGrid worker-thread tuner comparison with Multifx UTL-09.
.PHONY: plan-tonegrid-tuner-comparison-checkpoint \
	apply-tonegrid-tuner-comparison-checkpoint \
	verify-tonegrid-tuner-comparison-checkpoint \
	test-tonegrid-tuner-comparison-checkpoint
plan-tonegrid-tuner-comparison-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tuner_comparison_checkpoint.py plan

apply-tonegrid-tuner-comparison-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tuner_comparison_checkpoint.py apply

verify-tonegrid-tuner-comparison-checkpoint:
	$(PYTHON) scripts/record_tonegrid_tuner_comparison_checkpoint.py verify

test-tonegrid-tuner-comparison-checkpoint:
	$(PYTHON) scripts/test_tonegrid_tuner_comparison_checkpoint.py

# Android Oboe callback boundary for the ToneGrid cross-platform adoption plan.
.PHONY: plan-tonegrid-android-oboe-checkpoint \
	apply-tonegrid-android-oboe-checkpoint \
	verify-tonegrid-android-oboe-checkpoint \
	test-tonegrid-android-oboe-checkpoint
plan-tonegrid-android-oboe-checkpoint:
	$(PYTHON) scripts/record_tonegrid_android_oboe_checkpoint.py plan

apply-tonegrid-android-oboe-checkpoint:
	$(PYTHON) scripts/record_tonegrid_android_oboe_checkpoint.py apply

verify-tonegrid-android-oboe-checkpoint:
	$(PYTHON) scripts/record_tonegrid_android_oboe_checkpoint.py verify

test-tonegrid-android-oboe-checkpoint:
	$(PYTHON) scripts/test_tonegrid_android_oboe_checkpoint.py

# Portable Linux JACK preset-graph callback bridge research ledger.
.PHONY: plan-tonegrid-linux-jack-graph-checkpoint \
	apply-tonegrid-linux-jack-graph-checkpoint \
	verify-tonegrid-linux-jack-graph-checkpoint \
	test-tonegrid-linux-jack-graph-checkpoint
plan-tonegrid-linux-jack-graph-checkpoint:
	$(PYTHON) scripts/record_tonegrid_linux_jack_graph_checkpoint.py plan

apply-tonegrid-linux-jack-graph-checkpoint:
	$(PYTHON) scripts/record_tonegrid_linux_jack_graph_checkpoint.py apply

verify-tonegrid-linux-jack-graph-checkpoint:
	$(PYTHON) scripts/record_tonegrid_linux_jack_graph_checkpoint.py verify

test-tonegrid-linux-jack-graph-checkpoint:
	$(PYTHON) scripts/test_tonegrid_linux_jack_graph_checkpoint.py

# ToneGrid-inspired pre-pedal PitchEngine implementation history.
.PHONY: plan-tonegrid-pre-pedal-pitch-checkpoint \
	apply-tonegrid-pre-pedal-pitch-checkpoint \
	verify-tonegrid-pre-pedal-pitch-checkpoint \
	test-tonegrid-pre-pedal-pitch-checkpoint
plan-tonegrid-pre-pedal-pitch-checkpoint:
	$(PYTHON) scripts/record_tonegrid_pre_pedal_pitch_checkpoint.py plan

apply-tonegrid-pre-pedal-pitch-checkpoint:
	$(PYTHON) scripts/record_tonegrid_pre_pedal_pitch_checkpoint.py apply

verify-tonegrid-pre-pedal-pitch-checkpoint:
	$(PYTHON) scripts/record_tonegrid_pre_pedal_pitch_checkpoint.py verify

test-tonegrid-pre-pedal-pitch-checkpoint:
	$(PYTHON) scripts/test_tonegrid_pre_pedal_pitch_checkpoint.py

# Bounded user-supplied NAM metadata inspection and its append-only ledger.
.PHONY: plan-tonegrid-nam-inspector-checkpoint \
	apply-tonegrid-nam-inspector-checkpoint \
	verify-tonegrid-nam-inspector-checkpoint \
	test-tonegrid-nam-inspector-checkpoint
plan-tonegrid-nam-inspector-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_inspector_checkpoint.py plan

apply-tonegrid-nam-inspector-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_inspector_checkpoint.py apply

verify-tonegrid-nam-inspector-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_inspector_checkpoint.py verify

test-tonegrid-nam-inspector-checkpoint:
	$(PYTHON) scripts/test_tonegrid_nam_inspector_checkpoint.py

# Published browser-local NAM inspection, kept separate from NAM playback.
.PHONY: plan-tonegrid-browser-nam-inspector-checkpoint \
	apply-tonegrid-browser-nam-inspector-checkpoint \
	verify-tonegrid-browser-nam-inspector-checkpoint \
	test-tonegrid-browser-nam-inspector-checkpoint
plan-tonegrid-browser-nam-inspector-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_inspector_checkpoint.py plan

apply-tonegrid-browser-nam-inspector-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_inspector_checkpoint.py apply

verify-tonegrid-browser-nam-inspector-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_inspector_checkpoint.py verify

test-tonegrid-browser-nam-inspector-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_nam_inspector_checkpoint.py

# Production AudioWorklet support for bounded user-supplied NAM A2 models.
.PHONY: plan-tonegrid-browser-nam-processing-checkpoint \
	apply-tonegrid-browser-nam-processing-checkpoint \
	verify-tonegrid-browser-nam-processing-checkpoint \
	test-tonegrid-browser-nam-processing-checkpoint
plan-tonegrid-browser-nam-processing-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_processing_checkpoint.py plan

apply-tonegrid-browser-nam-processing-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_processing_checkpoint.py apply

verify-tonegrid-browser-nam-processing-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_processing_checkpoint.py verify

test-tonegrid-browser-nam-processing-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_nam_processing_checkpoint.py

# Production browser two-slot NAM C API, separate from Worklet/UI integration.
.PHONY: plan-tonegrid-browser-multi-nam-checkpoint \
	apply-tonegrid-browser-multi-nam-checkpoint \
	verify-tonegrid-browser-multi-nam-checkpoint \
	test-tonegrid-browser-multi-nam-checkpoint
plan-tonegrid-browser-multi-nam-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_multi_nam_checkpoint.py plan

apply-tonegrid-browser-multi-nam-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_multi_nam_checkpoint.py apply

verify-tonegrid-browser-multi-nam-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_multi_nam_checkpoint.py verify

test-tonegrid-browser-multi-nam-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_multi_nam_checkpoint.py

# Production browser two-slot NAM AudioWorklet routing, separate from the
# visible controls and saved-preset/library work still in progress.
.PHONY: plan-tonegrid-browser-multi-nam-worklet-checkpoint \
	apply-tonegrid-browser-multi-nam-worklet-checkpoint \
	verify-tonegrid-browser-multi-nam-worklet-checkpoint \
	test-tonegrid-browser-multi-nam-worklet-checkpoint
plan-tonegrid-browser-multi-nam-worklet-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_multi_nam_worklet_checkpoint.py plan

apply-tonegrid-browser-multi-nam-worklet-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_multi_nam_worklet_checkpoint.py apply

verify-tonegrid-browser-multi-nam-worklet-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_multi_nam_worklet_checkpoint.py verify

test-tonegrid-browser-multi-nam-worklet-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_multi_nam_worklet_checkpoint.py

# Visible browser NAM slot controls, separate from saved-preset binding.
.PHONY: plan-tonegrid-browser-multi-nam-ui-checkpoint \
	apply-tonegrid-browser-multi-nam-ui-checkpoint \
	verify-tonegrid-browser-multi-nam-ui-checkpoint \
	test-tonegrid-browser-multi-nam-ui-checkpoint
plan-tonegrid-browser-multi-nam-ui-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_multi_nam_ui_checkpoint.py plan

apply-tonegrid-browser-multi-nam-ui-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_multi_nam_ui_checkpoint.py apply

verify-tonegrid-browser-multi-nam-ui-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_multi_nam_ui_checkpoint.py verify

test-tonegrid-browser-multi-nam-ui-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_multi_nam_ui_checkpoint.py

# Saved two-slot browser NAM presets and exact-hash library restore.
.PHONY: plan-tonegrid-browser-multi-nam-preset-library-checkpoint \
	apply-tonegrid-browser-multi-nam-preset-library-checkpoint \
	verify-tonegrid-browser-multi-nam-preset-library-checkpoint \
	test-tonegrid-browser-multi-nam-preset-library-checkpoint
plan-tonegrid-browser-multi-nam-preset-library-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_multi_nam_preset_library_checkpoint.py plan

apply-tonegrid-browser-multi-nam-preset-library-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_multi_nam_preset_library_checkpoint.py apply

verify-tonegrid-browser-multi-nam-preset-library-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_multi_nam_preset_library_checkpoint.py verify

test-tonegrid-browser-multi-nam-preset-library-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_multi_nam_preset_library_checkpoint.py

# Published selected-stage assignment for one- and two-slot browser NAM presets.
.PHONY: plan-tonegrid-browser-multi-nam-assignment-checkpoint \
	apply-tonegrid-browser-multi-nam-assignment-checkpoint \
	verify-tonegrid-browser-multi-nam-assignment-checkpoint \
	test-tonegrid-browser-multi-nam-assignment-checkpoint
plan-tonegrid-browser-multi-nam-assignment-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_multi_nam_assignment_checkpoint.py plan

apply-tonegrid-browser-multi-nam-assignment-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_multi_nam_assignment_checkpoint.py apply

verify-tonegrid-browser-multi-nam-assignment-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_multi_nam_assignment_checkpoint.py verify

test-tonegrid-browser-multi-nam-assignment-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_multi_nam_assignment_checkpoint.py

# Native A2 NAM runtime research ledger, separate from host integration work.
.PHONY: plan-tonegrid-nam-runtime-checkpoint \
	apply-tonegrid-nam-runtime-checkpoint \
	verify-tonegrid-nam-runtime-checkpoint \
	test-tonegrid-nam-runtime-checkpoint
plan-tonegrid-nam-runtime-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_runtime_checkpoint.py plan

apply-tonegrid-nam-runtime-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_runtime_checkpoint.py apply

verify-tonegrid-nam-runtime-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_runtime_checkpoint.py verify

test-tonegrid-nam-runtime-checkpoint:
	$(PYTHON) scripts/test_tonegrid_nam_runtime_checkpoint.py

# Bounded in-memory NAM A2 loader checkpoint; separate from browser playback.
.PHONY: plan-nam-memory-loader-checkpoint \
	apply-nam-memory-loader-checkpoint \
	verify-nam-memory-loader-checkpoint \
	test-nam-memory-loader-checkpoint
plan-nam-memory-loader-checkpoint:
	$(PYTHON) scripts/record_nam_memory_loader_checkpoint.py plan

apply-nam-memory-loader-checkpoint:
	$(PYTHON) scripts/record_nam_memory_loader_checkpoint.py apply

verify-nam-memory-loader-checkpoint:
	$(PYTHON) scripts/record_nam_memory_loader_checkpoint.py verify

test-nam-memory-loader-checkpoint:
	$(PYTHON) scripts/test_nam_memory_loader_checkpoint.py

# Native NAM output DSP research ledger, separate from host integration work.
.PHONY: plan-tonegrid-nam-output-dsp-checkpoint \
	apply-tonegrid-nam-output-dsp-checkpoint \
	verify-tonegrid-nam-output-dsp-checkpoint \
	test-tonegrid-nam-output-dsp-checkpoint
plan-tonegrid-nam-output-dsp-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_output_dsp_checkpoint.py plan

apply-tonegrid-nam-output-dsp-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_output_dsp_checkpoint.py apply

verify-tonegrid-nam-output-dsp-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_output_dsp_checkpoint.py verify

test-tonegrid-nam-output-dsp-checkpoint:
	$(PYTHON) scripts/test_tonegrid_nam_output_dsp_checkpoint.py

# ToneGrid-sized fixed graph capacity, separate from complete preset loading.
.PHONY: plan-tonegrid-graph-capacity-checkpoint \
	apply-tonegrid-graph-capacity-checkpoint \
	verify-tonegrid-graph-capacity-checkpoint \
	test-tonegrid-graph-capacity-checkpoint
plan-tonegrid-graph-capacity-checkpoint:
	$(PYTHON) scripts/record_tonegrid_graph_capacity_checkpoint.py plan

apply-tonegrid-graph-capacity-checkpoint:
	$(PYTHON) scripts/record_tonegrid_graph_capacity_checkpoint.py apply

verify-tonegrid-graph-capacity-checkpoint:
	$(PYTHON) scripts/record_tonegrid_graph_capacity_checkpoint.py verify

test-tonegrid-graph-capacity-checkpoint:
	$(PYTHON) scripts/test_tonegrid_graph_capacity_checkpoint.py

# Windows WASAPI NAM live-route publication record and regression checks.
.PHONY: plan-tonegrid-nam-windows-route-checkpoint \
	apply-tonegrid-nam-windows-route-checkpoint \
	verify-tonegrid-nam-windows-route-checkpoint \
	test-tonegrid-nam-windows-route-checkpoint
plan-tonegrid-nam-windows-route-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_windows_route_checkpoint.py plan $(IMPLEMENTATION_COMMIT)

apply-tonegrid-nam-windows-route-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_windows_route_checkpoint.py apply $(IMPLEMENTATION_COMMIT)

verify-tonegrid-nam-windows-route-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_windows_route_checkpoint.py verify $(IMPLEMENTATION_COMMIT)

test-tonegrid-nam-windows-route-checkpoint:
	$(PYTHON) scripts/test_tonegrid_nam_windows_route_checkpoint.py

# Saved Windows preset NAM asset-root handoff ledger and regression.
.PHONY: plan-tonegrid-windows-preset-nam-asset-root-checkpoint \
	apply-tonegrid-windows-preset-nam-asset-root-checkpoint \
	verify-tonegrid-windows-preset-nam-asset-root-checkpoint \
	test-tonegrid-windows-preset-nam-asset-root-checkpoint
plan-tonegrid-windows-preset-nam-asset-root-checkpoint:
	$(PYTHON) scripts/record_tonegrid_windows_preset_nam_asset_root_checkpoint.py plan $(IMPLEMENTATION_COMMIT)

apply-tonegrid-windows-preset-nam-asset-root-checkpoint:
	$(PYTHON) scripts/record_tonegrid_windows_preset_nam_asset_root_checkpoint.py apply $(IMPLEMENTATION_COMMIT)

verify-tonegrid-windows-preset-nam-asset-root-checkpoint:
	$(PYTHON) scripts/record_tonegrid_windows_preset_nam_asset_root_checkpoint.py verify $(IMPLEMENTATION_COMMIT)

test-tonegrid-windows-preset-nam-asset-root-checkpoint:
	$(PYTHON) scripts/test_tonegrid_windows_preset_nam_asset_root_checkpoint.py

# Native/Windows per-model NAM input-compensation research ledger.
.PHONY: plan-tonegrid-nam-input-compensation-checkpoint \
	apply-tonegrid-nam-input-compensation-checkpoint \
	verify-tonegrid-nam-input-compensation-checkpoint \
	test-tonegrid-nam-input-compensation-checkpoint
plan-tonegrid-nam-input-compensation-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_input_compensation_checkpoint.py plan $(IMPLEMENTATION_COMMIT)

apply-tonegrid-nam-input-compensation-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_input_compensation_checkpoint.py apply $(IMPLEMENTATION_COMMIT)

verify-tonegrid-nam-input-compensation-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_input_compensation_checkpoint.py verify $(IMPLEMENTATION_COMMIT)

test-tonegrid-nam-input-compensation-checkpoint:
	$(PYTHON) scripts/test_tonegrid_nam_input_compensation_checkpoint.py

# Per-model NAM electrical input-calibration calculation and ledger.
.PHONY: plan-tonegrid-nam-interface-calibration \
	apply-tonegrid-nam-interface-calibration \
	verify-tonegrid-nam-interface-calibration \
	test-tonegrid-nam-interface-calibration
plan-tonegrid-nam-interface-calibration:
	$(PYTHON) scripts/record_tonegrid_nam_interface_calibration_checkpoint.py plan

apply-tonegrid-nam-interface-calibration:
	$(PYTHON) scripts/record_tonegrid_nam_interface_calibration_checkpoint.py apply

verify-tonegrid-nam-interface-calibration:
	$(PYTHON) scripts/record_tonegrid_nam_interface_calibration_checkpoint.py verify

test-tonegrid-nam-interface-calibration:
	$(PYTHON) scripts/test_tonegrid_nam_interface_calibration_checkpoint.py

# Windows WASAPI endpoint identity and NAM interface-profile integration ledger.
.PHONY: plan-tonegrid-windows-capture-calibration \
	apply-tonegrid-windows-capture-calibration \
	verify-tonegrid-windows-capture-calibration \
	test-tonegrid-windows-capture-calibration
plan-tonegrid-windows-capture-calibration:
	$(PYTHON) scripts/record_tonegrid_windows_capture_calibration.py plan

apply-tonegrid-windows-capture-calibration:
	$(PYTHON) scripts/record_tonegrid_windows_capture_calibration.py apply

verify-tonegrid-windows-capture-calibration:
	$(PYTHON) scripts/record_tonegrid_windows_capture_calibration.py verify

test-tonegrid-windows-capture-calibration:
	$(PYTHON) scripts/test_tonegrid_windows_capture_calibration.py

# Linux JACK's explicitly selected capture-port session-key NAM integration.
.PHONY: plan-tonegrid-linux-capture-calibration \
	apply-tonegrid-linux-capture-calibration \
	verify-tonegrid-linux-capture-calibration \
	test-tonegrid-linux-capture-calibration
plan-tonegrid-linux-capture-calibration:
	$(PYTHON) scripts/record_tonegrid_linux_capture_calibration.py plan

apply-tonegrid-linux-capture-calibration:
	$(PYTHON) scripts/record_tonegrid_linux_capture_calibration.py apply

verify-tonegrid-linux-capture-calibration:
	$(PYTHON) scripts/record_tonegrid_linux_capture_calibration.py verify

test-tonegrid-linux-capture-calibration:
	$(PYTHON) scripts/test_tonegrid_linux_capture_calibration.py

# Shared offline reference-recording profile-creation research ledger.
.PHONY: plan-tonegrid-capture-profile-creation \
	apply-tonegrid-capture-profile-creation \
	verify-tonegrid-capture-profile-creation \
	test-tonegrid-capture-profile-creation
plan-tonegrid-capture-profile-creation:
	$(PYTHON) scripts/record_tonegrid_capture_profile_creation.py plan

apply-tonegrid-capture-profile-creation:
	$(PYTHON) scripts/record_tonegrid_capture_profile_creation.py apply

verify-tonegrid-capture-profile-creation:
	$(PYTHON) scripts/record_tonegrid_capture_profile_creation.py verify

test-tonegrid-capture-profile-creation:
	$(PYTHON) scripts/test_tonegrid_capture_profile_creation.py

# Windows versioned-preset NAM input-compensation editor ledger.
.PHONY: plan-tonegrid-nam-preset-editor-checkpoint \
	apply-tonegrid-nam-preset-editor-checkpoint \
	verify-tonegrid-nam-preset-editor-checkpoint \
	test-tonegrid-nam-preset-editor-checkpoint
plan-tonegrid-nam-preset-editor-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_preset_editor_checkpoint.py plan $(IMPLEMENTATION_COMMIT)

apply-tonegrid-nam-preset-editor-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_preset_editor_checkpoint.py apply $(IMPLEMENTATION_COMMIT)

verify-tonegrid-nam-preset-editor-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_preset_editor_checkpoint.py verify $(IMPLEMENTATION_COMMIT)

test-tonegrid-nam-preset-editor-checkpoint:
	$(PYTHON) scripts/test_tonegrid_nam_preset_editor_checkpoint.py

# Windows preset-choice editor research ledger.
.PHONY: plan-tonegrid-windows-preset-choice-checkpoint \
	apply-tonegrid-windows-preset-choice-checkpoint \
	verify-tonegrid-windows-preset-choice-checkpoint \
	test-tonegrid-windows-preset-choice-checkpoint
plan-tonegrid-windows-preset-choice-checkpoint:
	$(PYTHON) scripts/record_tonegrid_windows_preset_choice_checkpoint.py plan $(IMPLEMENTATION_COMMIT)

apply-tonegrid-windows-preset-choice-checkpoint:
	$(PYTHON) scripts/record_tonegrid_windows_preset_choice_checkpoint.py apply $(IMPLEMENTATION_COMMIT)

verify-tonegrid-windows-preset-choice-checkpoint:
	$(PYTHON) scripts/record_tonegrid_windows_preset_choice_checkpoint.py verify $(IMPLEMENTATION_COMMIT)

test-tonegrid-windows-preset-choice-checkpoint:
	$(PYTHON) scripts/test_tonegrid_windows_preset_choice_checkpoint.py

# WASAPI device-rate boundary-adaptation research ledger.
.PHONY: plan-tonegrid-device-rate-checkpoint \
	apply-tonegrid-device-rate-checkpoint \
	verify-tonegrid-device-rate-checkpoint \
	test-tonegrid-device-rate-checkpoint
plan-tonegrid-device-rate-checkpoint:
	$(PYTHON) scripts/record_tonegrid_device_rate_checkpoint.py plan

apply-tonegrid-device-rate-checkpoint:
	$(PYTHON) scripts/record_tonegrid_device_rate_checkpoint.py apply

verify-tonegrid-device-rate-checkpoint:
	$(PYTHON) scripts/record_tonegrid_device_rate_checkpoint.py verify

test-tonegrid-device-rate-checkpoint:
	$(PYTHON) scripts/test_tonegrid_device_rate_checkpoint.py

# Linux JACK extension of the pinned ToneGrid device-rate checkpoint.
.PHONY: plan-tonegrid-linux-device-rate-checkpoint \
	apply-tonegrid-linux-device-rate-checkpoint \
	verify-tonegrid-linux-device-rate-checkpoint \
	test-tonegrid-linux-device-rate-checkpoint
plan-tonegrid-linux-device-rate-checkpoint:
	$(PYTHON) scripts/record_tonegrid_linux_device_rate_checkpoint.py plan

apply-tonegrid-linux-device-rate-checkpoint:
	$(PYTHON) scripts/record_tonegrid_linux_device_rate_checkpoint.py apply

verify-tonegrid-linux-device-rate-checkpoint:
	$(PYTHON) scripts/record_tonegrid_linux_device_rate_checkpoint.py verify

test-tonegrid-linux-device-rate-checkpoint:
	$(PYTHON) scripts/test_tonegrid_linux_device_rate_checkpoint.py

# Native preset graph-runtime research ledger.
.PHONY: plan-tonegrid-preset-graph-runtime-checkpoint \
	apply-tonegrid-preset-graph-runtime-checkpoint \
	verify-tonegrid-preset-graph-runtime-checkpoint \
	test-tonegrid-preset-graph-runtime-checkpoint
plan-tonegrid-preset-graph-runtime-checkpoint:
	$(PYTHON) scripts/record_tonegrid_preset_graph_runtime_checkpoint.py plan

apply-tonegrid-preset-graph-runtime-checkpoint:
	$(PYTHON) scripts/record_tonegrid_preset_graph_runtime_checkpoint.py apply

verify-tonegrid-preset-graph-runtime-checkpoint:
	$(PYTHON) scripts/record_tonegrid_preset_graph_runtime_checkpoint.py verify

test-tonegrid-preset-graph-runtime-checkpoint:
	$(PYTHON) scripts/test_tonegrid_preset_graph_runtime_checkpoint.py

# Native NAM slot-graph research ledger.
.PHONY: plan-tonegrid-native-nam-slot-graph-checkpoint \
	apply-tonegrid-native-nam-slot-graph-checkpoint \
	verify-tonegrid-native-nam-slot-graph-checkpoint \
	test-tonegrid-native-nam-slot-graph-checkpoint
plan-tonegrid-native-nam-slot-graph-checkpoint:
	$(PYTHON) scripts/record_tonegrid_native_nam_slot_graph_checkpoint.py plan

apply-tonegrid-native-nam-slot-graph-checkpoint:
	$(PYTHON) scripts/record_tonegrid_native_nam_slot_graph_checkpoint.py apply

verify-tonegrid-native-nam-slot-graph-checkpoint:
	$(PYTHON) scripts/record_tonegrid_native_nam_slot_graph_checkpoint.py verify

test-tonegrid-native-nam-slot-graph-checkpoint:
	$(PYTHON) scripts/test_tonegrid_native_nam_slot_graph_checkpoint.py

# Native bounded multi-active NAM research ledger.
.PHONY: plan-tonegrid-multi-active-nam-checkpoint \
	apply-tonegrid-multi-active-nam-checkpoint \
	verify-tonegrid-multi-active-nam-checkpoint \
	test-tonegrid-multi-active-nam-checkpoint
plan-tonegrid-multi-active-nam-checkpoint:
	$(PYTHON) scripts/record_tonegrid_multi_active_nam_checkpoint.py plan

apply-tonegrid-multi-active-nam-checkpoint:
	$(PYTHON) scripts/record_tonegrid_multi_active_nam_checkpoint.py apply

verify-tonegrid-multi-active-nam-checkpoint:
	$(PYTHON) scripts/record_tonegrid_multi_active_nam_checkpoint.py verify

test-tonegrid-multi-active-nam-checkpoint:
	$(PYTHON) scripts/test_tonegrid_multi_active_nam_checkpoint.py

# ToneGrid browser/WASM parameterized effect-scene research ledger.
.PHONY: plan-tonegrid-browser-scene-checkpoint \
	apply-tonegrid-browser-scene-checkpoint \
	verify-tonegrid-browser-scene-checkpoint \
	test-tonegrid-browser-scene-checkpoint
plan-tonegrid-browser-scene-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_scene_checkpoint.py plan

apply-tonegrid-browser-scene-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_scene_checkpoint.py apply

verify-tonegrid-browser-scene-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_scene_checkpoint.py verify

test-tonegrid-browser-scene-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_scene_checkpoint.py

# ToneGrid browser/WASM schema-v3 effect-scene research ledger.
.PHONY: plan-tonegrid-browser-scene-v3-checkpoint \
	apply-tonegrid-browser-scene-v3-checkpoint \
	verify-tonegrid-browser-scene-v3-checkpoint \
	test-tonegrid-browser-scene-v3-checkpoint
plan-tonegrid-browser-scene-v3-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_scene_v3_checkpoint.py plan

apply-tonegrid-browser-scene-v3-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_scene_v3_checkpoint.py apply

verify-tonegrid-browser-scene-v3-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_scene_v3_checkpoint.py verify

test-tonegrid-browser-scene-v3-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_scene_v3_checkpoint.py

# ToneGrid browser/WASM schema-v9 Standard Delay scene research ledger.
.PHONY: plan-tonegrid-browser-scene-v9-checkpoint \
	apply-tonegrid-browser-scene-v9-checkpoint \
	verify-tonegrid-browser-scene-v9-checkpoint \
	test-tonegrid-browser-scene-v9-checkpoint
plan-tonegrid-browser-scene-v9-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_scene_v9_checkpoint.py plan

apply-tonegrid-browser-scene-v9-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_scene_v9_checkpoint.py apply

verify-tonegrid-browser-scene-v9-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_scene_v9_checkpoint.py verify

test-tonegrid-browser-scene-v9-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_scene_v9_checkpoint.py

# ToneGrid browser/WASM schema-v10 Tone Tilt preset/scene research ledger.
.PHONY: plan-tonegrid-browser-scene-v10-checkpoint \
	apply-tonegrid-browser-scene-v10-checkpoint \
	verify-tonegrid-browser-scene-v10-checkpoint \
	test-tonegrid-browser-scene-v10-checkpoint
plan-tonegrid-browser-scene-v10-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_scene_v10_checkpoint.py plan

apply-tonegrid-browser-scene-v10-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_scene_v10_checkpoint.py apply

verify-tonegrid-browser-scene-v10-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_scene_v10_checkpoint.py verify

test-tonegrid-browser-scene-v10-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_scene_v10_checkpoint.py

# ToneGrid browser native-preset-v2 import research ledger.
.PHONY: plan-tonegrid-browser-preset-v2-checkpoint \
	apply-tonegrid-browser-preset-v2-checkpoint \
	verify-tonegrid-browser-preset-v2-checkpoint \
	test-tonegrid-browser-preset-v2-checkpoint
plan-tonegrid-browser-preset-v2-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_preset_v2_checkpoint.py plan

apply-tonegrid-browser-preset-v2-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_preset_v2_checkpoint.py apply

verify-tonegrid-browser-preset-v2-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_preset_v2_checkpoint.py verify

test-tonegrid-browser-preset-v2-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_preset_v2_checkpoint.py

# ToneGrid per-slot browser NAM normalization and trim metadata ledger.
.PHONY: plan-tonegrid-browser-nam-normalization-checkpoint \
	apply-tonegrid-browser-nam-normalization-checkpoint \
	verify-tonegrid-browser-nam-normalization-checkpoint \
	test-tonegrid-browser-nam-normalization-checkpoint
plan-tonegrid-browser-nam-normalization-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_normalization_checkpoint.py plan

apply-tonegrid-browser-nam-normalization-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_normalization_checkpoint.py apply

verify-tonegrid-browser-nam-normalization-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_normalization_checkpoint.py verify

test-tonegrid-browser-nam-normalization-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_nam_normalization_checkpoint.py

# ToneGrid Dattorro browser/WASM picker and continuity research ledger.
.PHONY: plan-tonegrid-dattorro-browser-checkpoint \
	apply-tonegrid-dattorro-browser-checkpoint \
	verify-tonegrid-dattorro-browser-checkpoint \
	test-tonegrid-dattorro-browser-checkpoint
plan-tonegrid-dattorro-browser-checkpoint:
	$(PYTHON) scripts/record_tonegrid_dattorro_browser_checkpoint.py plan

apply-tonegrid-dattorro-browser-checkpoint:
	$(PYTHON) scripts/record_tonegrid_dattorro_browser_checkpoint.py apply

verify-tonegrid-dattorro-browser-checkpoint:
	$(PYTHON) scripts/record_tonegrid_dattorro_browser_checkpoint.py verify

test-tonegrid-dattorro-browser-checkpoint:
	$(PYTHON) scripts/test_tonegrid_dattorro_browser_checkpoint.py

# ToneGrid native/browser Grunt Boost preset-v2 research ledger.
.PHONY: plan-tonegrid-grunt-preset-checkpoint \
	apply-tonegrid-grunt-preset-checkpoint \
	verify-tonegrid-grunt-preset-checkpoint \
	test-tonegrid-grunt-preset-checkpoint
plan-tonegrid-grunt-preset-checkpoint:
	$(PYTHON) scripts/record_tonegrid_grunt_preset_checkpoint.py plan

apply-tonegrid-grunt-preset-checkpoint:
	$(PYTHON) scripts/record_tonegrid_grunt_preset_checkpoint.py apply

verify-tonegrid-grunt-preset-checkpoint:
	$(PYTHON) scripts/record_tonegrid_grunt_preset_checkpoint.py verify

test-tonegrid-grunt-preset-checkpoint:
	$(PYTHON) scripts/test_tonegrid_grunt_preset_checkpoint.py

# ToneGrid bounded browser processed-take recording research ledger.
.PHONY: plan-tonegrid-session-recorder-checkpoint \
	apply-tonegrid-session-recorder-checkpoint \
	verify-tonegrid-session-recorder-checkpoint \
	test-tonegrid-session-recorder-checkpoint
plan-tonegrid-session-recorder-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_recorder_checkpoint.py plan

apply-tonegrid-session-recorder-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_recorder_checkpoint.py apply

verify-tonegrid-session-recorder-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_recorder_checkpoint.py verify

test-tonegrid-session-recorder-checkpoint:
	$(PYTHON) scripts/test_tonegrid_session_recorder_checkpoint.py

# Paired browser DI and processed-output recording research ledger.
.PHONY: plan-tonegrid-paired-session-recorder-checkpoint \
	apply-tonegrid-paired-session-recorder-checkpoint \
	verify-tonegrid-paired-session-recorder-checkpoint \
	test-tonegrid-paired-session-recorder-checkpoint
plan-tonegrid-paired-session-recorder-checkpoint:
	$(PYTHON) scripts/record_tonegrid_paired_session_recorder_checkpoint.py plan

apply-tonegrid-paired-session-recorder-checkpoint:
	$(PYTHON) scripts/record_tonegrid_paired_session_recorder_checkpoint.py apply

verify-tonegrid-paired-session-recorder-checkpoint:
	$(PYTHON) scripts/record_tonegrid_paired_session_recorder_checkpoint.py verify

test-tonegrid-paired-session-recorder-checkpoint:
	$(PYTHON) scripts/test_tonegrid_paired_session_recorder_checkpoint.py

# Live microphone and pre-armed project/lane browser recorder research ledger.
.PHONY: plan-tonegrid-live-session-recorder-checkpoint \
	apply-tonegrid-live-session-recorder-checkpoint \
	verify-tonegrid-live-session-recorder-checkpoint \
	test-tonegrid-live-session-recorder-checkpoint
plan-tonegrid-live-session-recorder-checkpoint:
	$(PYTHON) scripts/record_tonegrid_live_session_recorder_checkpoint.py plan

apply-tonegrid-live-session-recorder-checkpoint:
	$(PYTHON) scripts/record_tonegrid_live_session_recorder_checkpoint.py apply

verify-tonegrid-live-session-recorder-checkpoint:
	$(PYTHON) scripts/record_tonegrid_live_session_recorder_checkpoint.py verify

test-tonegrid-live-session-recorder-checkpoint:
	$(PYTHON) scripts/test_tonegrid_live_session_recorder_checkpoint.py

# Portable local manifest for restoring the paired browser take bundle.
.PHONY: plan-tonegrid-session-manifest-checkpoint \
	apply-tonegrid-session-manifest-checkpoint \
	verify-tonegrid-session-manifest-checkpoint \
	test-tonegrid-session-manifest-checkpoint
plan-tonegrid-session-manifest-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_manifest_checkpoint.py plan

apply-tonegrid-session-manifest-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_manifest_checkpoint.py apply

verify-tonegrid-session-manifest-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_manifest_checkpoint.py verify

test-tonegrid-session-manifest-checkpoint:
	$(PYTHON) scripts/test_tonegrid_session_manifest_checkpoint.py

# Bounded offline browser session timeline mix research ledger.
.PHONY: plan-tonegrid-session-mix-checkpoint \
	apply-tonegrid-session-mix-checkpoint \
	verify-tonegrid-session-mix-checkpoint \
	test-tonegrid-session-mix-checkpoint
plan-tonegrid-session-mix-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_mix_checkpoint.py plan

apply-tonegrid-session-mix-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_mix_checkpoint.py apply

verify-tonegrid-session-mix-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_mix_checkpoint.py verify

test-tonegrid-session-mix-checkpoint:
	$(PYTHON) scripts/test_tonegrid_session_mix_checkpoint.py

# Bounded browser IndexedDB session-project persistence research ledger.
.PHONY: plan-tonegrid-session-store-checkpoint \
	apply-tonegrid-session-store-checkpoint \
	verify-tonegrid-session-store-checkpoint \
	test-tonegrid-session-store-checkpoint
plan-tonegrid-session-store-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_store_checkpoint.py plan

apply-tonegrid-session-store-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_store_checkpoint.py apply

verify-tonegrid-session-store-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_store_checkpoint.py verify

test-tonegrid-session-store-checkpoint:
	$(PYTHON) scripts/test_tonegrid_session_store_checkpoint.py

# Bounded pure browser session timeline delete and punch edit research ledger.
.PHONY: plan-tonegrid-session-edit-checkpoint \
	apply-tonegrid-session-edit-checkpoint \
	verify-tonegrid-session-edit-checkpoint \
	test-tonegrid-session-edit-checkpoint
plan-tonegrid-session-edit-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_edit_checkpoint.py plan

apply-tonegrid-session-edit-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_edit_checkpoint.py apply

verify-tonegrid-session-edit-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_edit_checkpoint.py verify

test-tonegrid-session-edit-checkpoint:
	$(PYTHON) scripts/test_tonegrid_session_edit_checkpoint.py

# Append-only ledger record for v2 backing-lane delete/punch editing.
.PHONY: plan-tonegrid-session-backing-edit-checkpoint \
	apply-tonegrid-session-backing-edit-checkpoint \
	verify-tonegrid-session-backing-edit-checkpoint \
	test-tonegrid-session-backing-edit-checkpoint
plan-tonegrid-session-backing-edit-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_backing_edit_checkpoint.py plan

apply-tonegrid-session-backing-edit-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_backing_edit_checkpoint.py apply

verify-tonegrid-session-backing-edit-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_backing_edit_checkpoint.py verify

test-tonegrid-session-backing-edit-checkpoint:
	$(PYTHON) scripts/test_tonegrid_session_backing_edit_checkpoint.py

# Append-only ledger record for browser session-project stale-write protection.
.PHONY: plan-tonegrid-session-compare-save-checkpoint \
	apply-tonegrid-session-compare-save-checkpoint \
	verify-tonegrid-session-compare-save-checkpoint \
	test-tonegrid-session-compare-save-checkpoint
plan-tonegrid-session-compare-save-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_compare_save_checkpoint.py plan

apply-tonegrid-session-compare-save-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_compare_save_checkpoint.py apply

verify-tonegrid-session-compare-save-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_compare_save_checkpoint.py verify

test-tonegrid-session-compare-save-checkpoint:
	$(PYTHON) scripts/test_tonegrid_session_compare_save_checkpoint.py

# Append-only ledger record for the local browser session editor.
.PHONY: plan-tonegrid-session-editor-checkpoint \
	apply-tonegrid-session-editor-checkpoint \
	verify-tonegrid-session-editor-checkpoint \
	test-tonegrid-session-editor-checkpoint
plan-tonegrid-session-editor-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_editor_checkpoint.py plan

apply-tonegrid-session-editor-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_editor_checkpoint.py apply

verify-tonegrid-session-editor-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_editor_checkpoint.py verify

test-tonegrid-session-editor-checkpoint:
	$(PYTHON) scripts/test_tonegrid_session_editor_checkpoint.py

# Append-only ledger record for bounded browser session-project WAV export.
.PHONY: plan-tonegrid-session-export-checkpoint \
	apply-tonegrid-session-export-checkpoint \
	verify-tonegrid-session-export-checkpoint \
	test-tonegrid-session-export-checkpoint
plan-tonegrid-session-export-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_export_checkpoint.py plan

apply-tonegrid-session-export-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_export_checkpoint.py apply

verify-tonegrid-session-export-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_export_checkpoint.py verify

test-tonegrid-session-export-checkpoint:
	$(PYTHON) scripts/test_tonegrid_session_export_checkpoint.py

# Append-only ledger record for validated browser session-project take punching.
.PHONY: plan-tonegrid-session-punch-checkpoint \
	apply-tonegrid-session-punch-checkpoint \
	verify-tonegrid-session-punch-checkpoint \
	test-tonegrid-session-punch-checkpoint
plan-tonegrid-session-punch-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_punch_checkpoint.py plan

apply-tonegrid-session-punch-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_punch_checkpoint.py apply

verify-tonegrid-session-punch-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_punch_checkpoint.py verify

test-tonegrid-session-punch-checkpoint:
	$(PYTHON) scripts/test_tonegrid_session_punch_checkpoint.py

# Append-only ledger record for browser session waveform navigation.
.PHONY: plan-tonegrid-session-waveform-checkpoint \
	apply-tonegrid-session-waveform-checkpoint \
	verify-tonegrid-session-waveform-checkpoint \
	test-tonegrid-session-waveform-checkpoint
plan-tonegrid-session-waveform-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_waveform_checkpoint.py plan

apply-tonegrid-session-waveform-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_waveform_checkpoint.py apply

verify-tonegrid-session-waveform-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_waveform_checkpoint.py verify

test-tonegrid-session-waveform-checkpoint:
	$(PYTHON) scripts/test_tonegrid_session_waveform_checkpoint.py

# Append-only ledger record for the rendered browser session-mix preview.
.PHONY: plan-tonegrid-session-preview-checkpoint \
	apply-tonegrid-session-preview-checkpoint \
	verify-tonegrid-session-preview-checkpoint \
	test-tonegrid-session-preview-checkpoint
plan-tonegrid-session-preview-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_preview_checkpoint.py plan

apply-tonegrid-session-preview-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_preview_checkpoint.py apply

verify-tonegrid-session-preview-checkpoint:
	$(PYTHON) scripts/record_tonegrid_session_preview_checkpoint.py verify

test-tonegrid-session-preview-checkpoint:
	$(PYTHON) scripts/test_tonegrid_session_preview_checkpoint.py

# Platform-neutral MIDI command/event core source-adoption checkpoint.
.PHONY: plan-tonegrid-midi-controller-checkpoint \
	apply-tonegrid-midi-controller-checkpoint \
	verify-tonegrid-midi-controller-checkpoint \
	test-tonegrid-midi-controller-checkpoint
plan-tonegrid-midi-controller-checkpoint:
	$(PYTHON) scripts/record_tonegrid_midi_controller_checkpoint.py plan

apply-tonegrid-midi-controller-checkpoint:
	$(PYTHON) scripts/record_tonegrid_midi_controller_checkpoint.py apply

verify-tonegrid-midi-controller-checkpoint:
	$(PYTHON) scripts/record_tonegrid_midi_controller_checkpoint.py verify

test-tonegrid-midi-controller-checkpoint:
	$(PYTHON) scripts/test_tonegrid_midi_controller_checkpoint.py

# Persisted MIDI binding-file helper source-adoption checkpoint.
.PHONY: plan-tonegrid-midi-binding-file-checkpoint \
	apply-tonegrid-midi-binding-file-checkpoint \
	verify-tonegrid-midi-binding-file-checkpoint \
	test-tonegrid-midi-binding-file-checkpoint
plan-tonegrid-midi-binding-file-checkpoint:
	$(PYTHON) scripts/record_tonegrid_midi_binding_file_checkpoint.py plan

apply-tonegrid-midi-binding-file-checkpoint:
	$(PYTHON) scripts/record_tonegrid_midi_binding_file_checkpoint.py apply

verify-tonegrid-midi-binding-file-checkpoint:
	$(PYTHON) scripts/record_tonegrid_midi_binding_file_checkpoint.py verify

test-tonegrid-midi-binding-file-checkpoint:
	$(PYTHON) scripts/record_tonegrid_midi_binding_file_checkpoint.py test

# Native Windows MIDI host source-adoption checkpoint.
.PHONY: plan-tonegrid-windows-midi-checkpoint \
	apply-tonegrid-windows-midi-checkpoint \
	verify-tonegrid-windows-midi-checkpoint \
	test-tonegrid-windows-midi-checkpoint
plan-tonegrid-windows-midi-checkpoint:
	$(PYTHON) scripts/record_tonegrid_windows_midi_checkpoint.py plan

apply-tonegrid-windows-midi-checkpoint:
	$(PYTHON) scripts/record_tonegrid_windows_midi_checkpoint.py apply

verify-tonegrid-windows-midi-checkpoint:
	$(PYTHON) scripts/record_tonegrid_windows_midi_checkpoint.py verify

test-tonegrid-windows-midi-checkpoint:
	$(PYTHON) scripts/record_tonegrid_windows_midi_checkpoint.py test

# Native Linux/JACK MIDI host source-adoption checkpoint.
.PHONY: plan-tonegrid-linux-midi-checkpoint \
	apply-tonegrid-linux-midi-checkpoint \
	verify-tonegrid-linux-midi-checkpoint \
	test-tonegrid-linux-midi-checkpoint
plan-tonegrid-linux-midi-checkpoint:
	$(PYTHON) scripts/record_tonegrid_linux_midi_checkpoint.py plan

apply-tonegrid-linux-midi-checkpoint:
	$(PYTHON) scripts/record_tonegrid_linux_midi_checkpoint.py apply

verify-tonegrid-linux-midi-checkpoint:
	$(PYTHON) scripts/record_tonegrid_linux_midi_checkpoint.py verify

test-tonegrid-linux-midi-checkpoint:
	$(PYTHON) scripts/record_tonegrid_linux_midi_checkpoint.py test

# Browser Web MIDI CC Learn and effect-toggle source-adoption checkpoint.
.PHONY: plan-tonegrid-browser-web-midi-checkpoint \
	apply-tonegrid-browser-web-midi-checkpoint \
	verify-tonegrid-browser-web-midi-checkpoint \
	test-tonegrid-browser-web-midi-checkpoint
plan-tonegrid-browser-web-midi-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_web_midi_checkpoint.py plan

apply-tonegrid-browser-web-midi-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_web_midi_checkpoint.py apply

verify-tonegrid-browser-web-midi-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_web_midi_checkpoint.py verify

test-tonegrid-browser-web-midi-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_web_midi_checkpoint.py test

# Browser Web MIDI Program Change recall into saved local presets.
.PHONY: plan-tonegrid-browser-web-midi-program-checkpoint \
	apply-tonegrid-browser-web-midi-program-checkpoint \
	verify-tonegrid-browser-web-midi-program-checkpoint \
	test-tonegrid-browser-web-midi-program-checkpoint
plan-tonegrid-browser-web-midi-program-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_web_midi_program_checkpoint.py plan

apply-tonegrid-browser-web-midi-program-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_web_midi_program_checkpoint.py apply

verify-tonegrid-browser-web-midi-program-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_web_midi_program_checkpoint.py verify

test-tonegrid-browser-web-midi-program-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_web_midi_program_checkpoint.py test

# Native content-addressed NAM multi-model pack adoption checkpoint.
.PHONY: plan-tonegrid-native-nam-pack-checkpoint \
	apply-tonegrid-native-nam-pack-checkpoint \
	verify-tonegrid-native-nam-pack-checkpoint \
	test-tonegrid-native-nam-pack-checkpoint
plan-tonegrid-native-nam-pack-checkpoint:
	$(PYTHON) scripts/record_tonegrid_native_nam_pack_checkpoint.py plan

apply-tonegrid-native-nam-pack-checkpoint:
	$(PYTHON) scripts/record_tonegrid_native_nam_pack_checkpoint.py apply

verify-tonegrid-native-nam-pack-checkpoint:
	$(PYTHON) scripts/record_tonegrid_native_nam_pack_checkpoint.py verify

test-tonegrid-native-nam-pack-checkpoint:
	$(PYTHON) scripts/record_tonegrid_native_nam_pack_checkpoint.py test

# Published Windows/Linux native NAM pack CLI import/list checkpoint.
.PHONY: plan-tonegrid-native-nam-pack-cli-checkpoint \
	apply-tonegrid-native-nam-pack-cli-checkpoint \
	verify-tonegrid-native-nam-pack-cli-checkpoint \
	test-tonegrid-native-nam-pack-cli-checkpoint
plan-tonegrid-native-nam-pack-cli-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_pack_cli_checkpoint.py plan

apply-tonegrid-native-nam-pack-cli-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_pack_cli_checkpoint.py apply

verify-tonegrid-native-nam-pack-cli-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_pack_cli_checkpoint.py verify

test-tonegrid-native-nam-pack-cli-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_pack_cli_checkpoint.py test

# Published native NAM pack import and complete-scan resource measurements.
.PHONY: plan-tonegrid-nam-pack-resource-checkpoint \
	apply-tonegrid-nam-pack-resource-checkpoint \
	verify-tonegrid-nam-pack-resource-checkpoint \
	test-tonegrid-nam-pack-resource-checkpoint
plan-tonegrid-nam-pack-resource-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_pack_resource_checkpoint.py plan

apply-tonegrid-nam-pack-resource-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_pack_resource_checkpoint.py apply

verify-tonegrid-nam-pack-resource-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_pack_resource_checkpoint.py verify

test-tonegrid-nam-pack-resource-checkpoint:
	$(PYTHON) scripts/record_tonegrid_nam_pack_resource_checkpoint.py test

# ToneGrid browser recording-start tone snapshot research ledger.
.PHONY: plan-tonegrid-browser-tone-snapshot-checkpoint \
	apply-tonegrid-browser-tone-snapshot-checkpoint \
	verify-tonegrid-browser-tone-snapshot-checkpoint \
	test-tonegrid-browser-tone-snapshot-checkpoint
plan-tonegrid-browser-tone-snapshot-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_tone_snapshot_checkpoint.py plan

apply-tonegrid-browser-tone-snapshot-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_tone_snapshot_checkpoint.py apply

verify-tonegrid-browser-tone-snapshot-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_tone_snapshot_checkpoint.py verify

test-tonegrid-browser-tone-snapshot-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_tone_snapshot_checkpoint.py

# ToneGrid browser recording-start tone apply research ledger.
.PHONY: plan-tonegrid-browser-tone-apply-checkpoint \
	apply-tonegrid-browser-tone-apply-checkpoint \
	verify-tonegrid-browser-tone-apply-checkpoint \
	test-tonegrid-browser-tone-apply-checkpoint
plan-tonegrid-browser-tone-apply-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_tone_apply_checkpoint.py plan

apply-tonegrid-browser-tone-apply-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_tone_apply_checkpoint.py apply

verify-tonegrid-browser-tone-apply-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_tone_apply_checkpoint.py verify

test-tonegrid-browser-tone-apply-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_tone_apply_checkpoint.py

# ToneGrid browser diagnostic export research ledger.
.PHONY: plan-tonegrid-diagnostics-checkpoint \
	apply-tonegrid-diagnostics-checkpoint \
	verify-tonegrid-diagnostics-checkpoint \
	test-tonegrid-diagnostics-checkpoint
plan-tonegrid-diagnostics-checkpoint:
	$(PYTHON) scripts/record_tonegrid_diagnostics_checkpoint.py plan

apply-tonegrid-diagnostics-checkpoint:
	$(PYTHON) scripts/record_tonegrid_diagnostics_checkpoint.py apply

verify-tonegrid-diagnostics-checkpoint:
	$(PYTHON) scripts/record_tonegrid_diagnostics_checkpoint.py verify

test-tonegrid-diagnostics-checkpoint:
	$(PYTHON) scripts/test_tonegrid_diagnostics_checkpoint.py

# ToneGrid validated browser-native preset summary diagnostics ledger.
.PHONY: plan-tonegrid-preset-diagnostic-checkpoint \
	apply-tonegrid-preset-diagnostic-checkpoint \
	verify-tonegrid-preset-diagnostic-checkpoint \
	test-tonegrid-preset-diagnostic-checkpoint
plan-tonegrid-preset-diagnostic-checkpoint:
	$(PYTHON) scripts/record_tonegrid_preset_diagnostic_checkpoint.py plan

apply-tonegrid-preset-diagnostic-checkpoint:
	$(PYTHON) scripts/record_tonegrid_preset_diagnostic_checkpoint.py apply

verify-tonegrid-preset-diagnostic-checkpoint:
	$(PYTHON) scripts/record_tonegrid_preset_diagnostic_checkpoint.py verify

test-tonegrid-preset-diagnostic-checkpoint:
	$(PYTHON) scripts/test_tonegrid_preset_diagnostic_checkpoint.py

# Reviewed browser native-preset sharing research ledger.
.PHONY: plan-tonegrid-preset-share-checkpoint \
	apply-tonegrid-preset-share-checkpoint \
	verify-tonegrid-preset-share-checkpoint \
	test-tonegrid-preset-share-checkpoint
plan-tonegrid-preset-share-checkpoint:
	$(PYTHON) scripts/record_tonegrid_preset_share_checkpoint.py plan

apply-tonegrid-preset-share-checkpoint:
	$(PYTHON) scripts/record_tonegrid_preset_share_checkpoint.py apply

verify-tonegrid-preset-share-checkpoint:
	$(PYTHON) scripts/record_tonegrid_preset_share_checkpoint.py verify

test-tonegrid-preset-share-checkpoint:
	$(PYTHON) scripts/test_tonegrid_preset_share_checkpoint.py

# Append-only research entry for Windows/Linux portable preset sharing.
.PHONY: plan-tonegrid-native-preset-share-checkpoint \
	apply-tonegrid-native-preset-share-checkpoint \
	verify-tonegrid-native-preset-share-checkpoint \
	test-tonegrid-native-preset-share-checkpoint
plan-tonegrid-native-preset-share-checkpoint:
	$(PYTHON) scripts/record_tonegrid_native_preset_share_checkpoint.py plan

apply-tonegrid-native-preset-share-checkpoint:
	$(PYTHON) scripts/record_tonegrid_native_preset_share_checkpoint.py apply

verify-tonegrid-native-preset-share-checkpoint:
	$(PYTHON) scripts/record_tonegrid_native_preset_share_checkpoint.py verify

test-tonegrid-native-preset-share-checkpoint:
	$(PYTHON) scripts/test_tonegrid_native_preset_share_checkpoint.py

# Browser-local preset library research ledger.
.PHONY: plan-tonegrid-browser-preset-library-checkpoint \
	apply-tonegrid-browser-preset-library-checkpoint \
	verify-tonegrid-browser-preset-library-checkpoint \
	test-tonegrid-browser-preset-library-checkpoint
plan-tonegrid-browser-preset-library-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_preset_library_checkpoint.py plan

apply-tonegrid-browser-preset-library-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_preset_library_checkpoint.py apply

verify-tonegrid-browser-preset-library-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_preset_library_checkpoint.py verify

test-tonegrid-browser-preset-library-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_preset_library_checkpoint.py

# Browser-local edits to an opened saved preset research ledger.
.PHONY: plan-tonegrid-browser-preset-edit-copy-checkpoint \
	apply-tonegrid-browser-preset-edit-copy-checkpoint \
	verify-tonegrid-browser-preset-edit-copy-checkpoint \
	test-tonegrid-browser-preset-edit-copy-checkpoint
plan-tonegrid-browser-preset-edit-copy-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_preset_edit_copy_checkpoint.py plan

apply-tonegrid-browser-preset-edit-copy-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_preset_edit_copy_checkpoint.py apply

verify-tonegrid-browser-preset-edit-copy-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_preset_edit_copy_checkpoint.py verify

test-tonegrid-browser-preset-edit-copy-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_preset_edit_copy_checkpoint.py

# Flagship browser preset navigation UI-14d1 continuation ledger.
.PHONY: plan-flagship-ui-preset-navigation-checkpoint \
	apply-flagship-ui-preset-navigation-checkpoint \
	verify-flagship-ui-preset-navigation-checkpoint \
	test-flagship-ui-preset-navigation-checkpoint
plan-flagship-ui-preset-navigation-checkpoint:
	$(PYTHON) scripts/record_flagship_ui_preset_navigation_checkpoint.py plan

apply-flagship-ui-preset-navigation-checkpoint:
	$(PYTHON) scripts/record_flagship_ui_preset_navigation_checkpoint.py apply

verify-flagship-ui-preset-navigation-checkpoint:
	$(PYTHON) scripts/record_flagship_ui_preset_navigation_checkpoint.py verify

test-flagship-ui-preset-navigation-checkpoint:
	$(PYTHON) scripts/record_flagship_ui_preset_navigation_checkpoint.py test

# Native-v7 browser preset-library and share compatibility research ledger.
.PHONY: plan-tonegrid-browser-preset-v7-checkpoint \
	apply-tonegrid-browser-preset-v7-checkpoint \
	verify-tonegrid-browser-preset-v7-checkpoint \
	test-tonegrid-browser-preset-v7-checkpoint
plan-tonegrid-browser-preset-v7-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_preset_v7_checkpoint.py plan

apply-tonegrid-browser-preset-v7-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_preset_v7_checkpoint.py apply

verify-tonegrid-browser-preset-v7-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_preset_v7_checkpoint.py verify

test-tonegrid-browser-preset-v7-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_preset_v7_checkpoint.py

# Browser NAM input-compensation and preset-library research ledger.
.PHONY: plan-tonegrid-browser-nam-compensation-checkpoint \
	apply-tonegrid-browser-nam-compensation-checkpoint \
	verify-tonegrid-browser-nam-compensation-checkpoint \
	test-tonegrid-browser-nam-compensation-checkpoint
plan-tonegrid-browser-nam-compensation-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_compensation_checkpoint.py plan

apply-tonegrid-browser-nam-compensation-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_compensation_checkpoint.py apply

verify-tonegrid-browser-nam-compensation-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_compensation_checkpoint.py verify

test-tonegrid-browser-nam-compensation-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_nam_compensation_checkpoint.py

# Browser-local NAM attachment sidecar research ledger.
.PHONY: plan-tonegrid-browser-nam-assets-checkpoint \
	apply-tonegrid-browser-nam-assets-checkpoint \
	verify-tonegrid-browser-nam-assets-checkpoint \
	test-tonegrid-browser-nam-assets-checkpoint
plan-tonegrid-browser-nam-assets-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_assets_checkpoint.py plan

apply-tonegrid-browser-nam-assets-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_assets_checkpoint.py apply

verify-tonegrid-browser-nam-assets-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_assets_checkpoint.py verify

test-tonegrid-browser-nam-assets-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_nam_assets_checkpoint.py

# ToneGrid full-source inventory and browser NAM multi-model pack ledger.
.PHONY: plan-tonegrid-full-source-checkpoint \
	apply-tonegrid-full-source-checkpoint \
	verify-tonegrid-full-source-checkpoint \
	test-tonegrid-full-source-checkpoint
plan-tonegrid-full-source-checkpoint:
	$(PYTHON) scripts/record_tonegrid_full_source_checkpoint.py plan

apply-tonegrid-full-source-checkpoint:
	$(PYTHON) scripts/record_tonegrid_full_source_checkpoint.py apply

verify-tonegrid-full-source-checkpoint:
	$(PYTHON) scripts/record_tonegrid_full_source_checkpoint.py verify

test-tonegrid-full-source-checkpoint:
	$(PYTHON) scripts/test_tonegrid_full_source_checkpoint.py

# Pinned ToneGrid MP3, backing-video, localization, skin, and Audio Insert audit.
.PHONY: plan-tonegrid-source-extension-checkpoint \
	apply-tonegrid-source-extension-checkpoint \
	verify-tonegrid-source-extension-checkpoint \
	test-tonegrid-source-extension-checkpoint
plan-tonegrid-source-extension-checkpoint:
	$(PYTHON) scripts/record_tonegrid_source_extension_checkpoint.py plan

apply-tonegrid-source-extension-checkpoint:
	$(PYTHON) scripts/record_tonegrid_source_extension_checkpoint.py apply

verify-tonegrid-source-extension-checkpoint:
	$(PYTHON) scripts/record_tonegrid_source_extension_checkpoint.py verify

test-tonegrid-source-extension-checkpoint:
	$(PYTHON) scripts/test_tonegrid_source_extension_checkpoint.py

# Published bounded browser localization packs and their pinned-source ledger.
.PHONY: plan-tonegrid-localization-checkpoint \
	apply-tonegrid-localization-checkpoint \
	verify-tonegrid-localization-checkpoint \
	test-tonegrid-localization-checkpoint
plan-tonegrid-localization-checkpoint:
	$(PYTHON) scripts/record_tonegrid_localization_checkpoint.py plan

apply-tonegrid-localization-checkpoint:
	$(PYTHON) scripts/record_tonegrid_localization_checkpoint.py apply

verify-tonegrid-localization-checkpoint:
	$(PYTHON) scripts/record_tonegrid_localization_checkpoint.py verify

test-tonegrid-localization-checkpoint:
	$(PYTHON) scripts/test_tonegrid_localization_checkpoint.py

# Browser processor/preset localization status and preserved follow-up queue.
.PHONY: plan-tonegrid-processor-localization-checkpoint \
	apply-tonegrid-processor-localization-checkpoint \
	verify-tonegrid-processor-localization-checkpoint \
	test-tonegrid-processor-localization-checkpoint
plan-tonegrid-processor-localization-checkpoint:
	$(PYTHON) scripts/record_tonegrid_processor_localization_checkpoint.py plan

apply-tonegrid-processor-localization-checkpoint:
	$(PYTHON) scripts/record_tonegrid_processor_localization_checkpoint.py apply

verify-tonegrid-processor-localization-checkpoint:
	$(PYTHON) scripts/record_tonegrid_processor_localization_checkpoint.py verify

test-tonegrid-processor-localization-checkpoint:
	$(PYTHON) scripts/test_tonegrid_processor_localization_checkpoint.py

# Published bounded browser skins and the Audio Insert safety deferral.
.PHONY: plan-tonegrid-skin-insert-checkpoint \
	apply-tonegrid-skin-insert-checkpoint \
	verify-tonegrid-skin-insert-checkpoint \
	test-tonegrid-skin-insert-checkpoint
plan-tonegrid-skin-insert-checkpoint:
	$(PYTHON) scripts/record_tonegrid_skin_insert_checkpoint.py plan

apply-tonegrid-skin-insert-checkpoint:
	$(PYTHON) scripts/record_tonegrid_skin_insert_checkpoint.py apply

verify-tonegrid-skin-insert-checkpoint:
	$(PYTHON) scripts/record_tonegrid_skin_insert_checkpoint.py verify

test-tonegrid-skin-insert-checkpoint:
	$(PYTHON) scripts/test_tonegrid_skin_insert_checkpoint.py

# Global input gate and final output peak research ledger.
.PHONY: plan-tonegrid-global-input-stage-checkpoint \
	apply-tonegrid-global-input-stage-checkpoint \
	verify-tonegrid-global-input-stage-checkpoint \
	test-tonegrid-global-input-stage-checkpoint
plan-tonegrid-global-input-stage-checkpoint:
	$(PYTHON) scripts/record_tonegrid_global_input_stage_checkpoint.py plan

apply-tonegrid-global-input-stage-checkpoint:
	$(PYTHON) scripts/record_tonegrid_global_input_stage_checkpoint.py apply

verify-tonegrid-global-input-stage-checkpoint:
	$(PYTHON) scripts/record_tonegrid_global_input_stage_checkpoint.py verify

test-tonegrid-global-input-stage-checkpoint:
	$(PYTHON) scripts/test_tonegrid_global_input_stage_checkpoint.py

# Browser-local NAM attachment capacity research ledger.
.PHONY: plan-tonegrid-browser-nam-capacity-checkpoint \
	apply-tonegrid-browser-nam-capacity-checkpoint \
	verify-tonegrid-browser-nam-capacity-checkpoint \
	test-tonegrid-browser-nam-capacity-checkpoint
plan-tonegrid-browser-nam-capacity-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_capacity_checkpoint.py plan

apply-tonegrid-browser-nam-capacity-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_capacity_checkpoint.py apply

verify-tonegrid-browser-nam-capacity-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_capacity_checkpoint.py verify

test-tonegrid-browser-nam-capacity-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_nam_capacity_checkpoint.py

# Browser native-preset NAM binding research ledger.
.PHONY: plan-tonegrid-browser-nam-preset-binding-checkpoint \
	apply-tonegrid-browser-nam-preset-binding-checkpoint \
	verify-tonegrid-browser-nam-preset-binding-checkpoint \
	test-tonegrid-browser-nam-preset-binding-checkpoint
plan-tonegrid-browser-nam-preset-binding-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_preset_binding_checkpoint.py plan

apply-tonegrid-browser-nam-preset-binding-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_preset_binding_checkpoint.py apply

verify-tonegrid-browser-nam-preset-binding-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_preset_binding_checkpoint.py verify

test-tonegrid-browser-nam-preset-binding-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_nam_preset_binding_checkpoint.py

# Published browser-local NAM saved-stage assignment research ledger.
.PHONY: plan-tonegrid-browser-nam-assignment-checkpoint \
	apply-tonegrid-browser-nam-assignment-checkpoint \
	verify-tonegrid-browser-nam-assignment-checkpoint \
	test-tonegrid-browser-nam-assignment-checkpoint
plan-tonegrid-browser-nam-assignment-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_assignment_checkpoint.py plan

apply-tonegrid-browser-nam-assignment-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_assignment_checkpoint.py apply

verify-tonegrid-browser-nam-assignment-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_assignment_checkpoint.py verify

test-tonegrid-browser-nam-assignment-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_nam_assignment_checkpoint.py

# Published browser-local faceplate/control/LED geometry research ledger.
.PHONY: plan-tonegrid-browser-skin-geometry-checkpoint \
	apply-tonegrid-browser-skin-geometry-checkpoint \
	verify-tonegrid-browser-skin-geometry-checkpoint \
	test-tonegrid-browser-skin-geometry-checkpoint
plan-tonegrid-browser-skin-geometry-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_skin_geometry_checkpoint.py plan

apply-tonegrid-browser-skin-geometry-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_skin_geometry_checkpoint.py apply

verify-tonegrid-browser-skin-geometry-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_skin_geometry_checkpoint.py verify

test-tonegrid-browser-skin-geometry-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_skin_geometry_checkpoint.py

# Browser NAM normalization and Amp EQ live-update research ledger.
.PHONY: plan-tonegrid-browser-nam-output-settings-checkpoint \
	apply-tonegrid-browser-nam-output-settings-checkpoint \
	verify-tonegrid-browser-nam-output-settings-checkpoint \
	test-tonegrid-browser-nam-output-settings-checkpoint
plan-tonegrid-browser-nam-output-settings-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_output_settings_checkpoint.py plan

apply-tonegrid-browser-nam-output-settings-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_output_settings_checkpoint.py apply

verify-tonegrid-browser-nam-output-settings-checkpoint:
	$(PYTHON) scripts/record_tonegrid_browser_nam_output_settings_checkpoint.py verify

test-tonegrid-browser-nam-output-settings-checkpoint:
	$(PYTHON) scripts/test_tonegrid_browser_nam_output_settings_checkpoint.py

# ToneGrid Linux JACK preset-host diagnostics ledger.
.PHONY: plan-tonegrid-linux-jack-diagnostics-checkpoint \
	apply-tonegrid-linux-jack-diagnostics-checkpoint \
	verify-tonegrid-linux-jack-diagnostics-checkpoint \
	test-tonegrid-linux-jack-diagnostics-checkpoint
plan-tonegrid-linux-jack-diagnostics-checkpoint:
	$(PYTHON) scripts/record_tonegrid_linux_jack_diagnostics.py plan

apply-tonegrid-linux-jack-diagnostics-checkpoint:
	$(PYTHON) scripts/record_tonegrid_linux_jack_diagnostics.py apply

verify-tonegrid-linux-jack-diagnostics-checkpoint:
	$(PYTHON) scripts/record_tonegrid_linux_jack_diagnostics.py verify

test-tonegrid-linux-jack-diagnostics-checkpoint:
	$(PYTHON) scripts/test_tonegrid_linux_jack_diagnostics.py

# ToneGrid Windows WASAPI diagnostics ledger.
.PHONY: plan-tonegrid-windows-wasapi-diagnostics-checkpoint \
	apply-tonegrid-windows-wasapi-diagnostics-checkpoint \
	verify-tonegrid-windows-wasapi-diagnostics-checkpoint \
	test-tonegrid-windows-wasapi-diagnostics-checkpoint
plan-tonegrid-windows-wasapi-diagnostics-checkpoint:
	$(PYTHON) scripts/record_tonegrid_windows_wasapi_diagnostics_checkpoint.py plan

apply-tonegrid-windows-wasapi-diagnostics-checkpoint:
	$(PYTHON) scripts/record_tonegrid_windows_wasapi_diagnostics_checkpoint.py apply

verify-tonegrid-windows-wasapi-diagnostics-checkpoint:
	$(PYTHON) scripts/record_tonegrid_windows_wasapi_diagnostics_checkpoint.py verify

test-tonegrid-windows-wasapi-diagnostics-checkpoint:
	$(PYTHON) scripts/test_tonegrid_windows_wasapi_diagnostics_checkpoint.py

# Bass Rack analyzer implementation research ledger.
.PHONY: plan-bass-rack-analyzer-checkpoint \
	apply-bass-rack-analyzer-checkpoint \
	verify-bass-rack-analyzer-checkpoint \
	test-bass-rack-analyzer-checkpoint
plan-bass-rack-analyzer-checkpoint:
	$(PYTHON) scripts/record_bass_rack_analyzer_checkpoint.py plan

apply-bass-rack-analyzer-checkpoint:
	$(PYTHON) scripts/record_bass_rack_analyzer_checkpoint.py apply

verify-bass-rack-analyzer-checkpoint:
	$(PYTHON) scripts/record_bass_rack_analyzer_checkpoint.py verify

test-bass-rack-analyzer-checkpoint:
	$(PYTHON) scripts/test_bass_rack_analyzer_checkpoint.py
