# PDF Editor — Technical Reference

## Objective

Open-source browser-based PDF editor. Upload any PDF, see its pages decomposed into individually selectable and editable elements (text, vector shapes, images), modify them visually, and save back to a valid PDF. Apache-2.0 licensed.

## Architecture

The system has two halves: a Python/FastAPI backend that handles PDF parsing, element extraction, and save/reconstruction, and a SvelteKit frontend that renders extracted elements as interactive Fabric.js canvas objects.

There is no background image overlay. Every visual element on the page is a discrete Fabric.js object. The backend decomposes the PDF into primitives (text spans, vector drawings, embedded images) and sends them as structured JSON. The frontend creates corresponding canvas objects. Edits are tracked client-side as an operation log and sent to the backend on save, where PyMuPDF applies them via redact-and-reinsert.

### Backend (Python, FastAPI)

Package: `backend/src/pdf_editor/` (uv-managed, src layout).

Dependencies: `fastapi`, `uvicorn`, `pymupdf` (fitz), `python-multipart`, `pydantic-settings`.

Key modules:

- `services/pdf_extractor.py` — Decomposes a PDF page into `PDFObject` instances. Uses `page.get_text("dict")` for text spans (with bbox, font, size, color, bold/italic flags), `page.get_drawings()` for vector elements (rectangles, lines, curves with fill/stroke colors, opacity, stroke width), and `page.get_images()` for embedded raster images. Results are cached per session to ensure stable object IDs across requests. Objects are sorted by `seqno` for correct z-ordering.

- `services/pdf_renderer.py` — Renders pages to PNG via PyMuPDF pixmaps. Used for thumbnails in the sidebar. The render endpoint still exists but is no longer used for the main editor canvas.

- `services/pdf_modifier.py` — Applies edit operations to produce a modified PDF. Uses the redact-and-reinsert pattern: for each modified/deleted object, `page.add_redact_annot()` marks the original content, `page.apply_redactions()` physically removes it from the content stream, then `page.insert_text()` or `page.insert_image()` places the new content. This avoids fragile content-stream surgery.

- `services/session_manager.py` — In-memory session store with TTL-based expiry. Each session holds the uploaded PDF path, extracted objects cache, render cache, and paths to modified output. Sessions are cleaned up on shutdown.

- `routers/documents.py` — Upload (multipart), get session info, delete, download.
- `routers/pages.py` — Render page PNG, thumbnails, extract objects, serve extracted images.
- `routers/operations.py` — Save (apply operations), image upload for insertion, serve uploaded images.

- `models/objects.py` — Pydantic models for `PDFObject`, `TextProperties`, `DrawingProperties` (with `PathItem` for vector operations), `ImageProperties`, `BBox`.
- `models/operations.py` — `EditOperation` (type, target_id, page_index, params), `SaveRequest`, `SaveResponse`.

### Frontend (SvelteKit 5, TypeScript, Tailwind v4, Fabric.js 6)

Package: `frontend/` (pnpm-managed).

Key areas:

- `lib/components/editor/FabricCanvas.svelte` — Core integration. Creates a Fabric.js `Canvas`, iterates over extracted `PDFObject` array, and creates corresponding Fabric.js objects: `IText` for text (supports inline editing on double-click), `Rect`/`Path`/`Polygon` for vector drawings, `FabricImage` for images. White background, no background image. Handles `object:modified`, `text:changed`, `selection:*`, and `mouse:down` (for text tool) events, pushing `EditOperation` entries to the operations store.

- `lib/components/editor/PageView.svelte` — Wraps `FabricCanvas` for a single page. Fetches objects from the API on mount. Uses `{#key zoom}` to recreate the canvas when zoom changes. Handles Delete key.

- `lib/components/editor/EditorCanvas.svelte` — Scrollable container of `PageView` instances. Implements Ctrl+wheel zoom (stepping through discrete levels). Tracks which page is visible via scroll position and syncs with the sidebar.

