import assert from 'node:assert/strict';
import { afterEach, test } from 'node:test';
import { canSpeak, listen, loadAylaVoice, recognitionAPI, speak } from '../src/routes/generate-program/browser-voice.js';

afterEach(() => { delete globalThis.window; });

const maria = { name: 'Microsoft Maria - Portuguese (Brazil)', voiceURI: 'maria', localService: true, lang: 'pt-BR' };
const daniel = { ...maria, name: 'Microsoft Daniel - Portuguese (Brazil)', voiceURI: 'daniel', default: true };

test('Ayla ignora a voz masculina padrão e termina o resumo com a mesma voz feminina local', async () => {
	const parts = [];
	globalThis.window = {
		SpeechSynthesisUtterance: class { constructor(text) { this.text = text; } },
		speechSynthesis: {
			getVoices: () => [daniel, { ...maria, localService: false }, maria],
			speak(utterance) {
				parts.push(utterance);
				queueMicrotask(() => utterance.onend());
			}
		}
	};
	const summary = 'Confira os dados antes de gerar e salvar. '.repeat(9).trim();
	assert.equal(await speak(summary, new AbortController().signal), true);
	assert.ok(parts.length > 1);
	assert.equal(parts.map((part) => part.text).join(' '), summary);
	assert.ok(parts.every((part) => part.lang === 'pt-BR' && part.voice === maria));
});

test('sem voz feminina local em pt-BR, não usa a voz padrão nem envia o texto a uma voz remota', async () => {
	const voices = [
		daniel, { ...maria, name: 'Português do Brasil' }, { ...maria, name: 'Mariano' },
		{ ...maria, lang: 'pt-PT' }, { ...maria, localService: false }
	];
	globalThis.window = {
		SpeechSynthesisUtterance: class {},
		speechSynthesis: { getVoices: () => voices, speak: () => assert.fail('voz não autorizada') }
	};
	const { signal } = new AbortController();
	assert.equal(await loadAylaVoice(signal), undefined);
	assert.equal(await speak('Olá!', signal), false);
	voices.length = 0;
	assert.equal(await speak('Olá!', signal), false);
});

test('aguarda a lista de vozes e mantém a mesma voz durante a chamada', async () => {
	const voices = [daniel];
	const luciana = { ...maria, name: 'Luciana (Premium)', lang: 'pt_BR', voiceURI: 'luciana' };
	const spoken = [];
	const synth = Object.assign(new EventTarget(), {
		getVoices: () => voices,
		speak(utterance) {
			spoken.push(utterance.voice);
			utterance.onend();
		}
	});
	globalThis.window = { SpeechSynthesisUtterance: class {}, speechSynthesis: synth };
	const { signal } = new AbortController();
	const pending = loadAylaVoice(signal);
	synth.dispatchEvent(new Event('voiceschanged'));
	voices.push(luciana);
	synth.dispatchEvent(new Event('voiceschanged'));
	const voice = await pending;
	assert.equal(voice, luciana);
	assert.equal(await speak('Olá!', signal, voice), true);
	voices.unshift(maria);
	assert.equal(await speak('Podemos começar?', signal, voice), true);
	voices.pop();
	assert.equal(await speak('Qual é sua idade?', signal, voice), false);
	assert.deepEqual(spoken, [luciana, luciana]);
});

test('cancelar enquanto as vozes carregam não inicia a fala', async () => {
	const controller = new AbortController();
	const synth = Object.assign(new EventTarget(), { getVoices: () => [] });
	globalThis.window = { SpeechSynthesisUtterance: class {}, speechSynthesis: synth };
	const pending = loadAylaVoice(controller.signal);
	controller.abort();
	assert.equal(await pending, undefined);
});

test('encerrar a chamada cancela a fala e não inicia outro trecho', async () => {
	const controller = new AbortController();
	let count = 0;
	let cancelled = 0;
	globalThis.window = {
		SpeechSynthesisUtterance: class {},
		speechSynthesis: {
			getVoices: () => [maria],
			speak() { count++; },
			cancel() { cancelled++; }
		}
	};
	const pending = speak('Dados do programa. '.repeat(30), controller.signal);
	controller.abort();
	assert.equal(await pending, false);
	assert.equal(count, 1);
	assert.equal(cancelled, 1);
});

test('a transcrição usa somente o resultado final em português', async () => {
	let mic;
	globalThis.window = {
		isSecureContext: true,
		webkitSpeechRecognition: class { start() { mic = this; } }
	};
	let speaking = false;
	const heard = listen(new AbortController().signal, () => { speaking = true; });
	assert.equal(mic.lang, 'pt-BR');
	assert.equal(mic.continuous, false);
	assert.equal(mic.interimResults, false);
	mic.onspeechstart();
	assert.ok(speaking);
	mic.onresult({ results: [{ isFinal: false, 0: { transcript: 'sete' } }] });
	mic.onresult({ results: [{ isFinal: true, 0: { transcript: '  72,5 quilos  ' } }] });
	mic.onend();
	assert.equal(await heard, '72,5 quilos');
});

test('silenciar descarta resultados atrasados, e a recusa do microfone permite usar texto', async () => {
	const controller = new AbortController();
	let mic;
	let cancelled = false;
	globalThis.window = {
		isSecureContext: true,
		SpeechRecognition: class {
			start() { mic = this; }
			abort() { cancelled = true; }
		}
	};
	const heard = listen(controller.signal, () => assert.fail('microfone já silenciado'));
	controller.abort();
	mic.onspeechstart();
	mic.onresult({ results: [{ isFinal: true, 0: { transcript: 'Sim' } }] });
	assert.ok(cancelled);
	await assert.rejects(heard, /aborted/);
	const denied = listen(new AbortController().signal, () => {});
	mic.onerror({ error: 'not-allowed' });
	mic.onend();
	await assert.rejects(denied, /not-allowed/);
});

test('ausência de voz ou conexão insegura não inicia captura', async () => {
	globalThis.window = { isSecureContext: false, SpeechRecognition: class {} };
	assert.equal(canSpeak(), false);
	assert.ok(!recognitionAPI());
	const { signal } = new AbortController();
	assert.equal(await speak('Olá', signal), false);
	await assert.rejects(listen(signal, () => {}), /unavailable/);
});
