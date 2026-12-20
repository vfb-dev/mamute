<script>
	import './layout.css';
	import { page } from '$app/state';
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
		
		<div class={page.route.id === '/' ? 'flex w-full flex-1 flex-col' : 'app-content'}>
			{@render children()}
		</div>
	</div>
</ClerkProvider>