- `lib/components/editor/EditorWorkspace.svelte` — Top-level layout: toolbar, sidebar, canvas, and overlay properties panel. Wires keyboard shortcuts (Ctrl+Z undo, Ctrl+Y redo, Ctrl+S save). Handles the save flow: POST operations to backend, then open download URL.

- `lib/utils/fabric-helpers.ts` — Converts `PDFObject` JSON to Fabric.js objects. `textToFabric()` creates `IText`, `drawingToFabric()` creates `Rect`/`Path`/`Polygon` from path items, `imageToFabric()` creates `FabricImage`. Tags each Fabric object with `pdfObjectId` and `pdfObject` for event handling.

- `lib/utils/coordinates.ts` — Coordinate transforms between PDF points and canvas pixels. PyMuPDF's `get_text("dict")` returns top-left origin coordinates (same as canvas), so the transform is just scaling: `canvas = pdf * zoom`, `pdf = canvas / zoom`. No Y-flip.

- `lib/stores/operations.ts` — Operation log with undo/redo stacks. `pushOperation()` adds to pending and undo stack, clears redo. `undo()`/`redo()` manipulate stacks and return the affected operations so the canvas can revert/reapply.

- `lib/stores/editor.ts` — UI state: active tool (select/text), zoom level, current page index, selected object IDs.

- `lib/stores/document.ts` — Document metadata from the upload response (session ID, file name, page list with dimensions).

- `lib/api/client.ts` — Typed fetch wrapper for all REST endpoints.

### Coordinate System

PyMuPDF's `get_text("dict")` and `get_drawings()` return coordinates in page space with top-left origin, units in points (1 point = 1/72 inch). The canvas uses the same top-left origin but in pixels. Conversion is pure scaling by the zoom factor. `insert_text()` expects a baseline point (bottom of text bbox), so the modifier adds bbox height to the y coordinate.

### Edit Operation Flow

1. User interacts with a Fabric.js object (drag, resize, edit text, delete).
2. Fabric.js fires an event (`object:modified`, `text:changed`, etc.).
3. `FabricCanvas` event handler computes PDF-space coordinates and calls `pushOperation()` with an `EditOperation`.
4. Operations accumulate in the `operationsStore` (client-side only, no server calls during editing).
5. On save: all pending operations are POSTed to `/api/documents/{sid}/save`.
6. Backend groups operations by page, applies redactions for modified/deleted objects, re-inserts content at new positions/with new properties, saves to a new file.

### Operation Types

- `move` — target_id, new_x, new_y, new_bbox
- `resize` — target_id, new_bbox
- `edit_text` — target_id, new_content
- `change_style` — target_id, font_size, color, font_name
- `add_text` — bbox, content, font_size, font_name, color
- `add_image` — image_id (previously uploaded), bbox
- `delete` — target_id

## Running

Requires: Python 3.12+, Node 20+, uv, pnpm.

```
task install        # install all dependencies
task dev:backend    # FastAPI on :8000 with hot reload
task dev:frontend   # SvelteKit on :5173 with Vite proxy to :8000
task dev            # both in parallel
task test:backend   # pytest
task check          # svelte-check
```

## Testing

Backend tests in `backend/tests/`: API integration tests (upload, render, extract, save round-trip, download), coordinate transform round-trip tests, modifier tests (delete removes text, edit_text replaces content, add_text inserts new content, full save endpoint test). All use PyMuPDF to generate test PDFs programmatically.

## Known Limitations

- Text re-insertion uses standard PDF fonts (Helvetica, Courier, Times). If the original PDF uses proprietary embedded fonts, re-inserted text may appear in a different typeface.
- Redacting an object removes everything in its bounding box, including overlapping content from other objects.
- Form XObjects, patterns, transparency groups, and other complex PDF constructs are not decomposed — they won't appear on the canvas. The extracted elements cover text, vector drawings (rect, line, curve), and embedded images.
- Sessions are in-memory; reloading the page after a server restart redirects to upload.
- Scanned/image-only PDFs: the scan appears as a single image object, individual text is not editable.
