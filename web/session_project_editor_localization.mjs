const STORAGE_KEY = "multifx.locale.selected.v1";
const SUPPORTED_LOCALES = new Set(["en", "id"]);

const ENGLISH = Object.freeze({
  "language.label": "Language",
  "language.english": "English",
  "language.indonesian": "Bahasa Indonesia",
  "page.title": "Multifx · Session editor",
  "page.heading": "Local session editor",
  "page.intro": "Import one validated dry/processed take, keep it in this browser, and edit a sample-aligned range on a session lane. Edits autosave locally. No files are uploaded.",
  "take.heading": "Create a project from a take",
  "take.files": "Select one manifest, two WAVs, and one tone snapshot",
  "take.create": "Create local project",
  "take.hint": "A new project starts with the complete processed take on Guitar 1. Import validates the manifest and both WAV headers before saving.",
  "projects.heading": "Open a saved project",
  "projects.label": "Projects stored in this browser",
  "projects.aria": "Saved session projects",
  "projects.load": "Load project",
  "projects.refresh": "Refresh list",
  "projects.none": "No session project is open.",
  "projects.noLoaded": "No project loaded",
  "projects.current": "Current project:",
  "projects.option": "{id} · {frames} frames · {takeCount} {takeLabel}",
  "projects.takeOne": "take",
  "projects.takeMany": "takes",
  "timeline.heading": "Sample-frame timeline",
  "timeline.intro": "Drag across a lane waveform to select a sample-aligned range. Zoom and pan to reach exact edits; the numeric frame fields remain available for precise entry. Ranges are half-open: start is included and end is excluded. Erasing never ripples later audio.",
  "timeline.controls": "Waveform view controls",
  "timeline.zoomIn": "Zoom in",
  "timeline.zoomOut": "Zoom out",
  "timeline.panLeft": "Pan left",
  "timeline.panRight": "Pan right",
  "timeline.fit": "Fit session",
  "timeline.noView": "No session view",
  "timeline.view": "View {start}–{end} of {duration} frames",
  "timeline.lanes": "Session timeline lanes",
  "timeline.lane": "Lane",
  "track.guitar1": "Guitar 1",
  "track.guitar2": "Guitar 2",
  "track.backing": "Backing",
  "timeline.start": "Start frame",
  "timeline.end": "End frame (exclusive)",
  "timeline.erase": "Erase range and autosave",
  "timeline.punch": "Punch imported take and autosave",
  "timeline.export": "Prepare WAV export",
  "timeline.download": "Download stereo PCM16 WAV",
  "timeline.preview": "Preview rendered processed session mix",
  "timeline.retry": "Retry save",
  "timeline.punchHint": "To punch a take, first import its manifest, dry/processed WAVs, and tone snapshot above. Choose Guitar 1 or Guitar 2 and a valid range; the first frames of the take replace that range without moving audio after it. Backing is edited separately.",
  "timeline.exportHint": "Export uses the selected half-open frame range and mixes every non-empty guitar/backing lane with the project’s saved gain and mute settings. Rendering runs offline from attached WAVs and does not change the live audio chain.",
  "timeline.summary": "Session {id} · {rate} Hz · {frames} frames ({seconds} s) · {version}",
  "timeline.v1": "v1",
  "timeline.v2": "v2 with backing lane",
  "timeline.segment": "{start}–{end} frames · source {sourceStart}–{sourceEnd}",
  "timeline.empty": "Empty",
  "timeline.canvasAria": "{track} waveform. Drag to select a frame range.",
  "timeline.canvasTitle": "Drag across the waveform to set the half-open frame range.",
  "timeline.dragHelp": "Drag here to select frames; empty space is silence.",
  "status.loading": "Opening local project storage…",
  "status.ready": "Ready. Session files stay in this browser; no live input is opened.",
  "status.projectLoaded": "Project loaded from this browser’s local storage.",
  "status.saved": "Edit saved locally.",
  "status.conflict": "This project changed in another tab. Reload it before making more edits.",
  "status.unsaved": "Edit is still unsaved: {message}",
  "status.validatedTake": "Validated one {rate} Hz take · {frames} frames.",
  "status.punchValidating": "Validating the imported take and replacing the selected guitar range…",
  "status.punchSaving": "Saving the punched take range…",
  "status.projectCreated": "Project created and saved locally. Edits stay outside live effect processing.",
  "status.projectsRefreshed": "Local project list refreshed.",
  "status.laneEmpty": "The selected lane is empty; choose a lane with recorded segments.",
  "status.rangeValidating": "Validating attached sources and applying the range…",
  "status.rangeSaving": "Saving selected range…",
  "status.rendering": "Rendering an offline stereo mix from the local session WAVs…",
  "status.exportReady": "Prepared {frames} frames at {rate} Hz · {bytes} bytes · {tracks}. Preview or download the WAV below.",
  "resource.note": "Editing and waveform display use 0% audio callback DSP, 0 B callback audio memory, and 0 endpoint conversions. Waveform reads stream at most 16,384 frames (65,536 B for stereo PCM16) at a time and retain at most 24,576 B of peak data per lane; three 2,048 × 72 canvas surfaces use about 1.69 MiB of pixel storage before browser overhead. Offline export uses 4,096-frame chunks with at most 65,536 B of transient sample workspace and a five-minute limit; the browser-managed output Blob can be larger. The preview plays the already-rendered processed WAV through the browser media element; it does not open live guitar input or reconstruct/rerun the saved effect graph.",
  "page.return": "Return to Multifx",
  "error.createTake": "Create a session project from one validated local take first.",
  "error.duration": "Session duration must be a positive frame count.",
  "error.startInteger": "Start must be a nonnegative integer frame.",
  "error.endInteger": "End must be a nonnegative integer frame.",
  "error.frameSafe": "{label} must be a safe integer frame.",
  "error.endAfterStart": "End frame must be after start frame.",
  "error.rangeDuration": "The frame range cannot exceed the session duration.",
  "error.takeMissing": "A project take attachment is missing.",
  "error.backingMissing": "A project backing attachment is missing.",
  "error.attachmentsRequired": "A loaded session project with its local attachments is required.",
  "error.storeRequired": "A project store, loaded session project, and renderer are required.",
  "error.waveformMissing": "A waveform source file is missing from this local project.",
  "error.waveformMismatch": "A waveform source does not match its saved frame metadata.",
  "error.projectGone": "Selected session project no longer exists.",
  "error.savedProjectGone": "Saved project disappeared from local storage.",
  "error.duplicateTake": "That take is already attached to this project; import a different take.",
  "error.punchLane": "Punch an imported processed take onto Guitar 1 or Guitar 2.",
  "error.takeRate": "The imported take sample rate must match the session project.",
  "error.takeShort": "The imported take is shorter than the selected punch range.",
  "error.revisionChanged": "The project changed since it was loaded. Reload it before exporting.",
});

