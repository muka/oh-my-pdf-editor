import { IText, FabricImage, Rect, Path, Polygon } from 'fabric';
import type { FabricObject } from 'fabric';
import type { PDFObject } from '$lib/types/objects';
import { pdfToCanvas } from './coordinates';

function rgbToHex(color: number[]): string {
	const r = Math.round((color[0] ?? 0) * 255);
	const g = Math.round((color[1] ?? 0) * 255);
	const b = Math.round((color[2] ?? 0) * 255);
	return `#${r.toString(16).padStart(2, '0')}${g.toString(16).padStart(2, '0')}${b.toString(16).padStart(2, '0')}`;
}

function rgbaCss(color: number[] | null, opacity: number): string | undefined {
	if (!color) return undefined;
	const r = Math.round((color[0] ?? 0) * 255);
	const g = Math.round((color[1] ?? 0) * 255);
	const b = Math.round((color[2] ?? 0) * 255);
	return `rgba(${r},${g},${b},${opacity})`;
}

const COMMON_PROPS = {
	selectable: true,
	hasControls: true,
	hasBorders: true,
	lockRotation: true,
	originX: 'left' as const,
	originY: 'top' as const,
	borderColor: '#3b82f6',
	cornerColor: '#3b82f6',
	cornerSize: 6,
	transparentCorners: false,
	padding: 1
};

function tag(obj: FabricObject, pdfObj: PDFObject) {
	(obj as any).pdfObjectId = pdfObj.id;
	(obj as any).pdfObject = pdfObj;
}

export function textToFabric(
	obj: PDFObject,
	pageHeight: number,
	scale: number
): IText {
	const text = obj.text!;
	const cb = pdfToCanvas(obj.bbox, pageHeight, scale);

	const fabricText = new IText(text.content, {
		left: cb.x,
		top: cb.y,
		fontSize: text.font_size * scale,
		fill: rgbToHex(text.color),
		fontWeight: text.bold ? 'bold' : 'normal',
		fontStyle: text.italic ? 'italic' : 'normal',
		fontFamily: mapFontFamily(text.font_name),
		...COMMON_PROPS
	});

	tag(fabricText, obj);
	return fabricText;
}

export async function imageToFabric(
	obj: PDFObject,
	pageHeight: number,
	scale: number
): Promise<FabricImage> {
	const img = obj.image!;
	const cb = pdfToCanvas(obj.bbox, pageHeight, scale);

	const fabricImg = await FabricImage.fromURL(img.image_url, {}, {
		left: cb.x,
		top: cb.y,
		...COMMON_PROPS
	});

	fabricImg.scaleToWidth(cb.width);
	fabricImg.scaleToHeight(cb.height);

	tag(fabricImg, obj);
	return fabricImg;
}

export function drawingToFabric(
	obj: PDFObject,
	_pageHeight: number,
	scale: number
): FabricObject | null {
	const d = obj.drawing!;
	const items = d.items;
	if (!items.length) return null;

	const fillColor = rgbaCss(d.fill, d.fill_opacity) ?? 'transparent';
	const strokeColor = rgbaCss(d.stroke, d.stroke_opacity) ?? 'transparent';
	const strokeWidth = (d.stroke_width || 0) * scale;

	if (items.every((it) => it.op === 're')) {
		if (items.length === 1) {
			const pts = items[0].points[0];
			const rw = pts[2] * scale;
			const rh = pts[3] * scale;
			const rect = new Rect({
				left: (rw < 0 ? pts[0] + pts[2] : pts[0]) * scale,
				top: (rh < 0 ? pts[1] + pts[3] : pts[1]) * scale,
				width: Math.abs(rw),
				height: Math.abs(rh),
				fill: fillColor,
				stroke: strokeColor,
				strokeWidth,
				...COMMON_PROPS
			});
			tag(rect, obj);
			return rect;
		}
	}

	const pathData = buildSVGPath(items, scale, d.closePath);
	if (!pathData) return null;

	const path = new Path(pathData, {
		fill: fillColor,
		stroke: strokeColor,
		strokeWidth,
		strokeLineCap: (['butt', 'round', 'square'][d.line_cap] || 'butt') as CanvasLineCap,
		strokeLineJoin: (['miter', 'round', 'bevel'][d.line_join] || 'miter') as CanvasLineJoin,
		...COMMON_PROPS
	});
	tag(path, obj);
	return path;
}

