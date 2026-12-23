"""Optional local-only DeFormer inference adapter for practice stems.

The caller supplies a separately installed DeFormer checkout and a local
checkpoint. This module never installs packages or retrieves code or weights.
"""

from __future__ import annotations

import importlib
import hashlib
import os
import re
import shutil
import stat
import sys
import time
import uuid
from pathlib import Path
from typing import Any


STEM_IDS = (
    "drums",
    "bass",
    "vocals",
    "piano",
    "ac_guitar",
    "e_guitar",
    "wind",
    "pitched_perc",
    "keys",
    "sitar",
    "sfx",
    "strings",
)
DEFAULT_MAX_INPUT_BYTES = 128 * 1024 * 1024
DEFAULT_MAX_OUTPUT_BYTES = 384 * 1024 * 1024
DEFAULT_MAX_DURATION_SECONDS = 60.0
PROJECT_ROOT = Path(__file__).resolve().parents[1]


class DeFormerPracticeError(RuntimeError):
    """An input, runtime, or output error in the optional practice workflow."""


def _require_absolute_local_path(value: str | Path, name: str) -> Path:
    raw = os.fspath(value)
    if "://" in raw:
        raise DeFormerPracticeError(f"{name} must be a local filesystem path; URLs are not accepted")
    path = Path(raw).expanduser()
    if not path.is_absolute():
        raise DeFormerPracticeError(f"{name} must be an absolute local filesystem path")
    return path


def _require_regular_file(path: Path, name: str, *, max_bytes: int | None = None) -> Path:
    try:
        info = path.lstat()
    except OSError as error:
        raise DeFormerPracticeError(f"{name} is unavailable: {path}") from error
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
        raise DeFormerPracticeError(f"{name} must be a regular file, not a symlink or special file")
    if max_bytes is not None and info.st_size > max_bytes:
        raise DeFormerPracticeError(f"{name} exceeds the {max_bytes}-byte input limit")
    try:
        return path.resolve(strict=True)
    except OSError as error:
        raise DeFormerPracticeError(f"{name} is unavailable: {path}") from error


def _require_directory(path: Path, name: str) -> Path:
    try:
        info = path.lstat()
    except OSError as error:
        raise DeFormerPracticeError(f"{name} is unavailable: {path}") from error
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        raise DeFormerPracticeError(f"{name} must be a directory and cannot be a symlink")
    try:
        return path.resolve(strict=True)
    except OSError as error:
        raise DeFormerPracticeError(f"{name} is unavailable: {path}") from error


