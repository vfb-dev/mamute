import assert from 'node:assert/strict';
import { afterEach, test } from 'node:test';
import { canSpeak, listen, recognitionAPI, speak } from '../src/routes/generate-program/browser-voice.js';

afterEach(() => { delete globalThis.window; });

test('a leitura usa a voz local em pt-BR e termina o resumo em ordem', async () => {
	const voice = { localService: true, lang: 'pt-BR' };
	const parts = [];
	globalThis.window = {
		SpeechSynthesisUtterance: class { constructor(text) { this.text = text; } },
		speechSynthesis: {
			getVoices: () => [{ localService: false, lang: 'pt-BR' }, voice],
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
	assert.ok(parts.every((part) => part.lang === 'pt-BR' && part.voice === voice));
});

test('encerrar a chamada cancela a fala e não inicia outro trecho', async () => {
	const controller = new AbortController();
	let count = 0;
	let cancelled = 0;
	globalThis.window = {
		SpeechSynthesisUtterance: class {},
		speechSynthesis: {
			getVoices: () => [],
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
