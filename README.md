# code-to-video

Ubah kode menjadi video animasi: kode "diketik" karakter demi karakter dengan syntax highlighting, lalu diekspor ke MP4.

## Kebutuhan

- Python 3.10+
- FFmpeg di PATH

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

## Menjalankan

```bash
uvicorn app.main:app --reload
```

Kalau Playwright tidak bisa mengunduh Chromium, isi `CHROME_PATH` dengan path Chrome yang sudah terpasang, misalnya `CHROME_PATH=/usr/bin/google-chrome`.

Buka http://localhost:8000, tempel kode, pilih format (16:9, 9:16, atau 1:1), lalu klik **Buat video**.

Video hasil render disimpan di folder `outputs/`.

## Status

Prototipe awal. Belum ada narasi suara, tema warna, auto-scroll untuk kode panjang, maupun watermark.
