from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import FileResponse, HTMLResponse

from .renderer import ASPECTS, MAX_CHARS, render_video

app = FastAPI(title="code-to-video")

INDEX_HTML = """<!doctype html>
<html lang="id"><head><meta charset="utf-8"><title>code-to-video</title>
<style>
body { font-family: system-ui, sans-serif; max-width: 720px; margin: 2rem auto; padding: 0 1rem; }
textarea { width: 100%; height: 280px; font-family: monospace; box-sizing: border-box; }
label { display: block; margin-top: 1rem; }
input, select { margin-left: .5rem; }
</style></head>
<body>
<h1>code-to-video</h1>
<form method="post" action="/render">
  <label>Kode<textarea name="code" required maxlength="__MAX__"></textarea></label>
  <label>Bahasa <input name="language" value="auto"></label>
  <label>Format
    <select name="aspect">
      <option value="16:9">16:9 (landscape)</option>
      <option value="9:16">9:16 (vertikal)</option>
      <option value="1:1">1:1 (kotak)</option>
    </select>
  </label>
  <label>Kecepatan ketik (karakter/detik)
    <input name="chars_per_second" type="number" value="20" min="1" max="60" step="1">
  </label>
  <p><button type="submit">Buat video</button></p>
</form>
</body></html>""".replace("__MAX__", str(MAX_CHARS))


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return INDEX_HTML


@app.post("/render")
def render(
    code: str = Form(...),
    language: str = Form("auto"),
    aspect: str = Form("16:9"),
    chars_per_second: float = Form(20.0),
) -> FileResponse:
    if aspect not in ASPECTS:
        raise HTTPException(status_code=400, detail="format tidak didukung")
    if not code.strip():
        raise HTTPException(status_code=400, detail="kode kosong")
    if len(code) > MAX_CHARS:
        raise HTTPException(status_code=400, detail=f"kode maksimal {MAX_CHARS} karakter")
    try:
        path = render_video(code, language=language, aspect=aspect, chars_per_second=chars_per_second)
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    return FileResponse(path, media_type="video/mp4", filename="code.mp4")
