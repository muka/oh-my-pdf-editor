<script lang="ts">
	import type { Snippet } from 'svelte';

	interface Props {
		accept?: string;
		onfile: (file: File) => void;
		children: Snippet;
	}

	let { accept = '.pdf', onfile, children }: Props = $props();
	let dragover = $state(false);

	function handleDrop(e: DragEvent) {
		e.preventDefault();
		dragover = false;
		const file = e.dataTransfer?.files[0];
		if (file) onfile(file);
	}

	function handleDragOver(e: DragEvent) {
		e.preventDefault();
		dragover = true;
	}

	function handleDragLeave() {
		dragover = false;
	}

	function handleClick() {
		const input = document.createElement('input');
		input.type = 'file';
		input.accept = accept;
		input.onchange = () => {
			const file = input.files?.[0];
			if (file) onfile(file);
		};
		input.click();
	}
</script>

<div
	role="button"
	tabindex="0"
	class="cursor-pointer rounded-xl border-2 border-dashed p-12 text-center transition-colors
		{dragover ? 'border-blue-500 bg-blue-50' : 'border-gray-300 hover:border-gray-400'}"
	ondrop={handleDrop}
	ondragover={handleDragOver}
	ondragleave={handleDragLeave}
	onclick={handleClick}
	onkeydown={(e) => e.key === 'Enter' && handleClick()}
>
	{@render children()}
</div>
