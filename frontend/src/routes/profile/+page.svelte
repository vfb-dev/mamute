<script>
	import { onMount } from 'svelte';
	import { CalendarDays, Dumbbell, Utensils } from '@lucide/svelte';
	import { primaryButtonStyles } from '#lib/primary-button.js';

	/**
	 * @typedef {{ name: string, description?: string, sets?: number, reps?: number, duration?: string, exercises?: string[] }} Routine
	 * @typedef {{ id: number, name: string, created_at: string }} PlanSummary
	 * @typedef {PlanSummary & { workout_plan: {exercises: {day: string, routines: Routine[]}[]}, diet_plan: {meals: {name: string, foods: string[]}[]} }} Plan
	 */
	const savedDate = new Intl.DateTimeFormat('pt-BR', { dateStyle: 'short', timeStyle: 'short' });
	/** @type {PlanSummary[]} */
	let plans = $state([]);
	/** @type {Plan | null} */
	let plan = $state(null);
	let selectedId = $state(0);
	let loading = $state(true);
	let error = $state('');
	/** @type {AbortController | undefined} */
	let request;

	async function loadPlan(id = 0) {
		request?.abort();
		request = new AbortController();
		const { signal } = request;
		selectedId = id;
		loading = true;
		error = '';
		try {
			const url = id ? `/api/voice/plan?plan_id=${id}` : '/api/voice/plans';
			const response = await fetch(url, { cache: 'no-store', signal });
			const data = await response.json();
			if (signal.aborted) return;
			if (!response.ok) {
				error = typeof data?.detail === 'string' ? data.detail : 'Não foi possível carregar seu programa.';
				return;
			}
			if (id) {
				plan = data;
			} else {
				plans = data.plans;
				plan = data.current;
				selectedId = plan?.id ?? 0;
			}
		} catch {
			if (!signal.aborted) error = 'Não foi possível carregar seu programa. Tente novamente em instantes.';
		} finally {
			if (!signal.aborted) loading = false;
		}
	}

	onMount(() => {
		void loadPlan();
		return () => request?.abort();
	});
</script>

<svelte:head>
	<title>Meus programas | Mamute IA</title>
</svelte:head>

{#snippet savedAt(/** @type {PlanSummary} */ item, /** @type {boolean} */ current)}
	<span class="flex flex-wrap items-center justify-between gap-2 text-xs font-medium text-green-900">
		<time datetime={item.created_at} class="flex items-center gap-1.5">
			<CalendarDays size={15} aria-hidden="true" />
			{savedDate.format(new Date(item.created_at))}
		</time>
		{#if current}
			<span class="rounded-full bg-green-800 px-2 py-0.5 text-[0.6875rem] font-semibold text-white">Atual</span>
		{/if}
	</span>
{/snippet}

<main class="mx-auto w-full max-w-4xl space-y-7 py-6 text-[#14291c]">
	<header class="flex flex-wrap items-center justify-between gap-4">
		<div>
			<p class="mb-2 text-sm font-semibold text-green-800">Meu perfil</p>
			<h1 class="flex items-center gap-3 text-2xl font-bold tracking-tight sm:text-3xl">
				Programas salvos
				{#if plans.length}
					<span class="rounded-full bg-green-100 px-2.5 py-1 text-sm text-green-900">{plans.length}</span>
				{/if}
			</h1>
		</div>
		<a class={['rounded-full px-6 py-3 text-sm', primaryButtonStyles]} href="/generate-program">
			{plans.length ? 'Criar novo programa' : 'Criar programa'}
		</a>
	</header>
	{#if plans.length > 1}
		<ul aria-label="Programas por data de criação"
			class={['-mx-1 grid max-h-72 gap-3 overflow-y-auto p-1 sm:grid-cols-2', plans.length > 2 && 'lg:grid-cols-3']}>
			{#each plans as item, i (item.id)}
				<li class="min-w-0">
					<button type="button" aria-pressed={selectedId === item.id}
						onclick={() => { if (selectedId !== item.id || error) void loadPlan(item.id); }}
						class="h-full w-full cursor-pointer rounded-xl border border-green-900/15 bg-white px-4 py-3 text-left shadow-xs
							hover:border-green-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring
							aria-pressed:border-green-800 aria-pressed:bg-accent aria-pressed:ring-1 aria-pressed:ring-green-800">
						{@render savedAt(item, i === 0)}
						<span class="mt-2 block truncate text-sm font-semibold" title={item.name}>{item.name}</span>
					</button>
				</li>
			{/each}
		</ul>
	{/if}
	{#if loading}
		<p role="status">Carregando seu programa…</p>
	{:else if error}
		<div role="alert">
			<p class="text-red-800">{error}</p>
			<button type="button" class="mt-2 cursor-pointer font-semibold text-green-800 underline underline-offset-4"
				onclick={() => loadPlan(selectedId)}>Tentar novamente</button>
		</div>
	{:else if plan}
		<div aria-live="polite" class="mb-4 flex flex-wrap items-center justify-between gap-2">
			<h2 class="text-xl font-bold tracking-tight wrap-anywhere sm:text-2xl">{plan.name}</h2>
			{@render savedAt(plan, plans.length === 1)}
		</div>
		<div class="grid items-start gap-5 md:grid-cols-2">
			<section class="rounded-xl border border-green-900/15 bg-white p-5 shadow-xs sm:p-6">
				<h3 class="mb-5 flex items-center gap-2 text-lg font-bold"><Dumbbell size={20} /> Treino semanal</h3>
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
				<h3 class="mb-5 flex items-center gap-2 text-lg font-bold"><Utensils size={20} /> Sugestões de refeições</h3>
				{#each plan.diet_plan.meals as meal}
					<div class="border-t border-green-900/10 py-3">
						<h4 class="font-semibold text-green-800">{meal.name}</h4>
						<p class="mt-1 text-sm leading-relaxed text-[#43574a]">{meal.foods.join(', ')}</p>
					</div>
				{/each}
			</section>
		</div>
		<p class="text-sm text-[#43574a]">
			Este programa foi gerado por IA. Confira as sugestões com um profissional de educação física e um nutricionista antes de começar.
		</p>
	{:else}
		<p>Você ainda não tem um programa. Converse com o Mamute IA para criar o primeiro.</p>
	{/if}
</main>
