<script lang="ts">
	interface Props {
		pageIndex: number;
		thumbnailUrl: string;
		isActive: boolean;
		onclick: () => void;
	}

	let { pageIndex, thumbnailUrl, isActive, onclick }: Props = $props();
</script>

<button
	class="flex flex-col items-center gap-1 rounded-lg p-2 transition-colors
		{isActive ? 'bg-blue-100 ring-2 ring-blue-500' : 'hover:bg-gray-100'}"
	{onclick}
>
	<img
		src={thumbnailUrl}
		alt="Page {pageIndex + 1}"
		class="rounded border border-gray-200 shadow-sm"
		loading="lazy"
	/>
	<span class="text-xs text-gray-500">{pageIndex + 1}</span>
</button>
