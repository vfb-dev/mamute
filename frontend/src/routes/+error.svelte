<script>
	import { page } from '$app/state';
	import { primaryButtonStyles } from '#lib/primary-button.js';

	const errorTitle = $derived(page.status === 404 ? 'Página não encontrada' : 'Não foi possível carregar a página');
</script>

<svelte:head>
	<title>{errorTitle} | Mamute IA</title>
</svelte:head>

<main class="flex w-full flex-1 flex-col items-center justify-center gap-4 px-4 py-12 text-center">
	<p class="font-mono text-sm text-green-800">Erro {page.status}</p>
	<h1 class="text-3xl font-bold">{errorTitle}</h1>
	<a class={[primaryButtonStyles, 'inline-flex min-h-11 items-center rounded-md px-4 text-sm focus-visible:outline-2 focus-visible:outline-offset-[3px] focus-visible:outline-ring']} href="/">
		Voltar ao início
	</a>
</main>
