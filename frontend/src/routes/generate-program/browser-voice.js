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

// A Web Speech API não informa gênero. Só use vozes locais conhecidas em pt-BR.
const aylaVoiceName = /^(?:Microsoft )?(?:Maria(?: Desktop)?|Francisca|Luciana)(?: \((?:Natural|Premium|Enhanced|Aprimorada)\))?$/i;

/** @param {SpeechSynthesisVoice} [selected] */
function findAylaVoice(selected) {
	return window.speechSynthesis.getVoices().find((v) =>
		v.localService && /^pt[-_]BR$/i.test(v.lang) &&
		aylaVoiceName.test(v.name?.split(' - ')[0]) &&
		(!selected || (v.voiceURI === selected.voiceURI && v.name === selected.name))
	);
}

/**
 * Alguns navegadores carregam as vozes em etapas. Escolha uma vez por chamada.
 * @param {AbortSignal} signal
 * @returns {Promise<SpeechSynthesisVoice | undefined>}
 */
export async function loadAylaVoice(signal) {
	if (signal.aborted || !canSpeak()) return;
	const synth = window.speechSynthesis;
	const voice = findAylaVoice();
	if (voice || !synth.addEventListener) return voice;

	return new Promise((resolve) => {
		const timeout = setTimeout(finish, 1500);
		function finish() {
			clearTimeout(timeout);
			synth.removeEventListener('voiceschanged', onChange);
			signal.removeEventListener('abort', finish);
			resolve(signal.aborted ? undefined : findAylaVoice());
		}
		function onChange() {
			if (findAylaVoice()) finish();
		}
		synth.addEventListener('voiceschanged', onChange);
		signal.addEventListener('abort', finish, { once: true });
	});
}

/**
 * Lê uma pergunta por partes para que as vozes que limitam o tamanho da fala
 * também consigam terminar o resumo. Cancela a leitura ao sair ou responder.
 * @param {string} text
 * @param {AbortSignal} signal
 * @param {SpeechSynthesisVoice} [selected]
 */
export async function speak(text, signal, selected) {
	if (!canSpeak() || signal.aborted) return false;
	const synth = window.speechSynthesis;
	let voice = selected;
	const chunks = text.match(/.{1,150}(?:\s+|$)|.{1,150}/gu) ?? [];
	for (const chunk of chunks) {
		if (signal.aborted) return false;
		voice = findAylaVoice(voice);
		if (!voice) return false;
		const utterance = new window.SpeechSynthesisUtterance(chunk.trim());
		utterance.lang = 'pt-BR';
		utterance.voice = voice;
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
