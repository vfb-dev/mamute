<script>
	import {
		Activity, Apple, ArrowDown, ArrowRight, Backpack, BicepsFlexed, CalendarDays, ChevronDown, Clock,
		Coffee, Dumbbell, Footprints, Gauge, HeartPulse, Route, Salad, Scale, ShoppingBag, Shuffle,
		Soup, Sparkles, Timer, Utensils, Wind, X, Zap
	} from '@lucide/svelte';
	import { tick } from 'svelte';
	import { primaryButtonStyles } from '#lib/primary-button.js';
	import primalWorkout from '#lib/assets/primal-workout.webp';

	const programs = [
		{
			name: 'Força',
			icon: Dumbbell,
			description: 'Treine o corpo inteiro com pesos e aumente a carga aos poucos.',
			benefits: [
				{ icon: BicepsFlexed, title: 'Força muscular', detail: 'Levante mais peso sem perder o controle do movimento.' },
				{ icon: Scale, title: 'Estabilidade', detail: 'Mantenha o tronco firme ao agachar ou levantar um peso.' },
				{ icon: ShoppingBag, title: 'Facilidade no dia a dia', detail: 'Carregue sacolas e mova caixas com menos esforço.' }
			],
			equipment: 'Halteres, banco e polia',
			summary: 'Treine em dias alternados. Comece com 5 minutos de caminhada e uma série leve de cada exercício.',
			week: [
				{
					title: 'Agachamento e supino', minutes: 35,
					steps: [
						['Agachamento com halter', '3 × 10 rep.'],
						['Supino com halteres', '3 × 8 rep.'],
						['Remada unilateral', '3 × 10 por lado']
					],
					tip: 'Descanse de 60 a 90 segundos entre as séries.'
				},
				{
					title: 'Terra e puxada', minutes: 40,
					steps: [
						['Levantamento terra com halteres', '3 × 8 rep.'],
						['Desenvolvimento sentado', '3 × 10 rep.'],
						['Puxada na polia alta', '3 × 10 rep.']
					],
					tip: 'Descanse 2 minutos no levantamento terra e 90 segundos nos demais exercícios.'
				},
				{
					title: 'Avanço e flexão', minutes: 35,
					steps: [
						['Avanço alternado', '3 × 8 por perna'],
						['Flexão com as mãos no banco', '3 × 8 rep.'],
						['Remada com halteres', '3 × 10 rep.']
					],
					tip: 'Descanse 90 segundos entre as séries. No avanço, complete os dois lados antes da pausa.'
				}
			],
			menu: {
				breakfast: 'Tapioca com ovos mexidos e uma fatia de mamão.',
				lunch: 'Frango grelhado com arroz, feijão e legumes assados.',
				snack: 'Iogurte natural com banana, aveia e canela.',
				dinner: 'Escondidinho de mandioca com carne moída e salada de rúcula.',
				before: 'Pão integral com pasta de amendoim e rodelas de banana.',
				after: 'Sanduíche de frango desfiado com ricota e cenoura ralada.'
			}
		},
		{
			name: 'Velocidade',
			icon: Zap,
			description: 'Combine tiros curtos, arrancadas e mudanças de direção.',
			benefits: [
				{ icon: Gauge, title: 'Aceleração', detail: 'Ganhe velocidade logo nos primeiros passos da corrida.' },
				{ icon: Shuffle, title: 'Agilidade', detail: 'Mude de direção com rapidez sem perder o equilíbrio.' },
				{ icon: Footprints, title: 'Coordenação', detail: 'Sincronize os braços e as pernas a cada passada.' }
			],
			equipment: 'Cones e espaço plano',
			summary: 'Pratique em dias alternados. Aumente a velocidade aos poucos e caminhe entre as arrancadas.',
			week: [
				{
					title: 'Técnica de corrida', minutes: 25,
					steps: [
						['Caminhada e trote leve', '5 min'],
						['Marcha com elevação dos joelhos', '5 min'],
						['Aceleração progressiva', '5 × 20 s'],
						['Caminhada final', '5 min']
					],
					tip: 'Caminhe por 1 min e 40 s após cada aceleração, incluindo a última.'
				},
				{
					title: 'Agilidade entre cones', minutes: 25,
					steps: [
						['Trote leve', '5 min'],
						['Zigue-zague entre cones', '4 × 15 s'],
						['Arrancada em linha reta', '6 × 15 s'],
						['Caminhada final', '5 min']
					],
					tip: 'Caminhe por 1 min e 15 s após cada repetição, inclusive ao trocar de exercício.'
				},
				{
					title: 'Tiros curtos', minutes: 25,
					steps: [
						['Trote com aceleração gradual', '8 min'],
						['Corrida rápida em linha reta', '6 × 20 s'],
						['Caminhada final', '5 min']
					],
					tip: 'Depois de cada tiro, caminhe por 1 min e 40 s antes de acelerar novamente.'
				}
			],
			menu: {
				breakfast: 'Omelete com torradas integrais e uma porção de frutas.',
				lunch: 'Tilápia grelhada com purê de batata, brócolis e cenoura.',
				snack: 'Cuscuz de milho com queijo minas e orégano.',
				dinner: 'Macarrão ao molho de tomate com frango em tiras e abobrinha.',
				before: 'Banana amassada com um fio de mel.',
				after: 'Vitamina de morango com leite e aveia.'
			}
		},
		{
			name: 'Resistência',
			icon: HeartPulse,
			description: 'Alterne caminhada, corrida e bicicleta em diferentes ritmos.',
			benefits: [
				{ icon: Wind, title: 'Mais fôlego', detail: 'Suba escadas e ladeiras com menos pausas para respirar.' },
				{ icon: Activity, title: 'Ritmo constante', detail: 'Mantenha o mesmo passo do início ao fim do treino.' },
				{ icon: Route, title: 'Maior distância', detail: 'Complete percursos mais longos a pé ou de bicicleta.' }
			],
			equipment: 'Tênis e bicicleta',
			summary: 'Alterne caminhada, corrida e bicicleta. Nos trechos leves, mantenha um ritmo que permita conversar.',
			week: [
				{
					title: 'Caminhada e trote', minutes: 25,
					steps: [
						['Caminhada leve', '5 min'],
						['2 min de caminhada rápida + 1 min de trote', '5 voltas'],
						['Caminhada final', '5 min']
					],
					tip: 'Cada volta dura 3 minutos. Use a caminhada para recuperar o fôlego antes do próximo trote.'
				},
				{
					title: 'Pedalada contínua', minutes: 35,
					steps: [
						['Pedalada leve', '5 min'],
						['Pedalada em ritmo constante', '25 min'],
						['Pedalada com pouca resistência', '5 min']
					],
					tip: 'Nos 25 minutos centrais, ajuste a marcha para manter a cadência nas subidas.'
				},
				{
					title: 'Corrida intervalada', minutes: 30,
					steps: [
						['Caminhada leve', '5 min'],
						['3 min de corrida moderada + 1 min de caminhada', '5 voltas'],
						['Caminhada final', '5 min']
					],
					tip: 'Cada volta dura 4 minutos. Procure manter o mesmo ritmo de corrida nas 5 voltas.'
				},
				{
					title: 'Caminhada longa', minutes: 40,
					steps: [
						['Caminhada leve', '5 min'],
						['Caminhada em ritmo confortável', '30 min'],
						['Redução gradual do ritmo', '5 min']
					],
					tip: 'Em um trajeto de ida e volta, faça o retorno aos 20 minutos.'
				}
			],
			menu: {
				breakfast: 'Mingau de aveia com leite, maçã e canela.',
				lunch: 'Arroz integral com grão-de-bico, abóbora assada e folhas verdes.',
				snack: 'Pão sírio com homus, pepino e tomate.',
				dinner: 'Sopa de lentilha com batata e cenoura, acompanhada de pão integral.',
				before: 'Torrada com geleia de frutas e uma banana.',
				after: 'Iogurte natural com manga, granola e castanhas.'
			}
		}
	];

	const programViews = [
		{ id: 'workout', label: 'Treino', icon: Activity },
		{ id: 'meals', label: 'Alimentação', icon: Utensils }
	];
	const mealTimes = /** @type {const} */ ([
		{ key: 'breakfast', label: 'Café da manhã', icon: Coffee },
		{ key: 'lunch', label: 'Almoço', icon: Salad },
		{ key: 'snack', label: 'Lanche da tarde', icon: Apple },
		{ key: 'dinner', label: 'Jantar', icon: Soup }
	]);

	const programMetrics = [
		{ value: '500+', label: 'Programas' },
		{ value: '100%', label: 'Personalizados' },
		{ value: '150+', label: 'Usuários ativos' }
	];

	const generateUrl = '/generate-program';

	// Classes Tailwind compartilhadas pelos botões e títulos da página inicial.
	const focusStyles = 'focus-visible:outline-2 focus-visible:outline-offset-[3px] focus-visible:outline-ring';
	const actionStyles = [
		'inline-flex items-center rounded-md whitespace-nowrap',
		'motion-safe:transition-colors',
		focusStyles,
		primaryButtonStyles
	];
	const primaryActionStyles = [actionStyles, 'min-h-12 gap-2.5 px-4 py-2.5 text-sm'];
	const headingStyles = 'leading-[1.15] font-[750] tracking-[-0.045em]';
	const sectionHeadingStyles = [headingStyles, 'text-[clamp(1.5rem,3vw,2rem)]'];
	const eyebrowStyles = 'flex items-center gap-2.5 font-mono text-xs leading-snug font-semibold tracking-[0.105em] text-green-800 uppercase';
	const artworkCornerStyles = 'absolute size-[clamp(1.125rem,3.35vw,2.75rem)] border-green-800/40';

	// A janela nativa do navegador gerencia a tecla Escape e o foco do teclado.
	/** @type {(typeof programs)[number] | null} */
	let selectedProgram = $state(null);
	let programView = $state('workout');
	/** @type {HTMLDialogElement | undefined} */
	let programDialog = $state();

	/** @param {(typeof programs)[number]} program */
	async function showProgram(program) {
		programView = 'workout';
		selectedProgram = program;
		await tick();
		programDialog?.showModal();
	}