const INDONESIAN = Object.freeze({
  "language.label": "Bahasa",
  "language.english": "English",
  "language.indonesian": "Bahasa Indonesia",
  "page.title": "Multifx · Editor sesi",
  "page.heading": "Editor sesi lokal",
  "page.intro": "Impor satu rekaman dry/processed yang sudah divalidasi, simpan di browser ini, lalu edit rentang yang sejajar sampel pada jalur sesi. Perubahan tersimpan otomatis secara lokal. Tidak ada file yang diunggah.",
  "take.heading": "Buat proyek dari rekaman",
  "take.files": "Pilih satu manifest, dua WAV, dan satu snapshot tone",
  "take.create": "Buat proyek lokal",
  "take.hint": "Proyek baru dimulai dengan seluruh rekaman processed pada Guitar 1. Impor memvalidasi manifest dan kedua header WAV sebelum menyimpan.",
  "projects.heading": "Buka proyek tersimpan",
  "projects.label": "Proyek yang tersimpan di browser ini",
  "projects.aria": "Proyek sesi tersimpan",
  "projects.load": "Muat proyek",
  "projects.refresh": "Segarkan daftar",
  "projects.none": "Tidak ada proyek sesi yang terbuka.",
  "projects.noLoaded": "Belum ada proyek yang dimuat",
  "projects.current": "Proyek saat ini:",
  "projects.option": "{id} · {frames} frame · {takeCount} {takeLabel}",
  "projects.takeOne": "rekaman",
  "projects.takeMany": "rekaman",
  "timeline.heading": "Linimasa frame sampel",
  "timeline.intro": "Seret melintasi gelombang jalur untuk memilih rentang yang sejajar dengan sampel. Gunakan zoom dan geser untuk mengatur edit secara tepat; kolom nomor frame tetap tersedia. Rentang menggunakan batas akhir eksklusif: frame awal termasuk, frame akhir tidak termasuk. Menghapus rentang tidak menggeser audio setelahnya.",
  "timeline.controls": "Kontrol tampilan gelombang",
  "timeline.zoomIn": "Perbesar",
  "timeline.zoomOut": "Perkecil",
  "timeline.panLeft": "Geser ke kiri",
  "timeline.panRight": "Geser ke kanan",
  "timeline.fit": "Tampilkan seluruh sesi",
  "timeline.noView": "Belum ada tampilan sesi",
  "timeline.view": "Tampilan {start}–{end} dari {duration} frame",
  "timeline.lanes": "Jalur linimasa sesi",
  "timeline.lane": "Jalur",
  "track.guitar1": "Gitar 1",
  "track.guitar2": "Gitar 2",
  "track.backing": "Pengiring",
  "timeline.start": "Frame awal",
  "timeline.end": "Frame akhir (eksklusif)",
  "timeline.erase": "Hapus rentang dan simpan otomatis",
  "timeline.punch": "Sisipkan rekaman dan simpan otomatis",
  "timeline.export": "Siapkan ekspor WAV",
  "timeline.download": "Unduh WAV stereo PCM16",
  "timeline.preview": "Pratinjau campuran sesi processed yang dirender",
  "timeline.retry": "Coba simpan lagi",
  "timeline.punchHint": "Untuk menyisipkan rekaman, impor dahulu manifest, WAV dry/processed, dan snapshot tone di atas. Pilih Guitar 1 atau Guitar 2 serta rentang yang valid; frame awal rekaman menggantikan rentang itu tanpa menggeser audio setelahnya. Jalur pengiring diedit terpisah.",
  "timeline.exportHint": "Ekspor menggunakan rentang frame setengah terbuka yang dipilih dan mencampur setiap jalur gitar/pengiring yang berisi audio dengan pengaturan gain dan mute tersimpan. Render berjalan offline dari WAV terlampir dan tidak mengubah rantai audio langsung.",
  "timeline.summary": "Sesi {id} · {rate} Hz · {frames} frame ({seconds} dtk) · {version}",
  "timeline.v1": "v1",
  "timeline.v2": "v2 dengan jalur pengiring",
  "timeline.segment": "frame {start}–{end} · sumber {sourceStart}–{sourceEnd}",
  "timeline.empty": "Kosong",
  "timeline.canvasAria": "Gelombang {track}. Seret untuk memilih rentang frame.",
  "timeline.canvasTitle": "Seret melintasi gelombang untuk mengatur rentang frame dengan batas akhir eksklusif.",
  "timeline.dragHelp": "Seret di sini untuk memilih frame; ruang kosong berarti hening.",
  "status.loading": "Membuka penyimpanan proyek lokal…",
  "status.ready": "Siap. File sesi tetap di browser ini; input langsung tidak dibuka.",
  "status.projectLoaded": "Proyek dimuat dari penyimpanan lokal browser ini.",
  "status.saved": "Perubahan disimpan secara lokal.",
  "status.conflict": "Proyek ini berubah di tab lain. Muat ulang sebelum mengedit lagi.",
  "status.unsaved": "Perubahan belum tersimpan: {message}",
  "status.validatedTake": "Satu rekaman {rate} Hz tervalidasi · {frames} frame.",
  "status.punchValidating": "Memvalidasi rekaman impor dan mengganti rentang gitar yang dipilih…",
  "status.punchSaving": "Menyimpan rentang rekaman yang disisipkan…",
  "status.projectCreated": "Proyek dibuat dan disimpan secara lokal. Perubahan tidak masuk ke pemrosesan efek langsung.",
  "status.projectsRefreshed": "Daftar proyek lokal diperbarui.",
  "status.laneEmpty": "Jalur yang dipilih kosong; pilih jalur yang berisi segmen rekaman.",
  "status.rangeValidating": "Memvalidasi sumber terlampir dan menerapkan rentang…",
  "status.rangeSaving": "Menyimpan rentang yang dipilih…",
  "status.rendering": "Merender campuran stereo offline dari WAV sesi lokal…",
  "status.exportReady": "Menyiapkan {frames} frame pada {rate} Hz · {bytes} byte · {tracks}. Pratinjau atau unduh WAV di bawah.",
  "resource.note": "Pengeditan dan tampilan gelombang menggunakan DSP callback audio 0%, memori audio callback 0 B, dan 0 konversi perangkat. Pembacaan gelombang memproses maksimal 16.384 frame (65.536 B untuk stereo PCM16) sekaligus dan menyimpan maksimal 24.576 B data puncak per jalur; tiga kanvas 2.048 × 72 memakai sekitar 1,69 MiB penyimpanan piksel sebelum overhead browser. Ekspor offline memakai potongan 4.096 frame dengan ruang kerja sampel sementara maksimal 65.536 B dan batas lima menit; Blob keluaran yang dikelola browser dapat lebih besar. Pratinjau memutar WAV processed yang sudah dirender melalui elemen media browser; pratinjau tidak membuka input gitar langsung atau membangun ulang/menjalankan ulang graph efek tersimpan.",
  "page.return": "Kembali ke Multifx",
  "error.createTake": "Buat proyek sesi terlebih dahulu dari satu rekaman lokal yang tervalidasi.",
  "error.duration": "Durasi sesi harus berupa jumlah frame positif.",
  "error.startInteger": "Frame awal harus berupa bilangan bulat nonnegatif.",
  "error.endInteger": "Frame akhir harus berupa bilangan bulat nonnegatif.",
  "error.frameSafe": "{label} harus berupa frame bilangan bulat yang aman.",
  "error.endAfterStart": "Frame akhir harus setelah frame awal.",
  "error.rangeDuration": "Rentang frame tidak boleh melewati durasi sesi.",
  "error.takeMissing": "Lampiran rekaman proyek tidak ditemukan.",
  "error.backingMissing": "Lampiran sumber pengiring proyek tidak ditemukan.",
  "error.attachmentsRequired": "Proyek sesi yang dimuat beserta lampiran lokalnya diperlukan.",
  "error.storeRequired": "Penyimpanan proyek, proyek sesi yang dimuat, dan perender diperlukan.",
  "error.waveformMissing": "File sumber gelombang tidak ditemukan di proyek lokal ini.",
  "error.waveformMismatch": "Sumber gelombang tidak cocok dengan metadata frame tersimpan.",
  "error.projectGone": "Proyek sesi yang dipilih sudah tidak ada.",
  "error.savedProjectGone": "Proyek tersimpan hilang dari penyimpanan lokal.",
  "error.duplicateTake": "Rekaman itu sudah terlampir pada proyek ini; impor rekaman lain.",
  "error.punchLane": "Sisipkan rekaman processed ke Guitar 1 atau Guitar 2.",
  "error.takeRate": "Sample rate rekaman impor harus cocok dengan proyek sesi.",
  "error.takeShort": "Rekaman impor lebih pendek daripada rentang sisip yang dipilih.",
  "error.revisionChanged": "Proyek berubah sejak dimuat. Muat ulang sebelum mengekspor.",
});

