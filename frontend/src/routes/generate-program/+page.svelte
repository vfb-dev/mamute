<script>
	import mamuteHero from '#lib/assets/mamute-hero.jpg';
	import { primaryButtonStyles } from '#lib/primary-button.js';
	import { AudioLines, Check, Mic, MicOff, Phone, PhoneOff, UserRound } from '@lucide/svelte';
	import { onDestroy, onMount, tick } from 'svelte';
	import { useClerkContext } from 'svelte-clerk';

	const clerk = useClerkContext();
	let provider = $state('');
	let unavailablePhoto = $state('');
	let inCall = $state(false);
	let connecting = $state(false);
	let muted = $state(false);
	let botSpeaking = $state(false);
	let userSpeaking = $state(false);
	let thinking = $state(false);
	let saved = $state(false);
	let error = $state('');
	let stage = $state('');
	let progress = $state('');
	/** @type {{name: string, text: string}[]} */
	let transcript = $state([]);
	/** @type {HTMLDivElement | undefined} */
	let log = $state();
	/** @type {import('@pipecat-ai/client-js').PipecatClient | undefined} */
	let client;
	/** @type {AbortController | undefined} */
	let session;

	async function hangUp(message = '') {
		session?.abort();
		session = undefined;
		const previous = client;
		client = undefined;
		inCall = connecting = botSpeaking = userSpeaking = thinking = muted = false;
		error = message;
		await previous?.disconnect().catch(() => {});
	}

	/** @param {AbortSignal} signal */
	async function checkVoice(signal) {
		const response = await fetch('/api/voice/status', { signal, cache: 'no-store' });
		const data = await response.json().catch(() => null);
		if (signal.aborted) return false;
		if (!response.ok || !data?.ready) {
			error = data?.detail ?? 'O serviço de voz está indisponível. Tente novamente em instantes.';
			return false;
		}
		provider = data.provider;
		return true;
	}

	// Informe o provedor antes de pedir o microfone.
	onMount(() => {
		const controller = new AbortController();
		void checkVoice(controller.signal).catch(() => {
			if (!controller.signal.aborted) error = 'Não foi possível consultar o serviço de voz.';
		});
		return () => controller.abort();
	});

	onDestroy(() => { void hangUp(); });

	/** @param {{type: string, text: string, stage: string, count: number, total: number, planId?: number}} data */
	async function receive(data) {
		if (data.type !== 'coach' && data.type !== 'user') return;
		thinking = data.type === 'user';
		if (data.type === 'coach') {
			stage = data.stage;
			progress = `${data.count} de ${data.total} dados`;
			saved = Boolean(data.planId);
		}
		transcript.push({ name: thinking ? 'Você' : 'Mamute IA', text: data.text });
		await tick();
		if (log) log.scrollTop = log.scrollHeight;
	}

	async function startCall() {
		if (inCall) return;
		error = stage = progress = '';
		saved = false;
		transcript = [];
		if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
			error = 'Para usar o microfone, abra o Mamute em HTTPS ou no localhost em um navegador compatível.';
			return;
		}

		inCall = connecting = true;
		session = new AbortController();
		const { signal } = session;
		const fail = (/** @type {string} */ message) => {
			if (!signal.aborted) void hangUp(message);
		};
		try {
			if (!await checkVoice(signal)) {
				if (!signal.aborted) await hangUp(error);
				return;
			}
			const [{ PipecatClient, LogLevel }, { WebSocketTransport, WavMediaManager }] = await Promise.all([
				import('@pipecat-ai/client-js'),
				import('@pipecat-ai/websocket-transport')
			]);
			if (signal.aborted) return;
			const url = new URL('/api/voice/call', location.href);
			url.protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
			client = new PipecatClient({
				transport: new WebSocketTransport({ mediaManager: new WavMediaManager(512, 16000) }),
				enableMic: true,
				enableCam: false,
				callbacks: {
					onBotReady: () => { if (!signal.aborted) connecting = false; },
					onServerMessage: (data) => { if (!signal.aborted) void receive(data); },
					onBotStartedSpeaking: () => { if (!signal.aborted) botSpeaking = true; },
					onBotStoppedSpeaking: () => {
						if (signal.aborted) return;
						botSpeaking = false;
						if (stage === 'encerrada') void hangUp();
					},
					onVadUserStartedSpeaking: () => { if (!signal.aborted) userSpeaking = true; },
					onVadUserStoppedSpeaking: () => { if (!signal.aborted) userSpeaking = false; },
					onDeviceError: () => fail('Não consegui acessar o microfone. Confira a permissão do navegador e tente novamente.'),
					onError: ({ data }) => {
						const quota = data && typeof data === 'object' && 'error' in data && data.error === 'quota_exceeded';
						fail(quota
							? 'O limite de uso do serviço de IA foi atingido. Tente novamente mais tarde.'
							: 'Ocorreu um erro na chamada. Tente novamente em instantes.');
					},
					onDisconnected: () => fail(stage === 'encerrada' ? '' : 'A chamada foi interrompida. Você pode iniciar outra.')
				}
			});
			client.setLogLevel(LogLevel.WARN);
			await client.connect({ wsUrl: url.href });
		} catch {
			fail('Não foi possível conectar ao Mamute. Verifique sua conexão e o acesso ao microfone.');
		}
	}

	function toggleMic() {
		muted = !muted;
		client?.enableMic(!muted);
		if (muted) userSpeaking = false;
	}

	const participants = $derived([
		{
			name: 'Mamute IA',
			description: 'Treino e nutrição',
			photo: mamuteHero,
			speaking: botSpeaking,
			status: !inCall ? 'Aguardando' : connecting ? 'Conectando' : botSpeaking ? 'Falando' :
				stage === 'gerando' ? 'Criando plano' : thinking ? 'Pensando' : 'Ouvindo'
		},
		{
			name: 'Você',
			description: clerk.user?.firstName || clerk.user?.username || 'Participante',
			photo: clerk.user?.imageUrl === unavailablePhoto ? undefined : clerk.user?.imageUrl,
			speaking: userSpeaking,
			status: muted ? 'Microfone desligado' : userSpeaking ? 'Falando' : 'Pronto'
		}
	]);