</script>

<svelte:head>
	<title>Mamute IA | Desperte sua força ancestral com tecnologia avançada de IA</title>
	<meta
		name="description"
		content="Converse com o assistente de IA e receba planos alimentares e rotinas de treino feitos para você."
	/>
</svelte:head>

<!-- A grade faz parte do plano de fundo. Os painéis usam cores sólidas. -->
<main
	class={[
		'w-full flex-1 bg-[#f7fcf8] pb-[clamp(2.75rem,7vw,5.75rem)] text-[#14291c]',
		'bg-[linear-gradient(#37624712_1px,transparent_1px),linear-gradient(90deg,#37624712_1px,transparent_1px)] bg-size-[24px_24px] bg-top'
	]}
>
	<!-- A página inicial usa a mesma largura da barra de navegação. -->
	<div class="mx-auto w-(--app-content-width)">
		<!-- Edite aqui o título principal, a descrição e os links. -->
		<section
			class={[
				'mx-auto grid w-full items-start gap-x-[clamp(0.625rem,1vw,1rem)] gap-y-8 pt-[clamp(2.5rem,4.95vw,4.5rem)] pb-[clamp(3.375rem,7vw,6rem)]',
				'min-[47rem]:grid-cols-[minmax(0,1.35fr)_minmax(0,1fr)]'
			]}
			aria-labelledby="home-title"
		>
			<div class="@container relative pt-8 min-[47rem]:pt-[clamp(2.75rem,5.45vw,4.75rem)]">
				<!-- A linha no canto superior esquerdo emoldura o título. -->
				<span
					class="pointer-events-none absolute top-0 left-0 h-[clamp(1.5rem,4.9vw,3.5rem)] w-[clamp(3.5rem,8.6vw,7.5rem)] border-t border-l border-green-800/40"
					aria-hidden="true"
				></span>
				<h1 id="home-title" class="text-[clamp(1.625rem,9cqi,3.5rem)] leading-[1.06] font-extrabold tracking-[-0.065em]">
					<span class="block">Desperte sua</span>
					<span class="block text-green-800">força ancestral</span>
					<span class="block">com tecnologia</span>
					<span class="block">avançada de <span class="text-green-800">IA</span></span>
				</h1>
				<div class="mt-[clamp(1rem,1.8vw,1.625rem)] border-t border-green-800/30 pt-[clamp(0.875rem,1.65vw,1.5rem)]">
					<p class="max-w-[44ch] text-[clamp(0.875rem,1.25vw,1rem)] leading-relaxed text-balance text-[#43574a]">
						Converse com o assistente de IA e receba planos alimentares e rotinas de treino feitos para você.
					</p>
				</div>

				<!-- Os números abaixo são exemplos da referência visual. -->
				<div class="mt-[clamp(1.25rem,2.4vw,2.25rem)]">
					<dl class="flex divide-x divide-green-900/15 font-mono">
						{#each programMetrics as { value, label } (label)}
							<div class="flex flex-col-reverse justify-end gap-0.5 px-[clamp(0.5rem,2vw,1.25rem)] first:pl-0 last:pr-0">
								<dt class="text-[0.625rem] tracking-wide text-[#43574a] uppercase">{label}</dt>
								<dd class="text-[clamp(1rem,1.5vw,1.25rem)] font-semibold text-green-800">{value}</dd>
							</div>
						{/each}
					</dl>
				</div>

				<div class="mt-[clamp(1.5rem,2.5vw,2.5rem)] flex flex-wrap items-center gap-x-5.5 gap-y-2.5">
					<a class={primaryActionStyles} href={generateUrl}>
						Monte seu programa <ArrowRight size={18} aria-hidden="true" />
					</a>
					<a
						class={['inline-flex min-h-11 items-center gap-2.5 rounded-md text-sm font-[650] text-[#43574a] hover:text-green-800', focusStyles]}
						href="#programs"
					>
						Explorar programas <ArrowDown size={16} aria-hidden="true" />
					</a>
				</div>
			</div>

			<!-- As linhas nos cantos emolduram a ilustração. -->
			<div
				class={[
					'relative mx-auto w-full max-w-120 px-[clamp(1.125rem,3.45vw,3rem)] pt-[clamp(0.5rem,0.9vw,0.875rem)] pb-[clamp(0.75rem,1.7vw,1.5rem)]',
					'min-[47rem]:mt-[clamp(0.625rem,1.32vw,1.25rem)] min-[47rem]:max-w-none'
				]}
			>
				<div class="pointer-events-none absolute inset-0" aria-hidden="true">
					<span class={[artworkCornerStyles, 'top-0 left-0 border-t border-l']}></span>
					<span class={[artworkCornerStyles, 'top-0 right-0 border-t border-r']}></span>
					<span class={[artworkCornerStyles, 'bottom-0 left-0 border-b border-l']}></span>
					<span class={[artworkCornerStyles, 'right-0 bottom-0 border-r border-b']}></span>
				</div>
				<figure class="relative aspect-17/25 w-full overflow-hidden rounded-lg border border-green-900/20 bg-[#0c2118]">
					<img
						class="absolute inset-0 size-full object-cover object-[center_30%]"
						src={primalWorkout}
						alt="Desenho a lápis de uma mulher levantando um halter de pedra"
						width="1122"
						height="1402"
						fetchpriority="high"
					/>
				</figure>
			</div>
		</section>

		<section id="programs" class="mx-auto max-w-md scroll-mt-18 md:max-w-5xl md:px-6 lg:px-8" aria-labelledby="programs-title">
			<header class="overflow-hidden rounded-xl border border-green-900/15 bg-[#eef8f0]">
				<div class="flex items-center justify-between gap-2 border-b border-green-900/15 px-3 py-1.5 font-mono text-[0.6875rem] font-semibold tracking-wide text-[#43574a] uppercase max-[22rem]:text-[0.625rem]">
					<span class="flex items-center gap-2 text-green-800"><span class="size-1.75 shrink-0 rounded-full bg-green-800"></span> Galeria de programas</span>
					<span>Planos em destaque</span>
				</div>
				<div class="px-3 py-4 text-center sm:px-5 sm:py-5">
					<h2 id="programs-title" class={[headingStyles, 'text-[clamp(1.5rem,2.6vw,1.875rem)]']}>
						Programas gerados <span class="whitespace-nowrap text-green-800">por IA</span>
					</h2>
					<p class="mx-auto mt-2 max-w-[47ch] text-xs leading-relaxed text-[#43574a] sm:text-sm">
						Conheça programas de treino e alimentação pensados para diferentes objetivos, níveis de experiência e rotinas.
					</p>
				</div>
			</header>

			<ul class="mt-8 grid gap-x-3 gap-y-4 md:grid-cols-3 lg:gap-5">
				{#each programs as program (program.name)}
					{@const Icon = program.icon}
					<li
						class={[
							'group relative grid gap-y-5 rounded-xl border border-green-900/15 bg-white p-5 shadow-xs md:row-span-3 md:grid-rows-subgrid lg:p-6',
							'hover:border-green-700/60 hover:shadow-md motion-safe:transition-all motion-safe:hover:-translate-y-0.5'
						]}
					>
						<div>
							<div class="flex items-center gap-3 md:flex-col md:items-start md:gap-5">
								<span class="grid size-12 place-items-center rounded-xl border border-green-800/10 bg-[#ddf8e6] text-green-800 group-hover:bg-primary motion-safe:transition-colors md:size-14">
									<Icon size={28} strokeWidth={1.8} aria-hidden="true" />
								</span>
								<h3 class="text-[1.375rem] leading-tight font-[750] tracking-[-0.035em]">{program.name}</h3>
							</div>
							<p class="mt-2 text-sm leading-relaxed text-[#43574a]">{program.description}</p>
						</div>

						<div class="border-t border-green-900/10 pt-4">
							<h4 class={eyebrowStyles}>Benefícios</h4>
							<ul class="mt-3.5 grid gap-4">
								{#each program.benefits as { icon: BenefitIcon, title, detail } (title)}
									<li class="flex items-start gap-2.5">
										<span class="grid size-8 shrink-0 place-items-center rounded-lg bg-[#eaf7ee] text-green-800">
											<BenefitIcon size={17} aria-hidden="true" />
										</span>
										<div>
											<p class="text-sm leading-snug font-semibold">{title}</p>
											<p class="mt-0.5 text-[0.8125rem] leading-relaxed text-[#43574a]">{detail}</p>
										</div>
									</li>
								{/each}
							</ul>
						</div>

						<button
							type="button"
							class={[
								'flex cursor-pointer items-center justify-between border-t border-green-900/10 pt-4 text-sm font-[650] text-green-800',
								'after:absolute after:inset-0 after:rounded-xl focus-visible:outline-none focus-visible:after:outline-2 focus-visible:after:outline-offset-[3px] focus-visible:after:outline-ring'
							]}
							aria-label={'Ver treino de ' + program.name}
							aria-haspopup="dialog"
							onclick={() => showProgram(program)}
						>
							Ver treino
							<ArrowRight size={18} class="motion-safe:transition-transform motion-safe:group-hover:translate-x-1" aria-hidden="true" />
						</button>
					</li>
				{/each}
			</ul>

			<!-- Este botão leva à mesma página do botão principal. -->
			<div class="mt-[clamp(2rem,3.5vw,2.5rem)] text-center">
				<a class={primaryActionStyles} href={generateUrl}>
					Monte seu programa <Sparkles size={18} aria-hidden="true" />
				</a>
				<p class="mt-2.5 text-sm leading-relaxed text-[#43574a]">Crie um plano de acordo com seus objetivos, sua rotina e os equipamentos disponíveis.</p>
			</div>
		</section>
	</div>

	<!-- A mesma janela de detalhes é usada nos três cartões. -->
	<dialog
		class={[
			'fixed inset-0 m-auto max-h-[calc(100dvh-2rem)] w-[min(36rem,calc(100%-2rem))] overflow-hidden',
			'rounded-2xl border border-green-900/15 bg-white text-[#14291c] shadow-xl backdrop:bg-[#12271c75]'
		]}
		bind:this={programDialog}
		aria-labelledby="dialog-title"
		onclose={() => (selectedProgram = null)}
	>
		{#if selectedProgram}
			{@const ProgramIcon = selectedProgram.icon}
			{@const menu = selectedProgram.menu}
			<div class="flex max-h-[calc(100dvh-2rem-2px)] flex-col">
				<header class="flex shrink-0 items-center gap-3 px-4 py-3 sm:px-6 sm:py-4">
					<span class="hidden size-12 shrink-0 place-items-center rounded-xl bg-[#ddf8e6] text-green-800 min-[26rem]:grid">
						<ProgramIcon size={25} strokeWidth={1.8} aria-hidden="true" />
					</span>
					<div class="flex-1">
						<p class={eyebrowStyles}>Programa de exemplo</p>
						<h2 id="dialog-title" class={[headingStyles, 'mt-1 text-xl sm:text-[1.625rem]']}>
							Treino de {selectedProgram.name.toLowerCase()}
						</h2>
					</div>
					<form method="dialog">
						<button
							class={['grid size-11 cursor-pointer place-items-center rounded-lg border border-green-900/15 hover:bg-accent', focusStyles]}
							type="submit"
							aria-label="Fechar detalhes do programa"
						>
							<X size={20} aria-hidden="true" />
						</button>
					</form>
				</header>

				<div role="group" aria-label="Seções do programa" class="mx-4 grid shrink-0 grid-cols-2 gap-1 rounded-xl bg-[#eef5f0] p-1 sm:mx-6">
					{#each programViews as { id, label, icon: ViewIcon } (id)}
						<button
							type="button"
							class={[
								'flex min-h-10 cursor-pointer items-center justify-center gap-2 rounded-lg text-[0.8125rem] font-semibold text-[#43574a] sm:text-sm',
								'hover:text-green-900 aria-pressed:bg-white aria-pressed:text-green-800 aria-pressed:shadow-sm',
								focusStyles
							]}
							aria-pressed={programView === id}
							onclick={() => (programView = id)}
						>
							<ViewIcon class="hidden min-[23rem]:block" size={16} aria-hidden="true" /> {label}
						</button>
					{/each}
				</div>

				<div hidden={programView !== 'workout'} class="min-h-0 overflow-y-auto overscroll-contain px-4 py-5 sm:px-6">
					<div class="flex flex-wrap gap-x-5 gap-y-2 text-[0.8125rem] font-semibold text-green-800">
						<span class="flex items-center gap-2">
							<CalendarDays size={16} aria-hidden="true" /> {selectedProgram.week.length} dias por semana
						</span>
						<span class="flex items-center gap-2">
							<Backpack size={16} aria-hidden="true" /> {selectedProgram.equipment}
						</span>
					</div>
					<p class="mt-3 text-sm leading-relaxed text-[#43574a]">{selectedProgram.summary}</p>

					<h3 class="mt-5 mb-2.5 font-bold">Exemplo de semana</h3>
					<div class="grid gap-2">
						{#each selectedProgram.week as session, index (session.title)}
							<details name="training-day" open={index === 0}
								class="group rounded-xl border border-green-900/15 open:border-green-800/30">
								<summary class={[
									'flex min-h-12 cursor-pointer list-none items-center gap-2 rounded-xl px-3 py-2.5 text-sm sm:gap-3 sm:px-4',
									'hover:bg-[#f3faf5] group-open:rounded-b-none group-open:bg-[#eef8f0] [&::-webkit-details-marker]:hidden',
									focusStyles
								]}>
									<span class="shrink-0 text-xs font-bold text-green-800">Dia {index + 1}</span>
									<span class="flex-1 font-semibold">{session.title}</span>
									<span class="flex shrink-0 items-center gap-1.5 text-xs whitespace-nowrap text-[#43574a]">
										<Clock size={14} class="hidden sm:block" aria-hidden="true" /> {session.minutes} min
									</span>
									<ChevronDown size={16} class="shrink-0 text-green-800 group-open:rotate-180" aria-hidden="true" />
								</summary>
								<div class="px-3 pb-3 sm:px-4">
									<dl class="divide-y divide-green-900/10 py-1 text-[0.8125rem] leading-relaxed sm:text-sm">
										{#each session.steps as [exercise, dose] (exercise)}
											<div class="flex items-baseline justify-between gap-3 py-1.5">
												<dt>{exercise}</dt>
												<dd class="shrink-0 font-semibold text-green-800 tabular-nums">{dose}</dd>
											</div>
										{/each}
									</dl>
									<p class="flex items-start gap-2 text-[0.8125rem] leading-relaxed text-[#43574a]">
										<Timer size={15} class="mt-0.5 shrink-0 text-green-800" aria-hidden="true" />
										{session.tip}
									</p>
								</div>
							</details>
						{/each}
					</div>
				</div>

				<div hidden={programView !== 'meals'} class="min-h-0 overflow-y-auto overscroll-contain px-4 py-5 sm:px-6">
					<h3 class="mb-1 font-bold">Cardápio de um dia</h3>
					<dl class="divide-y divide-green-900/10 text-sm">
						{#each mealTimes as { key, label, icon: MealIcon } (key)}
							<div class="relative py-3 pl-11">
								<dt class="font-semibold">
									<span class="absolute top-3 left-0 grid size-8 place-items-center rounded-lg bg-[#eaf7ee] text-green-800">
										<MealIcon size={17} aria-hidden="true" />
									</span>
									{label}
								</dt>
								<dd class="mt-0.5 leading-relaxed text-[#43574a]">{menu[key]}</dd>
							</div>
						{/each}
					</dl>
					<h3 class="mt-2 mb-2.5 font-bold">Opções de lanche</h3>
					<dl class="grid gap-2 text-sm sm:grid-cols-2">
						{#each [['Antes do treino', menu.before], ['Depois do treino', menu.after]] as [label, idea] (label)}
							<div class="rounded-xl border border-green-900/10 bg-[#f3faf5] p-3">
								<dt class="font-semibold text-green-800">{label}</dt>
								<dd class="mt-1 leading-relaxed text-[#43574a]">{idea}</dd>
							</div>
						{/each}
					</dl>
				</div>

				<footer class="shrink-0 border-t border-green-900/10 px-4 py-3 sm:px-6 sm:py-4">
					<a class={[primaryActionStyles, 'w-full justify-center']} href={generateUrl} onclick={() => programDialog?.close()}>
						Monte seu programa <ArrowRight size={18} aria-hidden="true" />
					</a>
				</footer>
			</div>
		{/if}
	</dialog>
</main>
