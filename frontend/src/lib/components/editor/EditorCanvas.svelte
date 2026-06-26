<script lang="ts">
	import type { PageInfo } from '$lib/types/document';
	import type { Tool } from '$lib/stores/editor';
	import PageView from './PageView.svelte';

	interface Props {
		sessionId: string;
		pages: PageInfo[];
		zoom: number;
		activeTool: Tool;
		currentPage: number;
		onzoom: (zoom: number) => void;
		onpagechange: (index: number) => void;
	}

	let { sessionId, pages, zoom, activeTool, currentPage, onzoom, onpagechange }: Props = $props();

	let containerEl: HTMLDivElement;

	const zoomSteps = [0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0, 4.0, 5.0];

	function handleWheel(e: WheelEvent) {
		if (!e.ctrlKey && !e.metaKey) return;
		e.preventDefault();

		const direction = e.deltaY < 0 ? 1 : -1;
		const currentIdx = zoomSteps.findIndex((s) => s >= zoom);
		const nextIdx = Math.max(0, Math.min(zoomSteps.length - 1, (currentIdx === -1 ? zoomSteps.length - 1 : currentIdx) + direction));
		onzoom(zoomSteps[nextIdx]);
	}

	export function scrollToPage(index: number) {
		if (!containerEl) return;
		const pageEl = containerEl.querySelector(`[data-page-index="${index}"]`);
		if (pageEl) {
			pageEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
		}
	}

	function handleScroll() {
		if (!containerEl) return;
		const containerRect = containerEl.getBoundingClientRect();
		const centerY = containerRect.top + containerRect.height / 3;

		let closestPage = 0;
		let closestDist = Infinity;

		for (const page of pages) {
			const el = containerEl.querySelector(`[data-page-index="${page.index}"]`);
			if (!el) continue;
			const rect = el.getBoundingClientRect();
			const dist = Math.abs(rect.top - centerY);
			if (dist < closestDist) {
				closestDist = dist;
				closestPage = page.index;
			}
		}

		if (closestPage !== currentPage) {
			onpagechange(closestPage);
		}
	}
</script>

<div
	bind:this={containerEl}
	class="flex-1 overflow-auto bg-gray-100 p-6"
	role="application"
	onwheel={handleWheel}
	onscroll={handleScroll}
>
	{#each pages as page (page.index)}
		<PageView {sessionId} {page} {zoom} {activeTool} />
	{/each}
</div>
