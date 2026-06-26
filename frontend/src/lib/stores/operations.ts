import { writable, derived } from 'svelte/store';
import type { EditOperation } from '$lib/types/operations';

interface OperationsState {
	pending: EditOperation[];
	undoStack: EditOperation[][];
	redoStack: EditOperation[][];
}

const initial: OperationsState = {
	pending: [],
	undoStack: [],
	redoStack: []
};

export const operationsStore = writable<OperationsState>(initial);

export const isDirty = derived(operationsStore, ($s) => $s.pending.length > 0);

export function pushOperation(op: EditOperation) {
	operationsStore.update((s) => ({
		pending: [...s.pending, op],
		undoStack: [...s.undoStack, [op]],
		redoStack: []
	}));
}

export function undo(): EditOperation[] | null {
	let undone: EditOperation[] | null = null;
	operationsStore.update((s) => {
		if (s.undoStack.length === 0) return s;
		const stack = [...s.undoStack];
		const ops = stack.pop()!;
		undone = ops;
		return {
			pending: s.pending.slice(0, s.pending.length - ops.length),
			undoStack: stack,
			redoStack: [...s.redoStack, ops]
		};
	});
	return undone;
}

export function redo(): EditOperation[] | null {
	let redone: EditOperation[] | null = null;
	operationsStore.update((s) => {
		if (s.redoStack.length === 0) return s;
		const stack = [...s.redoStack];
		const ops = stack.pop()!;
		redone = ops;
		return {
			pending: [...s.pending, ...ops],
			undoStack: [...s.undoStack, ops],
			redoStack: stack
		};
	});
	return redone;
}

export function clearOperations() {
	operationsStore.set(initial);
}
