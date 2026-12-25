import assert from 'node:assert/strict';
import { test } from 'node:test';
import { playKokoro } from '../src/routes/generate-program/kokoro.js';

function player() {
	const nodes = [];
	const controller = new AbortController();
	const context = {
		currentTime: 3,
		createBuffer(channels, size, rate) {
			assert.equal(channels, 1);
			assert.equal(rate, 24000);
			const samples = new Float32Array(size);
			return { duration: size / rate, getChannelData: () => samples };
		},
		createBufferSource() {
			const source = {
				connect() {},
				start(time) { this.time = time; },
				stop() { this.stopped = true; }
			};
			nodes.push(source);
			return source;
		}
	};
	return { nodes, controller, ...playKokoro(context, 24000, controller.signal) };
}

test('agenda PCM mono sem sobreposição e só libera o microfone ao terminar de tocar', async () => {
	const { push, end, nodes, done } = player();
	const pcm = new Int16Array(12000);
	pcm.set([-32768, 0, 16384]);
	push(pcm.buffer);
	push(pcm.buffer);
	end(true);
	assert.deepEqual(Array.from(nodes[0].buffer.getChannelData(0).slice(0, 3)), [-1, 0, 0.5]);
	assert.deepEqual(nodes.map((node) => node.time), [3, 3.5]);
	nodes[0].onended();
	assert.equal(await Promise.race([done, 'tocando']), 'tocando');
	nodes[1].onended();
	assert.equal(await done, true);
});

test('uma pausa entre trechos não encerra a reprodução antes do fim do envio', async () => {
	const { push, end, nodes, done } = player();
	push(new ArrayBuffer(48));
	nodes[0].onended();
	assert.equal(await Promise.race([done, 'aguardando']), 'aguardando');
	end(true);
	assert.equal(await done, true);
});

test('interrompe o áudio atual e os trechos seguintes ao digitar ou desligar', async () => {
	const { push, end, nodes, controller, done } = player();
	push(new ArrayBuffer(48));
	push(new ArrayBuffer(48));
	controller.abort();
	push(new ArrayBuffer(48));
	end(true);
	assert.equal(await done, false);
	assert.equal(nodes.length, 2);
	assert.ok(nodes.every((node) => node.stopped));
});

test('falha de síntese e áudio vazio permitem usar a voz local do navegador', async () => {
	for (const ok of [false, true]) {
		const { end, done } = player();
		end(ok);
		assert.equal(await done, false);
	}
});
