export interface BBox {
	x: number;
	y: number;
	width: number;
	height: number;
}

export interface TextProperties {
	content: string;
	font_name: string;
	font_size: number;
	color: number[];
	bold: boolean;
	italic: boolean;
}

export interface ImageProperties {
	image_url: string;
	original_width: number;
	original_height: number;
}

export interface PathItem {
	op: string;
	points: number[][];
}

export interface DrawingProperties {
	items: PathItem[];
	fill: number[] | null;
	stroke: number[] | null;
	stroke_width: number;
	stroke_opacity: number;
	fill_opacity: number;
	line_cap: number;
	line_join: number;
	dashes: string | null;
	closePath: boolean;
}

export interface PDFObject {
	id: string;
	type: 'text' | 'image' | 'drawing';
	page_index: number;
	bbox: BBox;
	seqno: number;
	text?: TextProperties;
	image?: ImageProperties;
	drawing?: DrawingProperties;
}