/**
 * Build SVG path string from PyMuPDF drawing items.
 * Items have: op='l' points=[[startX,startY],[endX,endY]]
 *             op='c' points=[[startX,startY],[ctrl1X,ctrl1Y],[ctrl2X,ctrl2Y],[endX,endY]]
 *             op='re' points=[[x,y,w,h]]
 */
function buildSVGPath(
	items: { op: string; points: number[][] }[],
	scale: number,
	closePath: boolean
): string {
	const parts: string[] = [];
	let lastX = NaN, lastY = NaN;

	for (const item of items) {
		const pts = item.points;
		switch (item.op) {
			case 're': {
				const [x, y, w, h] = pts[0];
				const sx = x * scale, sy = y * scale, sw = w * scale, sh = h * scale;
				parts.push(`M ${sx} ${sy} L ${sx + sw} ${sy} L ${sx + sw} ${sy + sh} L ${sx} ${sy + sh} Z`);
				lastX = x;
				lastY = y;
				break;
			}
			case 'l': {
				const startPt = pts[0];
				const endPt = pts.length > 1 ? pts[1] : pts[0];
				if (isNaN(lastX) || startPt[0] !== lastX || startPt[1] !== lastY) {
					parts.push(`M ${startPt[0] * scale} ${startPt[1] * scale}`);
				}
				parts.push(`L ${endPt[0] * scale} ${endPt[1] * scale}`);
				lastX = endPt[0];
				lastY = endPt[1];
				break;
			}
			case 'c': {
				if (pts.length >= 4) {
					const [start, c1, c2, end] = pts;
					if (isNaN(lastX) || start[0] !== lastX || start[1] !== lastY) {
						parts.push(`M ${start[0] * scale} ${start[1] * scale}`);
					}
					parts.push(
						`C ${c1[0] * scale} ${c1[1] * scale} ${c2[0] * scale} ${c2[1] * scale} ${end[0] * scale} ${end[1] * scale}`
					);
					lastX = end[0];
					lastY = end[1];
				}
				break;
			}
			case 'qu': {
				if (pts.length >= 4) {
					const [ul, ur, lr, ll] = pts;
					parts.push(
						`M ${ul[0] * scale} ${ul[1] * scale} L ${ur[0] * scale} ${ur[1] * scale} L ${lr[0] * scale} ${lr[1] * scale} L ${ll[0] * scale} ${ll[1] * scale} Z`
					);
					lastX = ul[0];
					lastY = ul[1];
				}
				break;
			}
		}
	}

	if (closePath && parts.length > 0) {
		parts.push('Z');
	}

	return parts.join(' ');
}

export function mapFontFamily(pdfFont: string): string {
	const lower = pdfFont.toLowerCase();
	if (lower.includes('courier') || lower.includes('mono')) return 'Courier New, monospace';
	if (lower.includes('times') || lower.includes('serif')) return 'Times New Roman, serif';
	return 'Helvetica, Arial, sans-serif';
}

export function mapToPdfFontName(cssFamily: string): string {
	const lower = cssFamily.toLowerCase();
	if (lower.includes('courier') || lower.includes('mono')) return 'cour';
	if (lower.includes('times') || lower.includes('serif')) return 'tiro';
	return 'helv';
}

export function hexToNormalizedRgb(hex: string): number[] {
	const m = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex);
	if (!m) return [0, 0, 0];
	return [parseInt(m[1], 16) / 255, parseInt(m[2], 16) / 255, parseInt(m[3], 16) / 255];
}
