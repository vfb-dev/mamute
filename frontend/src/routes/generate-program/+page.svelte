<script>
	import mamuteHero from '#lib/assets/mamute-hero.jpg';
	import { primaryButtonStyles } from '#lib/primary-button.js';
	import { AudioLines, Phone, PhoneOff, UserRound } from '@lucide/svelte';
	import { useClerkContext } from 'svelte-clerk';

	const clerk = useClerkContext();
	let unavailablePhoto = $state('');

	// A prévia altera apenas a interface, sem acessar o microfone.
	let inCall = $state(false);

	const participants = $derived([
		{
			name: 'Mamute IA',
			description: 'Treino e nutrição',
			photo: mamuteHero,
			ready: false
		},
		{
			name: 'Você',
			description: clerk.user?.firstName || clerk.user?.username || 'Participante',
			photo: clerk.user?.imageUrl === unavailablePhoto ? undefined : clerk.user?.imageUrl,
			ready: true
		}
	]);
</script>

<svelte:head>
	<title>Gerar programa | Mamute</title>
</svelte:head>

<!-- Desconta a altura da barra de navegação e o espaçamento de .app-content. -->
<main
	class={[
		'mx-auto flex min-h-[calc(100svh-7rem-1px)] w-full max-w-[clamp(41rem,100svh,48rem)]',
		'flex-col items-center justify-center gap-[clamp(1.375rem,4svh,2rem)] text-center text-[#14291c]',
		'[@media(min-height:42rem)]:pb-12'
	]}
>
	<header>
		<h1 class="text-[clamp(1.625rem,min(7.5vw,4.5svh),2.25rem)] leading-[1.15] font-[750] tracking-[-0.045em]">
			Monte seu <span class="text-green-800">programa</span>
		</h1>
		<p class="mt-2.5 text-sm leading-relaxed text-balance text-[#43574a] sm:text-[0.9375rem]" aria-live="polite">
			{#if inCall}
				Esta é uma simulação de chamada. Seu microfone não está em uso.
			{:else}
				Converse por voz com o Mamute para criar seu plano de treino e alimentação.
			{/if}
		</p>
	</header>

	<div class="grid w-full grid-cols-2 gap-3 sm:gap-5">
		{#each participants as participant (participant.name)}
			<section
				class={[
					'flex min-w-0 flex-col items-center rounded-xl border border-green-900/15 bg-white shadow-xs',
					'px-2 py-7 sm:px-6 sm:py-[clamp(1.5rem,7svh-1rem,2.5rem)]'
				]}
			>
				<div
					class={[
						'grid size-20 place-items-center overflow-hidden rounded-full bg-accent text-green-800 sm:size-[clamp(5rem,14svh,7rem)]',
						'ring-2 ring-green-700/50 ring-offset-[3px]'
					]}
				>
					{#if participant.photo}
						<img
							class="size-full object-cover object-top"
							src={participant.photo}
							alt=""
							width="112"
							height="112"
							onerror={() => (unavailablePhoto = participant.photo ?? '')}
						/>
					{:else}
						<UserRound class="size-1/2" strokeWidth={1.5} aria-hidden="true" />
					{/if}
				</div>

				<h2 class="mt-5 text-base font-bold tracking-tight sm:text-xl">{participant.name}</h2>
				<p class="mt-1 max-w-full truncate text-xs text-[#43574a] sm:text-sm">{participant.description}</p>

				<span
					class={[
						'mt-4 inline-flex min-h-6 items-center gap-1.5 rounded-full border px-2.5 text-[0.6875rem] font-medium sm:text-xs',
						inCall || participant.ready
							? 'border-green-800/15 bg-accent text-green-800'
							: 'border-green-900/15 bg-[#f6faf7] text-[#526359]'
					]}
				>
					{#if inCall}
						<AudioLines size={14} aria-hidden="true" />
						Em chamada
					{:else}
						<span class="size-1.5 rounded-full bg-current" aria-hidden="true"></span>
						{participant.ready ? 'Pronto' : 'Aguardando'}
					{/if}
				</span>
			</section>
		{/each}
	</div>

	<button
		type="button"
		class={[
			'inline-flex min-h-12 cursor-pointer items-center justify-center gap-2.5 rounded-full px-8 text-sm motion-safe:transition-colors sm:text-base',
			'focus-visible:outline-2 focus-visible:outline-offset-[3px] focus-visible:outline-ring',
			inCall ? 'bg-red-700 font-[650] text-white hover:bg-red-800' : primaryButtonStyles
		]}
		onclick={() => (inCall = !inCall)}
	>
		{#if inCall}
			<PhoneOff size={18} aria-hidden="true" /> Encerrar chamada
		{:else}
			<Phone size={18} aria-hidden="true" /> Iniciar chamada
		{/if}
	</button>
</main>
