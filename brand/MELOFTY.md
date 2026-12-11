# Melofty

### AXOM MAX reverb control documentation gap (REV-17, 2026-12-08)

The exact-model [AXOM MAX User Manual V1.7.4](https://cdn.rockboard.de/nos/data/erp/Artikell_PDF/Manual_PDF/Melofty/EN/MEL_AXOM_MAX_Manual_EN.pdf),
dated 2026-08-31, describes the dual effect chains, nine slots per chain, and
a live CPU-resource display. Searchable manual text does not identify the
reverb model list or model-specific Mix, Predelay, damping/filter, bypass-tail,
or spillover controls. Reverb is mentioned as a post-preamp FX-loop example,
which does not establish individual settings. A rehosted quick-guide
transcription and review/demo provide leads such as REVERB, HQ REVERB, Spring,
and Ambient, but are not manufacturer control specifications. Installed
firmware and exact reverb behavior remain unknown.

## AXOM MAX — effect catalogue documentation gap

The exact-model *MELOFTY Axom Max User Manual* identifies revision V1.7.4, dated 2026-08-31. Melofty's official downloads page lists Axom Max firmware, Axom Controller, and MELOFTY App V1.9.2 dated 2026-10-27, but does not tie app release notes to a specific hardware model or establish installed device firmware.

The manual explains picker structure without providing a complete category taxonomy or effect inventory. Page 12 says the picker presents categories and model names; it documents A/B chains with nine slots each, repeatable module loading, dynamically enforced availability (unavailable entries are greyed out), and a CPU-use display. It gives no numeric DSP thresholds or per-effect CPU figures. Page 17 separately names Inst.Sim, Synth, Amp, Cab, and Amp & Cab lists but does not enumerate their models or the other picker categories.

Pages 18–19 say Delay and Mod effects may tempo-sync and distinguish preset-local from global tempo. Pages 22–23 describe assigning parameters to EXP1/EXP2/EXP3 and setting assignment minimum/maximum values, but publish no per-model parameter bounds/defaults. Pages 27–28 describe DeepSynth Quick Presets as system presets for instrument-simulation and synthesizer tones, without named algorithms or control tables. These sources do not establish note-tracking polyphony, tracking latency, or effect-specific DSP.

Page 55 reports 19 modules and 880+ total effect models. A Warwick dealer listing separately advertises over 130 effect models. The two figures have different, undefined counting scopes; do not reconcile them by inference. Neither source provides an authoritative effect-name/control table. Keep Axom algorithm names, full picker taxonomy, per-model parameter ranges/defaults, routing limits beyond the documented chain structure, per-effect CPU, and latency unknown. The project's existing related generic effects are not confirmed Axom matches.

### Delay High/Low Cut release-note lead (checked 2026-12-11)

The official MELOFTY App Store history lists app V1.9.2 on 2026-10-26 and says
Delay gained a 1/64–1/1 time range and High/Low Cut. It does not identify the
Delay model, filter placement or slope, control ranges/defaults, firmware
requirements, or DSP. The official downloads page lists firmware/controller/app
V1.9.2 dated 2026-10-27, but an app version is not proof of firmware installed
on an AXOM MAX. Keep the exact hardware control mapping unknown.

TabletFX now exposes project-authored repeat-path Low/High Cut controls on its
existing generic Standard Delay at Delay ID 21. They default Off; the project
reference values are 120 Hz and 6 kHz. Project bounds are 20–1,000 Hz and
2–20 kHz at 48 kHz, subject to sample-rate limits. First-order filters affect
the feedback signal written to the delay ring; the first dry pass remains
unchanged. This is related generic functionality, not a named AXOM algorithm,
setting, routing claim, DSP match, or sound parity.

Source: [MELOFTY App Store version history](https://apps.apple.com/de/app/melofty/id6762972347?platform=ipad) — V1.9.2 notes dated 2026-10-26; [official downloads](https://www.meloftyaudio.com/support/downloads) — V1.9.2 entries dated 2026-10-27; installed hardware firmware unknown.

### Spring reverb lead (2026-12-08)

The official V1.7.4 manual does not enumerate effect model names or provide a
model-specific spring control table. A recent independent Bonedo review/demo
labels one factory-preset sample “Spring Reverb & Tremolo”; that is a useful
lead, not authoritative confirmation of the menu name, algorithm, controls, or
current V1.9.2 firmware behavior. Keep the Axom spring model identity and
settings unverified until an official effect list or device screen is
available. TabletFX's generic Spring Reverb is not an Axom implementation.

Source: [MELOFTY Axom Max User Manual V1.7.4](https://cdn.rockboard.de/nos/data/erp/Artikell_PDF/Manual_PDF/Melofty/EN/MEL_AXOM_MAX_Manual_EN.pdf) — checked 2026-12-08; [Bonedo review and demo](https://www.bonedo.de/artikel/test-melofty-axom-max-konkurrenz-fuer-line-6-neural-kemper-und-co/) — secondary, sample label only.

Sources:

- [Axom Max User Manual V1.7.4](https://cdn.rockboard.de/nos/data/erp/Artikell_PDF/Manual_PDF/Melofty/EN/MEL_AXOM_MAX_Manual_EN.pdf) — printed pp. 12, 17–19, 22–23, 27–28, and 55; dated 2026-08-31.
- [MELOFTY App Store version history](https://apps.apple.com/de/app/melofty/id6762972347?platform=ipad) — V1.9.2 app notes dated 2026-10-26; does not name the affected Delay model or exact controls.
- [Melofty official downloads](https://www.meloftyaudio.com/support/downloads) — V1.9.2 firmware/controller/app entries dated 2026-10-27; installed device firmware remains unknown.
- [Warwick Axom Max dealer listing](https://shop.warwick.de/en/effect-pedals-multi-effects-processorsmelofty-axom-max-hybrid-audio-processor) — dealer's separate “over 130 effect models” claim, not authoritative effect taxonomy.
