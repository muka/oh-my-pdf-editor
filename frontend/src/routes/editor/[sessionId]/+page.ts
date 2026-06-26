import { getDocument } from '$lib/api/client';
import { redirect } from '@sveltejs/kit';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ params }) => {
	try {
		const doc = await getDocument(params.sessionId);
		return { doc };
	} catch {
		redirect(302, '/');
	}
};