</script>

<svelte:window onpagehide={() => void hangUp()} />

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
				{connecting ? 'Conectando ao Mamute…' : stage === 'gerando' ? 'Montando seu programa…' : 'Responda em voz alta após cada pergunta.'}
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
						'ring-2 ring-offset-[3px] motion-safe:transition-shadow',
						participant.speaking ? 'ring-green-600 shadow-[0_0_0_10px_#dcfce7]' : 'ring-green-700/50'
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
						participant.speaking || participant.status === 'Pronto'
							? 'border-green-800/15 bg-accent text-green-800'
							: 'border-green-900/15 bg-[#f6faf7] text-[#526359]'
					]}
				>
					{#if participant.speaking}
						<AudioLines class="motion-safe:animate-pulse" size={14} aria-hidden="true" />
					{:else}
						<span class="size-1.5 rounded-full bg-current" aria-hidden="true"></span>
					{/if}
					{participant.status}
				</span>
			</section>
		{/each}
	</div>

	{#if transcript.length}
		<section class="w-full rounded-xl border border-green-900/15 bg-white text-left shadow-xs">
			<div class="flex items-center justify-between gap-2 border-b border-green-900/10 px-4 py-3 sm:px-5">
				<h2 class="text-sm font-bold">Transcrição da chamada</h2>
				<span class="text-xs font-medium text-green-800">
					{stage === 'revisão' || stage === 'correção' ? 'Conferir dados' : progress}
				</span>
			</div>
			<div bind:this={log} role="log" aria-label="Conversa"
				class="max-h-52 space-y-4 overflow-y-auto overscroll-contain px-4 py-4 text-sm leading-relaxed sm:px-5">
				{#each transcript as line}
					<div>
						<p class="mb-0.5 text-xs font-semibold text-green-800">{line.name}</p>
						<p class="break-words">{line.text}</p>
					</div>
				{/each}
			</div>
		</section>
	{/if}

	{#if error}
		<p role="alert" class="max-w-lg text-sm font-medium text-red-800">{error}</p>
	{/if}

	{#if saved}
		<div class="flex flex-wrap items-center justify-center gap-2 text-sm text-green-900" role="status">
			<Check size={18} aria-hidden="true" /> Programa salvo.
			<a class="font-bold underline underline-offset-4" href="/profile">Ver meu programa</a>
		</div>
	{/if}

	<div class="flex flex-wrap items-center justify-center gap-3">
		{#if inCall && !connecting}
			<button type="button" onclick={toggleMic} aria-pressed={muted}
				aria-label="Silenciar microfone" title={muted ? 'Ativar microfone' : 'Silenciar microfone'}
				class="grid size-12 cursor-pointer place-items-center rounded-full border border-green-900/20 bg-white text-green-900 hover:bg-accent">
				{#if muted}<MicOff size={19} />{:else}<Mic size={19} />{/if}
			</button>
		{/if}
		<button
			type="button"
			class={[
				'inline-flex min-h-12 cursor-pointer items-center justify-center gap-2.5 rounded-full px-7 text-sm motion-safe:transition-colors sm:text-base',
				'focus-visible:outline-2 focus-visible:outline-offset-[3px] focus-visible:outline-ring',
				inCall ? 'bg-red-700 font-[650] text-white hover:bg-red-800' : primaryButtonStyles
			]}
			onclick={() => inCall ? hangUp() : startCall()}
		>
			{#if inCall}
				<PhoneOff size={18} aria-hidden="true" /> {connecting ? 'Cancelar' : 'Encerrar chamada'}
			{:else}
				<Phone size={18} aria-hidden="true" /> {transcript.length ? 'Nova chamada' : 'Iniciar chamada'}
			{/if}
		</button>
	</div>
	{#if !inCall}
		<p class="max-w-md text-xs leading-relaxed text-[#43574a]">
			{#if provider === 'gemini'}
				O Google Gemini processa sua voz e suas respostas. No plano gratuito, teste só com dados fictícios.
			{:else if provider === 'openai'}
				A OpenAI processa sua voz e suas respostas durante a chamada.
			{:else}
				O serviço de IA processa sua voz e suas respostas durante a chamada.
			{/if}
			O Mamute salva apenas o programa que você autorizar.
		</p>
	{/if}
</main>
