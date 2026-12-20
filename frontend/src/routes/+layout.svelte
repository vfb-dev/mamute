<script>
	import './layout.css';
	import favicon from '#lib/assets/mamute-logo-engraved.png';
	import Navbar from '#lib/components/Navbar.svelte';
	import { ClerkProvider } from 'svelte-clerk';

	/** @type {{children: import('svelte').Snippet}} */
	let { children } = $props();
</script>

<svelte:head>
	<link rel="icon" type="image/png" href={favicon} />
	<title>Mamute</title>
</svelte:head>

<ClerkProvider>
	<div class="app-shell">
		<Navbar />
		<div class="app-content">
			{@render children()}
		</div>
	</div>
</ClerkProvider>
