<script module>
	import { ptBR } from '@clerk/localizations/pt-BR';

	// Use o mesmo nome nas telas de autenticação, inclusive antes da atualização no Clerk.
	const localization = JSON.parse(JSON.stringify(ptBR).replaceAll('{{applicationName}}', 'Mamute IA'));
</script>

<script>
	import './layout.css';
	import { page } from '$app/state';
	import favicon from '#lib/assets/mamute-logo-engraved.png';
	import Footer from '#lib/components/Footer.svelte';
	import Navbar from '#lib/components/Navbar.svelte';
	import { ClerkProvider } from 'svelte-clerk';

	/** @type {{children: import('svelte').Snippet}} */
	let { children } = $props();
</script>

<svelte:head>
	<link rel="icon" type="image/png" href={favicon} />
	<title>Mamute IA</title>
</svelte:head>

<ClerkProvider {localization}>
	<div class="app-shell">
		<Navbar />

		<div class={page.route.id === '/' ? 'flex w-full flex-1 flex-col' : 'app-content'}>
			{@render children()}
		</div>
		
		<Footer />
	</div>
</ClerkProvider>
