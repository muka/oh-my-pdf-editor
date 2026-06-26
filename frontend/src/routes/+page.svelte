<script lang="ts">
	import DocumentUploader from '$lib/components/upload/DocumentUploader.svelte';
</script>

<div class="flex min-h-screen items-center justify-center bg-gray-50">
	<div class="w-full max-w-2xl px-6">
		<div class="mb-8 text-center">
			<h1 class="text-3xl font-bold text-gray-900">PDF Editor</h1>
			<p class="mt-2 text-gray-500">Open, view, and edit PDF documents in your browser</p>
		</div>
		<DocumentUploader />
	</div>
</div>
