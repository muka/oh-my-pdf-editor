<script lang="ts">
	import Button from '$lib/components/common/Button.svelte';

	interface Props {
		zoom: number;
		onzoom: (zoom: number) => void;
	}

	let { zoom, onzoom }: Props = $props();

	const steps = [0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0];

	function zoomIn() {
		const next = steps.find((s) => s > zoom);
		if (next) onzoom(next);
	}

	function zoomOut() {
		const prev = [...steps].reverse().find((s) => s < zoom);
		if (prev) onzoom(prev);
	}
</script>

<div class="flex items-center gap-1">
	<Button variant="ghost" onclick={zoomOut}>-</Button>
	<span class="min-w-[3rem] text-center text-sm text-gray-600">
		{Math.round(zoom * 100)}%
	</span>
	<Button variant="ghost" onclick={zoomIn}>+</Button>
</div>
