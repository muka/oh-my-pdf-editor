<script lang="ts">
	import { goto } from '$app/navigation';
	import { uploadDocument } from '$lib/api/client';
	import DropZone from '$lib/components/common/DropZone.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';
	import { setDocument, setError, setLoading } from '$lib/stores/document';

	let uploading = $state(false);
	let error = $state<string | null>(null);

	async function handleFile(file: File) {
		if (!file.name.toLowerCase().endsWith('.pdf')) {
			error = 'Please select a PDF file';
			return;
		}

		uploading = true;
		error = null;

		try {
			setLoading();
			const response = await uploadDocument(file);
			setDocument(response);
			goto(`/editor/${response.session_id}`);
		} catch (e) {
			const msg = e instanceof Error ? e.message : 'Upload failed';
			error = msg;
			setError(msg);
		} finally {
			uploading = false;
		}
	}
</script>

<div class="mx-auto max-w-xl">
	<DropZone accept=".pdf" onfile={handleFile}>
		{#if uploading}
			<div class="flex flex-col items-center gap-3">
				<Spinner size={32} />
				<p class="text-gray-500">Uploading...</p>
			</div>
		{:else}
			<div class="flex flex-col items-center gap-3">
				<svg class="h-12 w-12 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="1.5"
						d="M12 16V4m0 0L8 8m4-4l4 4M4 14v4a2 2 0 002 2h12a2 2 0 002-2v-4"
					/>
				</svg>
				<p class="text-lg font-medium text-gray-700">Drop a PDF file here</p>
				<p class="text-sm text-gray-500">or click to browse</p>
			</div>
		{/if}
	</DropZone>

	{#if error}
		<p class="mt-3 text-center text-sm text-red-500">{error}</p>
	{/if}
</div>
