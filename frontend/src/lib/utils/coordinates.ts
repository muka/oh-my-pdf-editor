import type { BBox } from '$lib/types/objects';

/**
 * PyMuPDF get_text("dict") returns bboxes in page coordinates
 * (top-left origin, units = points). The canvas uses the same
 * top-left origin but in pixels. Only scaling is needed.
 */
export function pdfToCanvas(bbox: BBox, _pageHeight: number, scale: number): BBox {
	return {
		x: bbox.x * scale,
		y: bbox.y * scale,
		width: bbox.width * scale,
		height: bbox.height * scale
	};
}

export function canvasToPdf(bbox: BBox, _pageHeight: number, scale: number): BBox {
	return {
		x: bbox.x / scale,
		y: bbox.y / scale,
		width: bbox.width / scale,
		height: bbox.height / scale
	};
}
