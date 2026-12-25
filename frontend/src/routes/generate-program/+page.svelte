<script>
	import coachAvatar from '#lib/assets/coach-wink.webp';
	import { primaryButtonStyles } from '#lib/primary-button.js';
	import { AudioLines, Check, MessageCircle, Mic, MicOff, Phone, PhoneOff, UserRound, X } from '@lucide/svelte';
	import { onDestroy, onMount } from 'svelte';
	import { useClerkContext } from 'svelte-clerk';
	import Conversation from './Conversation.svelte';
	import { canSpeak, listen, loadAylaVoice, recognitionAPI, speak } from './browser-voice.js';
	import { openAudio, playKokoro } from './kokoro.js';

	const clerk = useClerkContext();
	const quotaError = 'O limite de uso do serviço de IA foi atingido. Tente novamente mais tarde.';
	let provider = $state('');
	let unavailablePhoto = $state('');
	let active = $state(false);
	let chat = $state(false);
	const browserVoice = $derived(!chat && provider === 'gemini');
	let voiceHint = $state('');
	let voiceNotice = $state('');
	let micAvailable = $state(true);
	/** @type {string[]} */
	let choices = $state([]);
	/** @type {AbortController | undefined} */
	let speech;
	/** @type {ReturnType<typeof loadAylaVoice> | undefined} */
	let fallbackVoice;
	/** @type {AudioContext | undefined} */
	let output;
	/** @type {ReturnType<typeof playKokoro> | undefined} */
	let playback;
	let preparingVoice = $state(false);
	let showVoiceHint = $state(false);
	let connecting = $state(false);
	let muted = $state(false);
	let botSpeaking = $state(false);
	let userSpeaking = $state(false);
	let waitingForReply = $state(false);
	let thinking = $state(false);
	let saved = $state(false);
	let error = $state('');
	let stage = $state('');
	let count = $state(0);
	let total = $state(0);
	/** @type {{name: string, text: string}[]} */
	let transcript = $state([]);
	/** @type {import('@pipecat-ai/client-js').PipecatClient | undefined} */
	let client;
	/** @type {WebSocket | undefined} */
	let socket;
	/** @type {AbortController | undefined} */
	let session;

	function stopVoice() {
		speech?.abort();
		speech = undefined;
		playback = undefined;
		preparingVoice = botSpeaking = userSpeaking = false;
	}

	async function listenForReply() {
		if (!browserVoice || !waitingForReply || muted || botSpeaking || !session) return;
		stopVoice();
		speech = new AbortController();
		const { signal } = speech;
		try {
			const text = await listen(signal, () => { userSpeaking = true; });
			if (signal.aborted) return;
			userSpeaking = false;
			await send(text);
		} catch (reason) {
			if (signal.aborted) return;
			stopVoice();
			muted = true;
			voiceNotice = reason instanceof Error && reason.message === 'no-speech'
				? 'Não ouvi sua resposta. Ative o microfone para tentar de novo ou digite.'
				: 'Não consegui ouvir pelo navegador. Verifique a permissão do microfone ou continue por texto.';
		}
	}

	/**
	 * @param {string} text
	 * @param {number} [rate]
	 */
	async function readQuestion(text, rate) {
		stopVoice();
		if (!session) return;
		speech = new AbortController();
		const { signal } = speech;
		botSpeaking = preparingVoice = true;
		let spoken = false;
		if (rate && output) {
			playback = playKokoro(output, rate, signal);
			spoken = await playback.done;
		}
		if (!spoken && !signal.aborted && session) {
			fallbackVoice ??= loadAylaVoice(session.signal).catch(() => undefined);
			const voice = await fallbackVoice;
			if (signal.aborted) return;
			preparingVoice = false;
			if (voice) spoken = await speak(text, signal, voice).catch(() => false);
		}
		if (signal.aborted) return;
		preparingVoice = botSpeaking = false;
		if (stage === 'encerrada') {
			await hangUp();
			return;
		}
		if (!spoken) voiceNotice = 'A voz da Ayla está indisponível. Acompanhe as perguntas por texto.';
		await listenForReply();
	}

	async function hangUp(message = '') {
		stopVoice();
		void output?.close().catch(() => {});
		output = fallbackVoice = undefined;
		voiceNotice = '';
		session?.abort();
		session = undefined;
		socket?.close();
		socket = undefined;
		const previous = client;
		client = undefined;
		active = connecting = botSpeaking = userSpeaking = thinking = muted = waitingForReply = false;
		error = message;
		await previous?.disconnect().catch(() => {});
	}

	/** @param {AbortSignal} signal */
	async function checkService(signal) {
		const response = await fetch('/api/voice/status', { signal, cache: 'no-store' });
		const data = await response.json().catch(() => null);
		if (signal.aborted) return false;
		if (!response.ok || !data?.ready) {
			error = data?.detail ?? 'O serviço de IA está indisponível. Tente novamente em instantes.';
			return false;
		}
		provider = data.provider;
		micAvailable = true;
		voiceHint = '';
		if (provider === 'gemini') {
			micAvailable = Boolean(recognitionAPI());
			voiceHint = !micAvailable && !window.AudioContext && !canSpeak()
				? 'Este navegador não oferece voz. Você pode responder pelo chat.' : '';
		} else if (!window.isSecureContext || typeof navigator.mediaDevices?.getUserMedia !== 'function') {
			voiceHint = 'Para usar o microfone, abra esta página via HTTPS em um navegador compatível ou use o chat.';
		}
		return true;
	}

	const preview = new AbortController();
	onMount(() => {
		void checkService(preview.signal).catch(() => {
			if (!preview.signal.aborted) error = 'Não foi possível consultar o serviço de IA.';
		});
		return () => preview.abort();
	});
	onDestroy(() => { void hangUp(); });

	/** @param {{type: string, text: string, stage: string, count: number, total: number, planId?: number, error?: string, choices?: string[], audioRate?: number}} data */
	function receive(data) {
		if (data.type === 'error') {
			if (browserVoice) {
				stopVoice();
				muted = true;
			}
			thinking = false;
			stage = data.stage ?? stage;
			waitingForReply = true;
			error = data.error === 'quota_exceeded' ? quotaError : data.error === 'invalid_message'
				? 'Digite uma mensagem de até 1.000 caracteres.'
				: 'Não consegui processar sua resposta. Tente novamente.';
			return;
		}
		if (data.type !== 'coach' && data.type !== 'user') return;
		error = '';
		connecting = false;
		thinking = data.type === 'user';
		if (data.type === 'coach') {
			stage = data.stage;
			count = data.count;
			total = data.total;
			saved = Boolean(data.planId);
			choices = data.choices ?? [];
		}
		waitingForReply = (chat || browserVoice) && !thinking && stage !== 'gerando' && stage !== 'encerrada';
		transcript.push({ name: thinking ? 'Você' : 'Ayla', text: data.text });
		if (browserVoice && data.type === 'coach') void readQuestion(data.text, data.audioRate);
		if (chat && stage === 'encerrada') void hangUp();
	}

	/** @param {boolean} textOnly */
	async function start(textOnly) {
		if (active) return;
		if (!textOnly && voiceHint) {
			showVoiceHint = !showVoiceHint;
			return;
		}
		showVoiceHint = false;
		preview.abort();
		chat = textOnly;
		if (!chat && provider !== 'openai') output = openAudio();
		error = stage = '';
		count = total = 0;
		saved = false;
		transcript = [];
		choices = [];
		active = connecting = true;
		session = new AbortController();
		const { signal } = session;
		const fail = (/** @type {string} */ message) => {
			if (!signal.aborted) void hangUp(message);
		};
		try {
			if (!await checkService(signal)) {
				fail(error);
				return;
			}
			const url = new URL(chat ? '/api/voice/chat' : '/api/voice/call', location.href);
			url.protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
			if (chat || browserVoice) {
				if (browserVoice && output?.state === 'running') {
					url.searchParams.set('audio', 'kokoro');
				} else if (browserVoice && !micAvailable) {
					fallbackVoice = loadAylaVoice(signal);
					if (!await fallbackVoice) {
						fail('A voz da Ayla e o microfone estão indisponíveis neste navegador. Use o chat.');
						return;
					}
					if (signal.aborted) return;
				}
				if (browserVoice && !micAvailable) {
					muted = true;
					voiceNotice = window.isSecureContext
						? 'Este navegador não reconhece fala. Ouça as perguntas e responda pelo teclado.'
						: 'Abra esta página via HTTPS para usar o microfone. Você pode responder pelo teclado.';
				}
				socket = new WebSocket(url);
				socket.binaryType = 'arraybuffer';
				socket.onmessage = ({ data }) => {
					if (signal.aborted) return;
					if (data instanceof ArrayBuffer) {
						preparingVoice = false;
						playback?.push(data);
						return;
					}
					try {
						const message = JSON.parse(data);
						if (message.type === 'audio-end') playback?.end(message.ok);
						else receive(message);
					} catch {
						fail('Não consegui ler a resposta da Ayla. Inicie outra conversa.');
					}
				};
				socket.onclose = ({ reason }) => {
					// O servidor fecha o socket antes de o navegador terminar a despedida.
					if (stage === 'encerrada') return;
					fail(reason === 'idle'
						? 'A conversa foi encerrada após 10 minutos sem atividade.'
						: 'A conexão foi interrompida. Inicie outra conversa.');
				};
				return;
			}
			const [{ PipecatClient, LogLevel }, { WebSocketTransport, WavMediaManager }] = await Promise.all([
				import('@pipecat-ai/client-js'),
				import('@pipecat-ai/websocket-transport')
			]);
			if (signal.aborted) return;
			client = new PipecatClient({
				transport: new WebSocketTransport({ mediaManager: new WavMediaManager(512, 16000) }),
				enableMic: true,
				enableCam: false,
				callbacks: {
					onBotReady: () => { if (!signal.aborted) connecting = false; },
					onServerMessage: (data) => { if (!signal.aborted) receive(data); },
					onBotStartedSpeaking: () => {
						if (signal.aborted) return;
						botSpeaking = true;
						waitingForReply = false;
					},
					onBotStoppedSpeaking: () => {
						if (signal.aborted) return;
						botSpeaking = false;
						waitingForReply = stage !== 'gerando' && stage !== 'encerrada';
						if (stage === 'encerrada') void hangUp();
					},
					onVadUserStartedSpeaking: () => { if (!signal.aborted) userSpeaking = true; },
					onVadUserStoppedSpeaking: () => { if (!signal.aborted) userSpeaking = false; },
					onDeviceError: () => fail('Microfone indisponível. Libere o acesso no navegador ou use o chat.'),
					onError: ({ data }) => {
						const quota = data && typeof data === 'object' && 'error' in data && data.error === 'quota_exceeded';
						fail(quota ? quotaError : 'Ocorreu um erro na chamada. Tente novamente em instantes.');
					},
					onDisconnected: () => fail(stage === 'encerrada' ? '' : 'A chamada foi interrompida. Você pode iniciar outra.')
				}
			});
			client.setLogLevel(LogLevel.WARN);
			await client.connect({ wsUrl: url.href });
		} catch {
			fail(chat ? 'Não foi possível conectar ao chat. Tente novamente.'
				: 'Não foi possível iniciar a chamada. Verifique o microfone ou use o chat.');
		}
	}

	/** @param {string} text */
	async function send(text) {
		if (!session || !waitingForReply || userSpeaking || !text.trim()) return false;
		if (browserVoice) stopVoice();
		const { signal } = session;
		waitingForReply = false;
		thinking = true;
		error = '';
		try {
			if (socket?.readyState === WebSocket.OPEN) socket.send(text);
			else if (!chat && client) await client.sendText(text);
			else throw new Error('Conexão encerrada');
			return true;
		} catch {
			if (!signal.aborted) {
				waitingForReply = true;
				thinking = false;
				error = 'Não foi possível enviar a mensagem. Tente novamente.';
			}
			return false;
		}
	}

	function toggleMic() {
		muted = !muted;
		if (browserVoice) {
			voiceNotice = '';
			if (muted && !botSpeaking) stopVoice();
			if (!muted) void listenForReply();
			return;
		}
		client?.enableMic(!muted);
		if (muted) userSpeaking = false;
	}

	const compact = $derived(transcript.length > 0);
	const participants = $derived([
		{
			name: 'Ayla',
			description: 'Treino e nutrição',
			photo: coachAvatar,
			speaking: botSpeaking && !preparingVoice,
			status: !active ? 'Aguardando' : connecting ? 'Conectando' : preparingVoice ? 'Preparando voz' : botSpeaking ? 'Falando' :
				stage === 'gerando' ? 'Criando plano' : thinking ? 'Pensando' : muted ? 'Aguardando texto' : 'Ouvindo'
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
	<title>Gerar programa | Ayla</title>
</svelte:head>

<!-- Desconta a altura da barra de navegação e o espaçamento de .app-content. -->
<main
	class={[
		'mx-auto flex min-h-[calc(100svh-7rem-1px)] w-full max-w-[clamp(41rem,100svh,48rem)]',
		'flex-col items-center justify-center gap-5 sm:gap-6 text-center text-[#14291c]',
		'[@media(min-height:42rem)]:pb-12'
	]}
>
	<header>
		<h1 class="text-[clamp(1.625rem,min(7.5vw,4.5svh),2.25rem)] leading-[1.15] font-[750] tracking-[-0.045em]">
			Monte seu <span class="text-green-800">programa</span>
		</h1>
		<p class="mt-2.5 text-sm leading-relaxed text-balance text-[#43574a] sm:text-[0.9375rem]" aria-live="polite">
			{#if active && chat}
				{connecting ? 'Conectando com a Ayla…' : 'Responda por texto, no seu ritmo.'}
			{:else if active}
				{connecting ? 'Conectando com a Ayla…' : stage === 'gerando' ? 'Montando seu programa…' : 'Responda por voz ou digite sua resposta após cada pergunta.'}
			{:else}
				Converse com a Ayla por voz ou texto para montar seu treino e sua alimentação.
			{/if}
		</p>
	</header>

	{#if !chat || (!active && !transcript.length)}
		<div class="grid w-full grid-cols-2 gap-3 sm:gap-5">
			{#each participants as participant (participant.name)}
				<section
					class={[
						'flex min-w-0 flex-col items-center rounded-xl border border-green-900/15 bg-white shadow-xs',
						compact ? 'px-2 py-3' : 'px-2 py-7 sm:px-6 sm:py-[clamp(1.5rem,7svh-1rem,2.5rem)]'
					]}
				>
					<div
						class={[
							'grid place-items-center overflow-hidden rounded-full bg-accent text-green-800',
							compact ? 'size-11 sm:size-14' : 'size-20 sm:size-[clamp(5rem,14svh,7rem)]',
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

					<h2 class={['font-bold tracking-tight', compact ? 'mt-2 text-sm' : 'mt-5 text-base sm:text-xl']}>{participant.name}</h2>
					{#if !compact}
						<p class="mt-1 max-w-full truncate text-xs text-[#43574a] sm:text-sm">{participant.description}</p>
					{/if}

					<span
						class={[
							'inline-flex min-h-6 items-center gap-1.5 rounded-full border px-2.5 text-[0.6875rem] font-medium sm:text-xs',
							compact ? 'mt-1.5' : 'mt-4',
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
	{/if}

	{#if transcript.length}
		<Conversation
			{transcript} {stage} {count} {total} {active} {chat} {thinking} {send} {choices}
			enabled={waitingForReply && !userSpeaking}
		/>
	{/if}

	{#if voiceNotice}
		<p role="status" class="max-w-lg text-sm text-green-900">{voiceNotice}</p>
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

	<div class="flex w-full flex-wrap items-center justify-center gap-3">
		{#if active}
			{#if !chat && !connecting && micAvailable && stage !== 'encerrada'}
				<button type="button" onclick={toggleMic} aria-pressed={muted}
					aria-label="Silenciar microfone" title={muted ? 'Ativar microfone' : 'Silenciar microfone'}
					class="grid size-12 cursor-pointer place-items-center rounded-full border border-green-900/20 bg-white text-green-900 hover:bg-accent">
					{#if muted}<MicOff size={19} />{:else}<Mic size={19} />{/if}
				</button>
			{/if}
			<button type="button" onclick={() => hangUp()}
				class={['inline-flex min-h-11 cursor-pointer items-center justify-center gap-2 rounded-full px-6 text-sm font-semibold',
					chat ? 'border border-green-900/15 bg-white text-green-900 hover:bg-accent' : 'bg-red-700 text-white hover:bg-red-800']}>
				{#if chat}<X size={17} aria-hidden="true" />{:else}<PhoneOff size={18} aria-hidden="true" />{/if}
				{connecting ? 'Cancelar' : chat ? 'Encerrar chat' : 'Encerrar chamada'}
			</button>
		{:else}
			<div class="grid w-full max-w-sm gap-3 min-[360px]:grid-cols-2">
				<button type="button" onclick={() => start(true)}
					class={['inline-flex min-h-12 cursor-pointer items-center justify-center gap-2 rounded-full px-2 text-sm sm:text-base', primaryButtonStyles]}>
					<MessageCircle size={18} aria-hidden="true" /> {transcript.length ? 'Novo chat' : 'Iniciar chat'}
				</button>
				<button type="button" onclick={() => start(false)}
					aria-expanded={voiceHint ? showVoiceHint : undefined}
					aria-controls={voiceHint ? 'voice-hint' : undefined}
					class="inline-flex min-h-12 cursor-pointer items-center justify-center gap-2 rounded-full border border-green-900/25 bg-white px-2 text-sm font-semibold text-green-900 hover:bg-accent aria-expanded:border-green-700 aria-expanded:bg-accent sm:text-base">
					{#if voiceHint}<MicOff size={18} aria-hidden="true" />{:else}<Phone size={18} aria-hidden="true" />{/if}
					{transcript.length ? 'Nova chamada' : 'Chamada de voz'}
				</button>
			</div>
			{#if voiceHint}
				<p id="voice-hint" hidden={!showVoiceHint} class="max-w-md text-sm leading-relaxed text-green-900">
					{voiceHint}
				</p>
			{/if}
		{/if}
	</div>
	{#if !active && provider !== 'gemini'}
		<p class="max-w-lg text-xs leading-relaxed text-[#43574a]">
			{#if provider === 'openai'}
				A OpenAI processa suas mensagens e o áudio das chamadas.
			{:else}
				Você poderá conferir as respostas antes de gerar o programa.
			{/if}
		</p>
	{/if}
</main>
