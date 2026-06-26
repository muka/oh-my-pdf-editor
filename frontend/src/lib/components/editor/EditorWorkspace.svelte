<script lang="ts">
	import type { PageInfo } from '$lib/types/document';
	import Toolbar from '$lib/components/toolbar/Toolbar.svelte';
	import PageList from '$lib/components/sidebar/PageList.svelte';
	import EditorCanvas from './EditorCanvas.svelte';
	import PropertiesPanel from '$lib/components/properties/PropertiesPanel.svelte';
	import { editorStore, setZoom, setCurrentPage, setTool } from '$lib/stores/editor';
	import { operationsStore, undo, redo, clearOperations } from '$lib/stores/operations';
	import { saveDocument, downloadUrl } from '$lib/api/client';

	interface Props {
		sessionId: string;
		pages: PageInfo[];
	}

	let { sessionId, pages }: Props = $props();

	let zoom = $derived($editorStore.zoom);
	let currentPage = $derived($editorStore.currentPage);
	let activeTool = $derived($editorStore.activeTool);
	let selectedIds = $derived($editorStore.selectedObjectIds);
	let isDirty = $derived($operationsStore.pending.length > 0);
	let saving = $state(false);
	let editorCanvasRef: EditorCanvas | undefined = $state();

	function handleKeydown(e: KeyboardEvent) {
		const active = document.activeElement;
		if (active && (active.tagName === 'INPUT' || active.tagName === 'TEXTAREA')) return;

		if ((e.ctrlKey || e.metaKey) && e.key === 'z' && !e.shiftKey) {
			e.preventDefault();
			undo();
		}
		if ((e.ctrlKey || e.metaKey) && (e.key === 'y' || (e.shiftKey && e.key === 'z'))) {
			e.preventDefault();
			redo();
		}
		if ((e.ctrlKey || e.metaKey) && e.key === 's') {
			e.preventDefault();
			if (isDirty) handleSave();
		}
	}

	async function handleSave() {
		if (saving) return;
		saving = true;
		try {
			const ops = $operationsStore.pending;
			await saveDocument(sessionId, ops);
			clearOperations();
			window.open(downloadUrl(sessionId), '_blank');
		} catch (e) {
			console.error('Save failed', e);
			alert('Save failed: ' + (e instanceof Error ? e.message : 'Unknown error'));
		} finally {
			saving = false;
		}
	}

	function handlePageSelect(index: number) {
		setCurrentPage(index);
		editorCanvasRef?.scrollToPage(index);
	}
</script>

<svelte:window onkeydown={handleKeydown} />

<div class="flex h-screen flex-col">
	<Toolbar
		{zoom}
		onzoom={setZoom}
		{sessionId}
		{currentPage}
		pageCount={pages.length}
		{activeTool}
		ontoolchange={setTool}
		canUndo={$operationsStore.undoStack.length > 0}
		canRedo={$operationsStore.redoStack.length > 0}
		onundo={undo}
		onredo={redo}
		{isDirty}
		{saving}
		onsave={handleSave}
	/>

	<div class="relative flex flex-1 overflow-hidden">
		<PageList
			{sessionId}
			{pages}
			{currentPage}
			onpageselect={handlePageSelect}
		/>

		<EditorCanvas
			bind:this={editorCanvasRef}
			{sessionId}
			{pages}
			{zoom}
			{activeTool}
			{currentPage}
			onzoom={setZoom}
			onpagechange={setCurrentPage}
		/>

		{#if selectedIds.length > 0}
			<div class="absolute right-0 top-0 h-full">
				<PropertiesPanel />
			</div>
		{/if}
	</div>
</div>