const TEXT_ATTRIBUTE_BINDINGS = Object.freeze([
  ["data-editor-locale-aria-label", "aria-label"],
  ["data-editor-locale-title", "title"],
]);

const MESSAGE_KEYS_BY_ENGLISH = new Map(
  Object.entries(ENGLISH).map(([key, message]) => [message, key]),
);

function resolveLocale(storage, systemLanguages) {
  try {
    const stored = storage?.getItem(STORAGE_KEY)?.toLowerCase();
    if (SUPPORTED_LOCALES.has(stored)) return stored;
  } catch {
    // Use a system-language fallback when local storage is unavailable.
  }
  return systemLanguages.some((language) =>
    typeof language === "string" && /^id(?:-|$)/i.test(language)) ? "id" : "en";
}

function format(template, values = {}) {
  return template.replace(/\{([A-Za-z0-9_]+)\}/gu,
    (placeholder, key) => Object.hasOwn(values, key) ? String(values[key]) : placeholder);
}

export function createSessionProjectEditorLocalizer({ storage, systemLanguages = [] } = {}) {
  let locale = resolveLocale(storage, systemLanguages);
  const messages = () => locale === "id" ? INDONESIAN : ENGLISH;

  const localizer = {
    get current() { return locale; },
    get(key, values = {}) {
      const template = messages()[key] ?? ENGLISH[key] ?? key;
      return format(template, values);
    },
    select(nextLocale) {
      if (!SUPPORTED_LOCALES.has(nextLocale)) return false;
      locale = nextLocale;
      try {
        storage?.setItem(STORAGE_KEY, locale);
      } catch {
        // Localization still applies for this page when persistence is blocked.
      }
      return true;
    },
    translate(sourceMessage) {
      const exactKey = MESSAGE_KEYS_BY_ENGLISH.get(sourceMessage);
      if (exactKey) return localizer.get(exactKey);
      let match = /^(Start|End) must be a nonnegative integer frame\.$/u.exec(sourceMessage);
      if (match) return localizer.get(`error.${match[1].toLowerCase()}Integer`);
      match = /^([^\n]+) must be a safe integer frame\.$/u.exec(sourceMessage);
      if (match) return localizer.get("error.frameSafe", { label: match[1] });
      match = /^Validated one (\d+) Hz take · (\d+) frames\.$/u.exec(sourceMessage);
      if (match) return localizer.get("status.validatedTake", {
        rate: match[1], frames: match[2],
      });
      match = /^Prepared (\d+) frames at (\d+) Hz · (\d+) bytes · (.+)\. Preview or download the WAV below\.$/u.exec(sourceMessage);
      if (match) {
        const translatedTracks = match[4].split(", ").map((track) => {
          if (track === ENGLISH["track.guitar1"]) return localizer.get("track.guitar1");
          if (track === ENGLISH["track.guitar2"]) return localizer.get("track.guitar2");
          if (track === ENGLISH["track.backing"]) return localizer.get("track.backing");
          return track;
        }).join(", ");
        return localizer.get("status.exportReady", {
          frames: match[1], rate: match[2], bytes: match[3], tracks: translatedTracks,
        });
      }
      match = /^Edit is still unsaved: (.*)$/u.exec(sourceMessage);
      if (match) return localizer.get("status.unsaved", {
        message: localizer.translate(match[1]),
      });
      return sourceMessage;
    },
  };
  return Object.freeze(localizer);
}

export function applySessionProjectEditorLocale(root, localizer) {
  if (!root || typeof root.querySelectorAll !== "function" || !localizer) return;
  const document = root.ownerDocument ?? root;
  if (document.documentElement) document.documentElement.lang = localizer.current;
  if (document.title !== undefined) document.title = localizer.get("page.title");
  for (const element of root.querySelectorAll("[data-editor-locale-key]")) {
    element.textContent = localizer.get(element.getAttribute("data-editor-locale-key"));
  }
  for (const [dataAttribute, targetAttribute] of TEXT_ATTRIBUTE_BINDINGS) {
    for (const element of root.querySelectorAll(`[${dataAttribute}]`)) {
      element.setAttribute(targetAttribute,
        localizer.get(element.getAttribute(dataAttribute)));
    }
  }
}
