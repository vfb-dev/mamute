<script>
	import { ArrowUp, LoaderCircle, MessageCircle } from '@lucide/svelte';
	import { tick } from 'svelte';
	import coachAvatar from '#lib/assets/coach-wink.webp';

	/**
	 * @type {{
	 *   transcript: { name: string, text: string }[], stage: string, count: number, total: number,
	 *   active: boolean, chat: boolean, thinking: boolean, enabled: boolean, choices: string[],
	 *   send: (text: string) => Promise<boolean>
	 * }}
	 */
	let { transcript, stage, count, total, active, chat, thinking, enabled, send, choices } = $props();
	let draft = $state('');
	/** @type {HTMLDivElement | undefined} */
	let log = $state();
	/** @type {HTMLInputElement | undefined} */
	let field = $state();
	const suggestions = $derived(stage === 'convite' ? ['Vamos começar']
		: stage === 'revisão' ? ['Gerar e salvar', 'Corrigir dados'] : choices);
	const generating = $derived(stage === 'gerando');

	$effect(() => {
		if (transcript.length && log) log.scrollTop = log.scrollHeight;
	});

	async function submit(text = draft) {
		const message = text.trim();
		if (!enabled || !message) return;
		if (await send(message)) {
			draft = '';
			await tick();
			if (window.matchMedia('(pointer: fine)').matches) field?.focus({ preventScroll: true });
		}
	}
</script>

<section class="w-full overflow-hidden rounded-2xl border border-green-900/15 bg-white text-left shadow-xs">
	<div class="flex items-center justify-between gap-2 border-b border-green-900/10 px-4 py-3 sm:px-5">
		<div class="flex items-center gap-2.5">
			{#if chat}
				<img src={coachAvatar} width="36" height="36" alt="" class="size-9 rounded-full object-cover object-top" />
			{:else}
				<MessageCircle size={18} class="text-green-800" aria-hidden="true" />
			{/if}
			<h2 class="text-sm font-bold">{chat ? 'Mamute IA' : 'Conversa da chamada'}</h2>
		</div>
		<span class="text-xs font-semibold text-green-800">
			{#if !active}
				Conversa encerrada
			{:else if stage === 'revisão' || stage === 'correção'}
				Conferir dados
			{:else if generating}
				Gerando plano
			{:else}
				{count} de {total} dados
			{/if}
		</span>
	</div>
	{#if active && total && count}
		<div class="h-1 bg-accent" aria-hidden="true">
			<div class="h-full bg-green-700 motion-safe:transition-all" style:width={count / total * 100 + '%'}></div>
		</div>
	{/if}
	<div bind:this={log} role="log" aria-label="Mensagens da entrevista" aria-live="polite"
		class={['space-y-3 overflow-y-auto overscroll-contain px-4 py-4 text-sm leading-relaxed sm:px-5',
			chat ? 'h-[clamp(13rem,40svh,24rem)]' : 'max-h-52']}>
		{#each transcript as line}
			{@const mine = line.name === 'Você'}
			<div class={['flex flex-col gap-1', mine ? 'items-end' : 'items-start']}>
				<span class="px-1 text-xs font-medium text-[#526359]">{line.name}</span>
				<p class={['max-w-[90%] rounded-2xl px-3.5 py-2.5 whitespace-pre-wrap wrap-anywhere sm:max-w-[83%]',
					mine ? 'rounded-tr-sm bg-green-800 text-white' : 'rounded-tl-sm bg-[#eff7f2] text-[#14291c]']}>
					{line.text}
				</p>
			</div>
		{/each}
		{#if active && (thinking || generating)}
			<p class="flex items-center gap-2 px-1 text-xs font-medium text-green-800">
				<LoaderCircle size={14} class="motion-safe:animate-spin" aria-hidden="true" />
				{generating ? 'Montando seu programa…' : 'Lendo sua resposta…'}
			</p>
		{/if}
	</div>
	{#if active && !generating && stage !== 'encerrada'}
		<div class="space-y-3 border-t border-green-900/10 p-3 sm:p-4">
			{#if enabled && suggestions.length && !draft}
				<div class="flex flex-wrap gap-2">
					{#each suggestions as suggestion}
						<button type="button" onclick={() => submit(suggestion)}
							class="cursor-pointer rounded-full border border-green-800/20 bg-accent px-3.5 py-2 text-xs font-semibold text-green-900 hover:border-green-700">
							{suggestion}
						</button>
					{/each}
				</div>
			{/if}
			<form class="flex items-center gap-2 rounded-3xl border border-green-900/20 bg-[#fbfdfc] p-1.5 focus-within:border-green-700 focus-within:ring-2 focus-within:ring-green-700/10"
				onsubmit={(event) => { event.preventDefault(); void submit(); }}>
				<input bind:this={field} bind:value={draft} type="text" maxlength="1000" autocomplete="off"
					aria-label="Mensagem para o Mamute IA" enterkeyhint="send"
					placeholder={chat ? 'Digite sua resposta…' : 'Ou responda por texto…'}
					class="min-w-0 flex-1 bg-transparent pl-3 text-base outline-none placeholder:text-[#65776b] sm:text-sm" />
				<button type="submit" aria-label="Enviar mensagem" disabled={!enabled || !draft.trim()}
					class="grid size-10 shrink-0 cursor-pointer place-items-center rounded-full bg-green-800 text-white hover:bg-green-900 disabled:cursor-not-allowed disabled:bg-[#dfebe3] disabled:text-[#627669]">
					<ArrowUp size={20} aria-hidden="true" />
				</button>
			</form>
		</div>
	{/if}
</section>
