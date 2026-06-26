<script lang="ts">
	import type { Tool } from '$lib/stores/editor';
	import ZoomControls from './ZoomControls.svelte';
	import Button from '$lib/components/common/Button.svelte';
	import { downloadUrl } from '$lib/api/client';

	interface Props {
		zoom: number;
		onzoom: (zoom: number) => void;
		sessionId: string;
		currentPage: number;
		pageCount: number;
		activeTool: Tool;
		ontoolchange: (tool: Tool) => void;
		canUndo: boolean;
		canRedo: boolean;
		onundo: () => void;
		onredo: () => void;
		isDirty: boolean;
		saving: boolean;
		onsave: () => void;
	}

	let {
		zoom,
		onzoom,
		sessionId,
		currentPage,
		pageCount,
		activeTool,
		ontoolchange,
		canUndo,
		canRedo,
		onundo,
		onredo,
		isDirty,
		saving,
		onsave
	}: Props = $props();
</script>

<div class="flex h-12 items-center justify-between border-b border-gray-200 bg-white px-4">
	<div class="flex items-center gap-1">
		<Button
			variant={activeTool === 'select' ? 'primary' : 'ghost'}
			onclick={() => ontoolchange('select')}
		>
			<svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
				<path d="M3 3l7.07 16.97 2.51-7.39 7.39-2.51L3 3z" />
			</svg>
			Select
		</Button>
		<Button
			variant={activeTool === 'text' ? 'primary' : 'ghost'}
			onclick={() => ontoolchange('text')}
		>
			<svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
				<path d="M4 7V4h16v3M9 20h6M12 4v16" />
			</svg>
			Text
		</Button>

		<div class="mx-2 h-6 w-px bg-gray-200"></div>

		<Button variant="ghost" onclick={onundo} disabled={!canUndo}>
			<svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
				<path d="M3 10h10a5 5 0 0 1 0 10H9" />
				<path d="M3 10l4-4M3 10l4 4" />
			</svg>
		</Button>
		<Button variant="ghost" onclick={onredo} disabled={!canRedo}>
			<svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
				<path d="M21 10H11a5 5 0 0 0 0 10h4" />
				<path d="M21 10l-4-4M21 10l-4 4" />
			</svg>
		</Button>
	</div>

	<div class="flex items-center gap-2">
		<span class="text-sm text-gray-500">
			Page {currentPage + 1} / {pageCount}
		</span>
	</div>

	<div class="flex items-center gap-3">
		<ZoomControls {zoom} {onzoom} />
		{#if isDirty}
			<Button variant="primary" onclick={onsave} disabled={saving}>
				{saving ? 'Saving...' : 'Save'}
			</Button>
		{/if}
		<a
			href={downloadUrl(sessionId)}
			class="inline-flex items-center gap-1.5 rounded-md bg-blue-500 px-3 py-1.5 text-sm font-medium text-white hover:bg-blue-600"
			download
		>
			Download
		</a>
	</div>
</div>
