<script lang="ts">
	import EditorWorkspace from '$lib/components/editor/EditorWorkspace.svelte';
	import { setDocument } from '$lib/stores/document';
	import type { PageData } from './$types';

	let { data }: { data: PageData } = $props();

	$effect(() => {
		setDocument(data.doc);
	});
</script>

<EditorWorkspace sessionId={data.doc.session_id} pages={data.doc.pages} />
