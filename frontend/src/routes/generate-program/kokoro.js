/** Abra o contexto no clique da chamada, antes da primeira requisição. */
export function openAudio() {
	try {
		const context = new window.AudioContext();
		void context.resume().catch(() => {});
		return context;
	} catch {
		return undefined;
	}
}

/**
 * Agenda os trechos PCM em sequência. O fim do envio pelo servidor pode chegar
 * vários segundos antes de a última frase terminar de tocar.
 * @param {AudioContext} context
 * @param {number} rate
 * @param {AbortSignal} signal
 */
export function playKokoro(context, rate, signal) {
	/** @type {Set<AudioBufferSourceNode>} */
	const sources = new Set();
	let next = 0;
	let complete = false;
	let stopped = false;
	/** @type {(ok: boolean) => void} */
	let resolve;
	/** @type {Promise<boolean>} */
	const done = new Promise((finish) => { resolve = finish; });
	let timeout = setTimeout(cancel, 20000);

	/** @param {boolean} ok */
	function finish(ok) {
		if (stopped) return;
		stopped = true;
		clearTimeout(timeout);
		signal.removeEventListener('abort', cancel);
		for (const source of sources) source.stop();
		sources.clear();
		resolve(ok);
	}

	function cancel() {
		finish(false);
	}

	/** @param {ArrayBuffer} data */
	function push(data) {
		if (stopped || complete) return;
		try {
			const pcm = new Int16Array(data);
			const buffer = context.createBuffer(1, pcm.length, rate);
			const samples = buffer.getChannelData(0);
			for (let i = 0; i < pcm.length; i++) samples[i] = pcm[i] / 32768;
			const source = context.createBufferSource();
			source.buffer = buffer;
			source.connect(context.destination);
			source.onended = () => {
				sources.delete(source);
				if (complete && !sources.size) finish(true);
			};
			const start = Math.max(context.currentTime, next);
			source.start(start);
			sources.add(source);
			next = start + buffer.duration;
			clearTimeout(timeout);
			timeout = setTimeout(cancel, 20000 + (next - context.currentTime) * 1000);
		} catch {
			cancel();
		}
	}

	/** @param {boolean} ok */
	function end(ok) {
		complete = true;
		if (!ok || !next) cancel();
		else if (!sources.size) finish(true);
	}

	if (signal.aborted) cancel();
	else signal.addEventListener('abort', cancel, { once: true });
	return { done, push, end };
}