def _inside(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _peak_host_rss_bytes() -> int | None:
    """Return process high-water resident memory without an extra dependency."""
    if sys.platform.startswith("linux"):
        try:
            for line in Path("/proc/self/status").read_text(encoding="ascii").splitlines():
                if line.startswith("VmHWM:"):
                    return int(line.split()[1]) * 1024
        except (OSError, ValueError, IndexError):
            pass
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes

            class ProcessMemoryCounters(ctypes.Structure):
                _fields_ = [
                    ("cb", wintypes.DWORD),
                    ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            counters = ProcessMemoryCounters()
            counters.cb = ctypes.sizeof(counters)
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            psapi = ctypes.WinDLL("psapi", use_last_error=True)
            kernel32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.GetProcessMemoryInfo.argtypes = [
                wintypes.HANDLE,
                ctypes.POINTER(ProcessMemoryCounters),
                wintypes.DWORD,
            ]
            psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
            if psapi.GetProcessMemoryInfo(
                kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb
            ):
                return int(counters.PeakWorkingSetSize)
        except (AttributeError, OSError, TypeError, ValueError):
            pass
    try:
        import resource

        value = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        return value if sys.platform == "darwin" else value * 1024
    except (ImportError, OSError, ValueError):
        return None


def _load_api(deformer_root: Path) -> Any:
    package_init = deformer_root / "deformer" / "__init__.py"
    _require_regular_file(package_init, "DeFormer package initializer")
    existing = sys.modules.get("deformer")
    if existing is not None:
        module_file = getattr(existing, "__file__", None)
        if module_file is None or not _inside(Path(module_file).resolve(), deformer_root):
            raise DeFormerPracticeError(
                "a different Python package named deformer is already loaded; restart with the selected local checkout"
            )
        return existing

    root_text = str(deformer_root)
    sys.path.insert(0, root_text)
    try:
        api = importlib.import_module("deformer")
    except Exception as error:
        raise DeFormerPracticeError(
            "could not import DeFormer from the selected local checkout; install its dependencies in that environment first"
        ) from error
    finally:
        if sys.path and sys.path[0] == root_text:
            sys.path.pop(0)

    module_file = getattr(api, "__file__", None)
    if module_file is None or not _inside(Path(module_file).resolve(), deformer_root):
        raise DeFormerPracticeError("Python did not load DeFormer from the selected local checkout")
    for symbol in ("Separator", "load_model", "read_audio", "write_audio"):
        if not callable(getattr(api, symbol, None)):
            raise DeFormerPracticeError(f"the selected DeFormer package does not expose {symbol}")
    return api


class DeFormerRunner:
    """Load one explicitly selected local DeFormer model and separate local files.

    Output is placed in a new private child directory under ``output_dir``.
    Callers should give this method a session-owned directory outside the
    repository. Returned stem paths remain valid until that session directory is
    removed by its owner.
    """

    def __init__(
        self,
        deformer_root: str | Path,
        checkpoint: str | Path,
        device: str = "auto",
        *,
        max_input_bytes: int = DEFAULT_MAX_INPUT_BYTES,
        max_output_bytes: int = DEFAULT_MAX_OUTPUT_BYTES,
        max_duration_seconds: float = DEFAULT_MAX_DURATION_SECONDS,
        api: Any | None = None,
    ) -> None:
        self.deformer_root = _require_directory(
            _require_absolute_local_path(deformer_root, "DeFormer root"), "DeFormer root"
        )
        self.checkpoint = _require_regular_file(
            _require_absolute_local_path(checkpoint, "DeFormer checkpoint"),
            "DeFormer checkpoint",
        )
        if self.checkpoint.suffix.lower() not in {".pt", ".pth"}:
            raise DeFormerPracticeError("DeFormer checkpoint must use a local .pt or .pth file")
        if isinstance(max_input_bytes, bool) or not isinstance(max_input_bytes, int) or max_input_bytes <= 0:
            raise ValueError("max_input_bytes must be a positive integer")
        if isinstance(max_output_bytes, bool) or not isinstance(max_output_bytes, int) or max_output_bytes <= 0:
            raise ValueError("max_output_bytes must be a positive integer")
        if (isinstance(max_duration_seconds, bool) or
                not isinstance(max_duration_seconds, (int, float)) or
                not 0 < max_duration_seconds <= 600):
            raise ValueError("max_duration_seconds must be greater than 0 and at most 600")

        self.max_input_bytes = max_input_bytes
        self.max_output_bytes = max_output_bytes
        self.max_duration_seconds = float(max_duration_seconds)
        self.api = api if api is not None else _load_api(self.deformer_root)
        self.checkpoint_sha256 = _sha256(self.checkpoint)
        torch = getattr(self.api, "torch", None)
        if device == "auto":
            if torch is None:
                try:
                    torch = importlib.import_module("torch")
                except Exception as error:
                    raise DeFormerPracticeError(
                        "PyTorch is unavailable; install DeFormer's dependencies in the selected local environment"
                    ) from error
            device = "cuda" if torch.cuda.is_available() else "cpu"
        if not isinstance(device, str) or not re.fullmatch(r"(?:cpu|mps|cuda(?::[0-9]+)?)", device):
            raise ValueError("device must be auto, cpu, mps, cuda, or cuda:N")
        self.device = device
        if device.startswith("cuda") and torch is None:
            try:
                torch = importlib.import_module("torch")
            except Exception as error:
                raise DeFormerPracticeError(
                    "PyTorch is unavailable; install DeFormer's dependencies in the selected local environment"
                ) from error
        self.torch = torch

        started = time.perf_counter()
        try:
            self.model = self.api.load_model(str(self.checkpoint), device=self.device)
            self.separator = self.api.Separator(self.model)
        except Exception as error:
            raise DeFormerPracticeError(
                "could not load the selected local DeFormer checkpoint; no model was downloaded"
            ) from error
        self.model_load_seconds = time.perf_counter() - started
        self.model_accelerator_memory_bytes: int | None = None
        if self.device.startswith("cuda") and self.torch is not None:
            try:
                self.torch.cuda.synchronize(self.device)
                self.model_accelerator_memory_bytes = int(
                    self.torch.cuda.memory_allocated(self.device)
                )
                self.torch.cuda.reset_peak_memory_stats(self.device)
            except Exception:
                self.model_accelerator_memory_bytes = None
        self.peak_host_rss_bytes_after_model_load = _peak_host_rss_bytes()

    def _accelerator_memory_metrics(self) -> tuple[int | None, int | None]:
        if not self.device.startswith("cuda") or self.torch is None:
            return self.model_accelerator_memory_bytes, None
        try:
            self.torch.cuda.synchronize(self.device)
            return (
                self.model_accelerator_memory_bytes,
                int(self.torch.cuda.max_memory_allocated(self.device)),
            )
        except Exception:
            return self.model_accelerator_memory_bytes, None

    def separate_file(self, input_path: str | Path, output_dir: str | Path) -> dict[str, Any]:
        """Separate one local audio file to 12 ordered stem WAVs.

        The input is read in place and never copied. The caller owns the output
        root; this method creates and, on failure, removes only its fresh child.
        """
        source = _require_regular_file(
            _require_absolute_local_path(input_path, "Audio input"),
            "Audio input",
            max_bytes=self.max_input_bytes,
        )
        output_root = _require_directory(
            _require_absolute_local_path(output_dir, "Output root"), "Output root"
        )
        if _inside(output_root, PROJECT_ROOT):
            raise DeFormerPracticeError("DeFormer output must be outside the Multifx repository")

        session_dir = output_root / f"deformer-{uuid.uuid4().hex}"
        session_created = False
        try:
            session_dir.mkdir(mode=0o700, exist_ok=False)
            session_created = True
            audio = None
            processing_started = time.perf_counter()
            cpu_started = time.process_time()
            try:
                audio, sample_rate_value = self.api.read_audio(str(source))
                shape = getattr(audio, "shape", None)
                if shape is None or len(shape) < 2:
                    raise DeFormerPracticeError("DeFormer audio reader returned an invalid channel/sample shape")
                source_channels = int(shape[0])
                source_frames = int(shape[-1])
                sample_rate = int(sample_rate_value)
                if source_channels not in (1, 2) or source_frames <= 0 or sample_rate <= 0:
                    raise DeFormerPracticeError("audio must decode to non-empty mono or stereo samples")
                duration_seconds = source_frames / sample_rate
                if duration_seconds > self.max_duration_seconds:
                    raise DeFormerPracticeError(
                        f"audio is {duration_seconds:.2f} seconds; the configured limit is {self.max_duration_seconds:.2f} seconds"
                    )

                if source_channels == 1:
                    repeat = getattr(audio, "repeat", None)
                    if not callable(repeat):
                        raise DeFormerPracticeError(
                            "mono audio cannot be expanded to the stereo DeFormer input"
                        )
                    audio = repeat(2, 1)

                if self.device.startswith("cuda") and self.torch is not None:
                    try:
                        self.torch.cuda.synchronize(self.device)
                        self.torch.cuda.reset_peak_memory_stats(self.device)
                    except Exception:
                        pass
                started = time.perf_counter()
                separated = self.separator.separate(audio, sample_rate)
                if self.device.startswith("cuda") and self.torch is not None:
                    try:
                        self.torch.cuda.synchronize(self.device)
                    except Exception:
                        pass
                separation_seconds = time.perf_counter() - started
                model_accelerator_memory_bytes, peak_accelerator_memory_bytes = (
                    self._accelerator_memory_metrics()
                )
                if not isinstance(separated, dict):
                    raise DeFormerPracticeError("DeFormer did not return a stem mapping")
                missing = [stem_id for stem_id in STEM_IDS if stem_id not in separated]
                unexpected = [stem_id for stem_id in separated if stem_id not in STEM_IDS]
                if missing or unexpected:
                    raise DeFormerPracticeError(
                        f"DeFormer returned an unexpected stem set (missing={missing}, extra={unexpected})"
                    )

                stem_entries: list[dict[str, Any]] = []
                output_channels = 0
                output_frames = 0
                output_bytes = 0
                for stem_id in STEM_IDS:
                    stem = separated[stem_id]
                    shape = getattr(stem, "shape", None)
                    if shape is None or len(shape) < 2:
                        raise DeFormerPracticeError(f"DeFormer returned an invalid shape for stem {stem_id}")
                    channels = int(shape[0])
                    frames = int(shape[-1])
                    if source_channels == 1 and channels == 2:
                        mean = getattr(stem, "mean", None)
                        if not callable(mean):
                            raise DeFormerPracticeError(
                                f"DeFormer mono output could not be restored for stem {stem_id}"
                            )
                        stem = mean(dim=0, keepdim=True)
                        shape = stem.shape
                        channels = int(shape[0])
                        frames = int(shape[-1])
                    if channels not in (1, 2) or frames != source_frames:
                        raise DeFormerPracticeError(
                            f"DeFormer stem {stem_id} is not aligned to the input sample count"
                        )
                    if output_channels and channels != output_channels:
                        raise DeFormerPracticeError("DeFormer stems do not share one channel layout")
                    output_channels = channels
                    output_frames = frames

                    filename = f"{stem_id}.wav"
                    destination = session_dir / filename
                    self.api.write_audio(destination, stem, sample_rate)
                    try:
                        info = destination.lstat()
                    except OSError as error:
                        raise DeFormerPracticeError(f"DeFormer did not create stem {stem_id}") from error
                    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode) or info.st_size <= 44:
                        raise DeFormerPracticeError(f"DeFormer created an invalid WAV for stem {stem_id}")
                    with destination.open("rb") as output:
                        if output.read(12)[0:4] != b"RIFF":
                            raise DeFormerPracticeError(f"DeFormer created a non-RIFF WAV for stem {stem_id}")
                        output.seek(8)
                        if output.read(4) != b"WAVE":
                            raise DeFormerPracticeError(f"DeFormer created an invalid WAV header for stem {stem_id}")
                    output_bytes += info.st_size
                    if output_bytes > self.max_output_bytes:
                        raise DeFormerPracticeError(
                            f"DeFormer stems exceed the {self.max_output_bytes}-byte output limit"
                        )
                    stem_entries.append({"id": stem_id, "filename": filename, "path": str(destination)})

                peak_host_rss_bytes = _peak_host_rss_bytes()
                host_rss_growth_bytes = None
                if (peak_host_rss_bytes is not None and
                        self.peak_host_rss_bytes_after_model_load is not None):
                    host_rss_growth_bytes = max(
                        0,
                        peak_host_rss_bytes - self.peak_host_rss_bytes_after_model_load,
                    )
                processing_seconds = time.perf_counter() - processing_started
                cpu_seconds = time.process_time() - cpu_started
                return {
                    "session_directory": str(session_dir),
                    "sample_rate": sample_rate,
                    "channels": output_channels,
                    "source_channels": source_channels,
                    "frames": output_frames,
                    "duration_seconds": output_frames / sample_rate,
                    "separation_seconds": separation_seconds,
                    "processing_seconds": processing_seconds,
                    "cpu_seconds": cpu_seconds,
                    "model_load_seconds": self.model_load_seconds,
                    "checkpoint_sha256": self.checkpoint_sha256,
                    "device": self.device,
                    "peak_host_rss_bytes": peak_host_rss_bytes,
                    "host_rss_growth_bytes_since_model_load": host_rss_growth_bytes,
                    "model_accelerator_memory_bytes": model_accelerator_memory_bytes,
                    "peak_accelerator_memory_bytes": peak_accelerator_memory_bytes,
                    "output_bytes": output_bytes,
                    "stems": stem_entries,
                }
            finally:
                if audio is not None:
                    del audio
        except Exception:
            if session_created:
                shutil.rmtree(session_dir)
            raise
