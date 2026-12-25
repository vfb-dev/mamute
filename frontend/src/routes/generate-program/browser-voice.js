/** @typedef {{
 *   lang: string, continuous: boolean, interimResults: boolean,
 *   start(): void, abort(): void,
 *   onspeechstart: () => void,
 *   onresult: (event: SpeechRecognitionEvent) => void,
 *   onerror: (event: SpeechRecognitionErrorEvent) => void,
 *   onend: () => void
 * }} Recognition */

/** @typedef {new () => Recognition} RecognitionConstructor */

export function recognitionAPI() {
	const browser = /** @type {Window & {
	 *   SpeechRecognition?: RecognitionConstructor, webkitSpeechRecognition?: RecognitionConstructor
	 * }} */ (window);
	return window.isSecureContext && (browser.SpeechRecognition ?? browser.webkitSpeechRecognition);
}

export function canSpeak() {
	return Boolean(window.speechSynthesis && window.SpeechSynthesisUtterance);
}

/**
 * Lê uma pergunta por partes para que as vozes que limitam o tamanho da fala
 * também consigam terminar o resumo. Cancela a leitura ao sair ou responder.
 * @param {string} text
 * @param {AbortSignal} signal
 */
export async function speak(text, signal) {
	if (!canSpeak() || signal.aborted) return false;
	const synth = window.speechSynthesis;
	const voice = synth.getVoices().find((v) => v.localService && v.lang.toLowerCase() === 'pt-br');
	const chunks = text.match(/.{1,150}(?:\s+|$)|.{1,150}/gu) ?? [];
	for (const chunk of chunks) {
		if (signal.aborted) return false;
		const utterance = new window.SpeechSynthesisUtterance(chunk.trim());
		utterance.lang = 'pt-BR';
		if (voice) utterance.voice = voice;
		const finished = await new Promise((resolve) => {
			const timeout = setTimeout(cancel, 30000);
			function cancel() {
				finish(false);
				synth.cancel();
			}
			/** @param {boolean} ok */
			function finish(ok) {
				clearTimeout(timeout);
				signal.removeEventListener('abort', cancel);
				resolve(ok);
			}
			utterance.onend = () => finish(true);
			utterance.onerror = () => finish(false);
			signal.addEventListener('abort', cancel, { once: true });
			try {
				synth.speak(utterance);
			} catch {
				finish(false);
			}
		});
		if (!finished) return false;
	}
	return true;
}

/**
 * Uma sessão de reconhecimento por resposta. Apenas o texto final é enviado à Ayla.
 * @param {AbortSignal} signal
 * @param {() => void} onSpeech
 * @returns {Promise<string>}
 */
export function listen(signal, onSpeech) {
	return new Promise((resolve, reject) => {
		const Recognition = recognitionAPI();
		if (!Recognition || signal.aborted) {
			reject(new Error('unavailable'));
			return;
		}
		const mic = new Recognition();
		mic.lang = 'pt-BR';
		mic.continuous = false;
		mic.interimResults = false;
		function cancel() {
			reject(new Error('aborted'));
			mic.abort();
		}
		mic.onspeechstart = () => { if (!signal.aborted) onSpeech(); };
		mic.onresult = ({ results }) => {
			const result = results[0];
			if (!result?.isFinal || signal.aborted) return;
			const text = result[0].transcript.trim();
			if (text) resolve(text);
			else reject(new Error('no-speech'));
		};
		mic.onerror = (event) => reject(new Error(event.error));
		mic.onend = () => {
			signal.removeEventListener('abort', cancel);
			reject(new Error('no-speech'));
		};
		signal.addEventListener('abort', cancel, { once: true });
		try {
			mic.start();
		} catch (error) {
			signal.removeEventListener('abort', cancel);
			reject(error);
		}
	});
}
