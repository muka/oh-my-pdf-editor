<script lang="ts">
	import type { Snippet } from 'svelte';

	interface Props {
		variant?: 'primary' | 'secondary' | 'ghost';
		disabled?: boolean;
		onclick?: () => void;
		children: Snippet;
	}

	let { variant = 'secondary', disabled = false, onclick, children }: Props = $props();

	const classes: Record<string, string> = {
		primary:
			'bg-blue-500 text-white hover:bg-blue-600 disabled:bg-blue-300',
		secondary:
			'bg-white text-gray-700 border border-gray-300 hover:bg-gray-50 disabled:text-gray-400',
		ghost: 'text-gray-600 hover:bg-gray-100 disabled:text-gray-400'
	};
</script>

<button
	class="inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition-colors {classes[variant]}"
	{disabled}
	{onclick}
>
	{@render children()}
</button>
