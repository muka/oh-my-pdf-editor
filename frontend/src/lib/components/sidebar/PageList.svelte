<script lang="ts">
	import type { PageInfo } from '$lib/types/document';
	import { pageThumbnailUrl } from '$lib/api/client';
	import PageThumbnail from './PageThumbnail.svelte';

	interface Props {
		sessionId: string;
		pages: PageInfo[];
		currentPage: number;
		onpageselect: (index: number) => void;
	}

	let { sessionId, pages, currentPage, onpageselect }: Props = $props();

	let containerEl: HTMLDivElement;

	$effect(() => {
		if (!containerEl) return;
		const activeEl = containerEl.querySelector(`[data-thumb-index="${currentPage}"]`);
		if (activeEl) {
			activeEl.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
		}
	});
</script>

<div
	bind:this={containerEl}
	class="flex h-full w-40 flex-col gap-2 overflow-y-auto border-r border-gray-200 bg-gray-50 p-3"
>
	<h3 class="text-xs font-semibold uppercase tracking-wider text-gray-500">Pages</h3>
	{#each pages as page (page.index)}
		<div data-thumb-index={page.index}>
			<PageThumbnail
				pageIndex={page.index}
				thumbnailUrl={pageThumbnailUrl(sessionId, page.index)}
				isActive={currentPage === page.index}
				onclick={() => onpageselect(page.index)}
			/>
		</div>
	{/each}
</div>
