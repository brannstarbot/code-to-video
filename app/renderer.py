import os
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path

from playwright.sync_api import sync_playwright
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name, guess_lexer
from pygments.util import ClassNotFound

# aspect -> (width, height, font_size, padding)
ASPECTS = {
    "9:16": (1080, 1920, 36, 60),
    "1:1": (1080, 1080, 32, 60),
    "16:9": (1920, 1080, 40, 80),
}

OUTPUT_DIR = Path("outputs")
FPS = 30
HOLD_SECONDS = 3.0
NEWLINE_PAUSE = 0.25
MAX_CHARS = 2000

PAGE_TEMPLATE = """<!doctype html>
<html><head><meta charset="utf-8"><style>
html, body { margin: 0; width: __W__px; height: __H__px; background: #272822; overflow: hidden; }
.wrap { box-sizing: border-box; padding: __PAD__px; width: 100%; height: 100%; }
pre { margin: 0; font-family: "JetBrains Mono", "Fira Code", Menlo, Consolas, monospace;
      font-size: __FS__px; line-height: 1.5; color: #f8f8f2; white-space: pre-wrap; word-break: break-word; }
.cursor { display: inline-block; width: 0.6em; height: 1.1em; background: #f8f8f2; vertical-align: text-bottom; }
</style></head>
<body><div class="wrap"><pre>__CODE__<span class="cursor"></span></pre></div></body></html>"""


def _pick_lexer(code: str, language: str):
    if language and language.lower() != "auto":
        try:
            return get_lexer_by_name(language)
        except ClassNotFound:
            pass
    try:
        return guess_lexer(code)
    except ClassNotFound:
        return get_lexer_by_name("text")


def _build_page(lexer, prefix: str, width: int, height: int, font_size: int, padding: int) -> str:
    formatter = HtmlFormatter(noclasses=True, style="monokai", nowrap=True)
    body = highlight(prefix, lexer, formatter)
    return (
        PAGE_TEMPLATE.replace("__W__", str(width))
        .replace("__H__", str(height))
        .replace("__FS__", str(font_size))
        .replace("__PAD__", str(padding))
        .replace("__CODE__", body)
    )


def render_video(code: str, language: str = "auto", aspect: str = "16:9", chars_per_second: float = 20.0) -> Path:
    """Render code as a typing-animation MP4 and return the output path."""
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg tidak ditemukan di PATH")
    if aspect not in ASPECTS:
        raise ValueError(f"aspect tidak didukung: {aspect}")
    if not code.strip():
        raise ValueError("kode kosong")
    if len(code) > MAX_CHARS:
        raise ValueError(f"kode terlalu panjang (maks {MAX_CHARS} karakter)")

    width, height, font_size, padding = ASPECTS[aspect]
    lexer = _pick_lexer(code, language)
    cps = max(1.0, min(float(chars_per_second), 60.0))

    OUTPUT_DIR.mkdir(exist_ok=True)
    out_path = (OUTPUT_DIR / f"{uuid.uuid4().hex}.mp4").resolve()

    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        tmp_dir = Path(tmp)
        browser = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None)
        try:
            page = browser.new_page(viewport={"width": width, "height": height})
            entries = []
            for i in range(1, len(code) + 1):
                page.set_content(_build_page(lexer, code[:i], width, height, font_size, padding))
                frame = tmp_dir / f"frame_{i:06d}.png"
                page.screenshot(path=str(frame))
                duration = 1.0 / cps + (NEWLINE_PAUSE if code[i - 1] == "\n" else 0.0)
                entries.append((frame.name, duration))
        finally:
            browser.close()

        # concat list: each frame shown for its typing duration, last frame held
        lines = []
        for name, duration in entries:
            lines.append(f"file '{name}'")
            lines.append(f"duration {duration:.4f}")
        last = entries[-1][0]
        lines.append(f"file '{last}'")
        lines.append(f"duration {HOLD_SECONDS}")
        lines.append(f"file '{last}'")
        list_file = tmp_dir / "frames.txt"
        list_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

        cmd = [
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0", "-i", str(list_file),
            "-vf", f"fps={FPS},format=yuv420p",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            str(out_path),
        ]
        try:
            subprocess.run(cmd, cwd=tmp_dir, check=True, capture_output=True)
        except subprocess.CalledProcessError as e:
            raise RuntimeError(e.stderr.decode(errors="replace")[-500:]) from e

    return out_path
