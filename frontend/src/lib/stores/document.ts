import { writable } from 'svelte/store';
import type { PageInfo, SessionResponse } from '$lib/types/document';

export interface DocumentState {
	sessionId: string | null;
	fileName: string | null;
	pages: PageInfo[];
	loading: boolean;
	error: string | null;
}

const initial: DocumentState = {
	sessionId: null,
	fileName: null,
	pages: [],
	loading: false,
	error: null
};

export const documentStore = writable<DocumentState>(initial);

export function setDocument(response: SessionResponse) {
	documentStore.set({
		sessionId: response.session_id,
		fileName: response.file_name,
		pages: response.pages,
		loading: false,
		error: null
	});
}

export function setLoading() {
	documentStore.update((s) => ({ ...s, loading: true, error: null }));
}

export function setError(error: string) {
	documentStore.update((s) => ({ ...s, loading: false, error }));
}

export function resetDocument() {
	documentStore.set(initial);
}
