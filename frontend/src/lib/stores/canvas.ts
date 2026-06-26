import { writable } from 'svelte/store';
import type { Canvas } from 'fabric';

export interface CanvasContext {
	canvas: Canvas;
	scale: number;
	pageHeight: number;
	pageIndex: number;
}

export const activeCanvasCtx = writable<CanvasContext | null>(null);
export const selectionVersion = writable(0);

export function bumpSelection() {
	selectionVersion.update((v) => v + 1);
}
