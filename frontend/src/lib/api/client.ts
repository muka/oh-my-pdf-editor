import type { SessionResponse } from '$lib/types/document';
import type { PDFObject } from '$lib/types/objects';
import type { EditOperation } from '$lib/types/operations';

const BASE = '/api/documents';

async function request<T>(url: string, init?: RequestInit): Promise<T> {
	const res = await fetch(url, init);
	if (!res.ok) {
		const body = await res.text();
		throw new Error(`${res.status}: ${body}`);
	}
	return res.json();
}

export async function uploadDocument(file: File): Promise<SessionResponse> {
	const form = new FormData();
	form.append('file', file);
	return request<SessionResponse>(`${BASE}/upload`, {
		method: 'POST',
		body: form
	});
}

export async function getDocument(sessionId: string): Promise<SessionResponse> {
	return request<SessionResponse>(`${BASE}/${sessionId}`);
}

export async function deleteDocument(sessionId: string): Promise<void> {
	await fetch(`${BASE}/${sessionId}`, { method: 'DELETE' });
}

export function pageRenderUrl(sessionId: string, pageIndex: number, scale = 2.0): string {
	return `${BASE}/${sessionId}/pages/${pageIndex}/render?scale=${scale}`;
}

export function pageThumbnailUrl(
	sessionId: string,
	pageIndex: number,
	maxWidth = 150
): string {
	return `${BASE}/${sessionId}/pages/${pageIndex}/thumbnail?max_width=${maxWidth}`;
}

export async function getPageObjects(
	sessionId: string,
	pageIndex: number
): Promise<PDFObject[]> {
	return request<PDFObject[]>(`${BASE}/${sessionId}/pages/${pageIndex}/objects`);
}

export async function saveDocument(
	sessionId: string,
	operations: EditOperation[]
): Promise<{ download_url: string }> {
	return request<{ download_url: string }>(`${BASE}/${sessionId}/save`, {
		method: 'POST',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify({ operations })
	});
}

export function downloadUrl(sessionId: string): string {
	return `${BASE}/${sessionId}/download`;
}

export async function uploadImage(
	sessionId: string,
	file: File
): Promise<{ image_id: string; image_url: string }> {
	const form = new FormData();
	form.append('file', file);
	return request<{ image_id: string; image_url: string }>(`${BASE}/${sessionId}/images`, {
		method: 'POST',
		body: form
	});
}
