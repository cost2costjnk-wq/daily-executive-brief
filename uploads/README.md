# Custom Book & Note Image Uploads

Place any `.jpg`, `.jpeg`, `.png`, or `.webp` photo of a book cover or book page inside `uploads/incoming/`.

1. On the next **8:00 AM NPT** scheduled run (or immediately via `python3 -m src.generate_report --mode daily`), the generator picks the oldest unprocessed image.
2. It calculates the image's **SHA-256 hash** and records it in `state/history.json` so the exact same image is never featured twice.
3. The image is embedded directly inside the HTML report, printable PDF, and `book-card.png`.
4. After rendering, the file moves automatically into `uploads/processed/` with its edition date prefix.

### Optional AI Vision Extraction
If you add a `GEMINI_API_KEY` secret in GitHub repository **Settings → Secrets and variables → Actions**, uploaded book photos are automatically analyzed via Gemini Vision to extract the exact title, author, thesis, 3 key pillars, and daily action step in English.
Without an API key, the system works 100% locally using optional `tesseract` OCR or the image filename.
