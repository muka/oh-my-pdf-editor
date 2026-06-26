import { writable } from 'svelte/store';

export type Tool = 'select' | 'text' | 'image';

export interface EditorState {
	activeTool: Tool;
	zoom: number;
	currentPage: number;
	selectedObjectIds: string[];
}

const initial: EditorState = {
	activeTool: 'select',
	zoom: 1.0,
	currentPage: 0,
	selectedObjectIds: []
};

export const editorStore = writable<EditorState>(initial);

export function setTool(tool: Tool) {
	editorStore.update((s) => ({ ...s, activeTool: tool }));
}

export function setZoom(zoom: number) {
	editorStore.update((s) => ({ ...s, zoom: Math.max(0.25, Math.min(5, zoom)) }));
}

export function setCurrentPage(page: number) {
	editorStore.update((s) => ({ ...s, currentPage: page }));
}

export function setSelection(ids: string[]) {
	editorStore.update((s) => ({ ...s, selectedObjectIds: ids }));
}
