<script lang="ts">
	import { onMount } from 'svelte';
	import type { PageInfo } from '$lib/types/document';
	import type { PDFObject } from '$lib/types/objects';
	import type { Tool } from '$lib/stores/editor';
	import { getPageObjects } from '$lib/api/client';
	import Spinner from '$lib/components/common/Spinner.svelte';
	import FabricCanvas from './FabricCanvas.svelte';

	interface Props {
		sessionId: string;
		page: PageInfo;
		zoom: number;
		activeTool: Tool;
	}

	let { sessionId, page, zoom, activeTool }: Props = $props();

	let objects = $state<PDFObject[]>([]);
	let loading = $state(true);
	let error = $state<string | null>(null);
	let fabricRef = $state<FabricCanvas | null>(null);

	const canvasWidth = $derived(Math.round(page.width * zoom));
	const canvasHeight = $derived(Math.round(page.height * zoom));

	onMount(async () => {
		try {
			objects = await getPageObjects(sessionId, page.index);
		} catch (e) {
			error = e instanceof Error ? e.message : 'Failed to load objects';
		} finally {
			loading = false;
		}
	});

	function handleKeydown(e: KeyboardEvent) {
		if ((e.key === 'Delete' || e.key === 'Backspace') && fabricRef) {
			const active = document.activeElement;
			if (active && (active.tagName === 'INPUT' || active.tagName === 'TEXTAREA')) return;
			fabricRef.deleteSelected();
		}
	}

	export function getFabricCanvas(): FabricCanvas | null {
		return fabricRef;
	}
</script>

<svelte:window onkeydown={handleKeydown} />

<div
	class="relative mx-auto mb-6 shadow-lg"
	style="width: {canvasWidth}px; height: {canvasHeight}px;"
	data-page-index={page.index}
>
	{#if loading}
		<div class="absolute inset-0 flex items-center justify-center bg-gray-50">
			<Spinner />
		</div>
	{:else if error}
		<div class="absolute inset-0 flex items-center justify-center bg-red-50">
			<p class="text-sm text-red-500">{error}</p>
		</div>
	{:else}
		{#key zoom}
			<FabricCanvas
				bind:this={fabricRef}
				width={canvasWidth}
				height={canvasHeight}
				pageHeight={page.height}
				scale={zoom}
				{objects}
				{activeTool}
				pageIndex={page.index}
			/>
		{/key}
	{/if}
</div>
