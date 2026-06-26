# PDF Editor

Open-source browser-based PDF editor. Upload a PDF, see its pages decomposed into individually selectable and editable elements (text, vector shapes, images), modify them visually, and save back to a valid PDF.

## Features

- Upload any PDF and view all pages with zoom and scroll
- Select, move, and resize text, vector shapes, and images
- Inline text editing with font size and color changes
- Add new text and images
- Delete elements
- Undo / redo (Ctrl+Z / Ctrl+Y)
- Download the modified PDF
- Page thumbnails sidebar

## Tech Stack

- **Backend** -- Python 3.12, FastAPI, PyMuPDF
- **Frontend** -- SvelteKit 5, TypeScript, Tailwind CSS v4, Fabric.js 6

## Getting Started

### Prerequisites

- Python 3.12+
- Node.js 20+
- [uv](https://docs.astral.sh/uv/)
- [pnpm](https://pnpm.io/)
- [Task](https://taskfile.dev/) (optional, for convenience commands)

### Install

```sh
task install
# or manually:
cd backend && uv sync
cd frontend && pnpm install
```

### Run (development)

```sh
task dev
# or separately:
task dev:backend    # FastAPI on :8000 with hot reload
task dev:frontend   # SvelteKit on :5173
```

Open http://localhost:5173 in your browser.

### Run (Docker)

```sh
docker compose up --build
```

The frontend is served at http://localhost:3000 and the backend API at http://localhost:8000.

Set the `ORIGIN` environment variable on the frontend service to your actual domain in production.

### Test

```sh
task test:backend   # pytest
task check          # svelte-check
```

## Configuration

The backend is configured via environment variables:

| Variable | Default | Description |
|---|---|---|
| `PDF_EDITOR_UPLOAD_DIR` | `/tmp/pdf-editor-uploads` | Directory for uploaded PDFs |
| `PDF_EDITOR_SESSION_TTL_SECONDS` | `3600` | Session expiry time |
| `PDF_EDITOR_MAX_UPLOAD_SIZE_MB` | `100` | Max upload file size |

The frontend reads:

| Variable | Default | Description |
|---|---|---|
| `PUBLIC_API_URL` | `http://localhost:8000` | Backend API URL |
| `ORIGIN` | -- | Required in production for SvelteKit CSRF protection |

## Known Limitations

- Text re-insertion uses standard PDF fonts (Helvetica, Courier, Times). Proprietary embedded fonts may render differently after editing.
- Redacting an element removes everything in its bounding box, including overlapping content.
- Complex PDF constructs (form XObjects, patterns, transparency groups) are not decomposed and won't appear on the canvas.
- Sessions are in-memory; a server restart clears all sessions.
- Scanned/image-only PDFs appear as a single image; individual text is not editable.

## License

[Apache-2.0](LICENSE)
