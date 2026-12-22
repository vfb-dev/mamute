<script>
	import { onMount } from 'svelte';
	import { Dumbbell, Utensils } from '@lucide/svelte';
	import { primaryButtonStyles } from '#lib/primary-button.js';

	/**
	 * @typedef {{ name: string, description?: string, sets?: number, reps?: number, duration?: string, exercises?: string[] }} Routine
	 * @typedef {{ name: string, workout_plan: {exercises: {day: string, routines: Routine[]}[]}, diet_plan: {meals: {name: string, foods: string[]}[]} }} Plan
	 */
	/** @type {Plan | null} */
	let plan = $state(null);
	let loading = $state(true);
	let error = $state('');

	onMount(() => {
		const controller = new AbortController();
		async function loadPlan() {
			try {
				const response = await fetch('/api/voice/plan', { cache: 'no-store', signal: controller.signal });
				if (!response.ok) {
					error = (await response.json()).detail || 'Não foi possível carregar seu programa.';
					return;
				}
				plan = await response.json();
			} catch {
				error = 'Não foi possível carregar seu programa. Tente novamente em instantes.';
			} finally {
				loading = false;
			}
		}
		void loadPlan();
		return () => controller.abort();
	});
</script>

<svelte:head>
	<title>Meu programa | Mamute</title>
</svelte:head>

<main class="mx-auto w-full max-w-4xl space-y-7 py-6 text-[#14291c]">
	<header class="flex flex-wrap items-center justify-between gap-4">
		<div>
			<p class="mb-2 text-sm font-semibold text-green-800">Meu perfil</p>
			<h1 class="text-3xl font-bold tracking-tight">{plan?.name ?? 'Meu programa'}</h1>
		</div>
		<a class={['rounded-full px-6 py-3 text-sm', primaryButtonStyles]} href="/generate-program">
			{plan ? 'Criar novo programa' : 'Criar programa'}
		</a>
	</header>
	{#if loading}
		<p role="status">Carregando seu programa…</p>
	{:else if error}
		<p role="alert" class="text-red-800">{error}</p>
	{:else if plan}
		<div class="grid items-start gap-5 md:grid-cols-2">
			<section class="rounded-xl border border-green-900/15 bg-white p-5 shadow-xs sm:p-6">
				<h2 class="mb-5 flex items-center gap-2 text-lg font-bold"><Dumbbell size={20} /> Treino semanal</h2>
				{#each plan.workout_plan.exercises as day, i}
					<details open={i === 0} class="border-t border-green-900/10 py-3">
						<summary class="cursor-pointer font-semibold text-green-800">{day.day}</summary>
						<ul class="mt-3 space-y-3 text-sm leading-relaxed">
							{#each day.routines as routine}
								<li>
									<strong>{routine.name}</strong>
									{#if routine.sets && routine.reps} · {routine.sets} × {routine.reps}{/if}
									{#if routine.duration} · {routine.duration}{/if}
									<p class="text-[#43574a]">{routine.description ?? routine.exercises?.join(', ') ?? ''}</p>
								</li>
							{/each}
						</ul>
					</details>
				{/each}
			</section>
			<section class="rounded-xl border border-green-900/15 bg-white p-5 shadow-xs sm:p-6">
				<h2 class="mb-5 flex items-center gap-2 text-lg font-bold"><Utensils size={20} /> Sugestões de refeições</h2>
				{#each plan.diet_plan.meals as meal}
					<div class="border-t border-green-900/10 py-3">
						<h3 class="font-semibold text-green-800">{meal.name}</h3>
						<p class="mt-1 text-sm leading-relaxed text-[#43574a]">{meal.foods.join(', ')}</p>
					</div>
				{/each}
			</section>
		</div>
		<p class="text-sm text-[#43574a]">
			Este programa foi gerado por IA. Confira as sugestões com um profissional de educação física e um nutricionista antes de começar.
		</p>
	{:else}
		<p>Você ainda não tem um programa. Converse com o Mamute para criar o primeiro.</p>
	{/if}
</main>
