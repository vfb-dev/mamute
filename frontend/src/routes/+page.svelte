<script>
	import {
		Activity, ArrowDown, ArrowRight, BicepsFlexed, Dumbbell, Footprints, Gauge, HeartPulse,
		Route, Scale, ShoppingBag, Shuffle, Sparkles, Wind, X, Zap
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
			summary: 'Em cada treino, combine um exercício de pernas com um de empurrar e outro de puxar.',
			week: [
				'Agachamento, supino e remada',
				'Levantamento terra, desenvolvimento e puxada',
				'Avanço, flexão de braços e remada com halteres'
			],
			mealExample: 'Frango grelhado com arroz, feijão e legumes assados.'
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
			summary: 'Combine exercícios de técnica de corrida com tiros curtos e pausas entre as séries.',
			week: [
				'Técnica de corrida e acelerações progressivas',
				'Arrancadas e mudanças de direção entre cones',
				'Tiros curtos com recuperação entre as corridas'
			],
			mealExample: 'Omelete com torradas integrais e uma porção de frutas.'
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
			summary: 'Intercale atividades leves e trechos de ritmo moderado ao longo da semana.',
			week: [
				'Caminhada rápida e trote leve',
				'Pedalada em ritmo constante',
				'Corrida com intervalos de caminhada',
				'Caminhada mais longa em ritmo confortável'
			],
			mealExample: 'Arroz integral com grão-de-bico, abóbora assada e folhas verdes.'
		}
	];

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
	/** @type {HTMLDialogElement | undefined} */
	let programDialog = $state();

	/** @param {(typeof programs)[number]} program */
	async function showProgram(program) {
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
					<span class="pointer-events-none absolute top-0 left-1/2 h-1/5 border-l border-emerald-300/25" aria-hidden="true"></span>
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
			'fixed inset-0 m-auto max-h-[calc(100dvh-2rem)] w-[min(30rem,calc(100%-2rem))] overflow-auto',
			'rounded-xl border border-green-900/15 bg-white p-[clamp(1.125rem,4vw,1.75rem)] text-[#14291c] backdrop:bg-[#12271c75]'
		]}
		bind:this={programDialog}
		aria-labelledby="dialog-title"
	>
		{#if selectedProgram}
			<div class="flex items-start justify-between gap-2">
				<div>
					<p class={eyebrowStyles}>Programa de exemplo</p>
					<h2 id="dialog-title" class={[sectionHeadingStyles, 'mt-1.5']}>Treino de {selectedProgram.name.toLowerCase()}</h2>
				</div>
				<form method="dialog">
					<button
						class={['grid size-11 cursor-pointer place-items-center rounded-md border border-green-900/15 hover:bg-accent', focusStyles]}
						type="submit"
						aria-label="Fechar detalhes do programa"
					>
						<X size={20} aria-hidden="true" />
					</button>
				</form>
			</div>
			<p class="mt-3 leading-relaxed text-[#43574a]">{selectedProgram.summary}</p>
			<h3 class="mt-5 font-bold">Exemplo de semana</h3>
			<ol class="mt-2 divide-y divide-green-900/10">
				{#each selectedProgram.week as session, index (session)}
					<li class="flex gap-3 py-2.5 text-sm leading-relaxed text-[#43574a]">
						<span class="shrink-0 font-semibold text-green-800">Dia {index + 1}</span>
						{session}
					</li>
				{/each}
			</ol>
			<h3 class="mt-4 font-bold">Sugestão de refeição</h3>
			<p class="mt-2 text-[#43574a]">{selectedProgram.mealExample}</p>
			<a class={[primaryActionStyles, 'mt-5']} href={generateUrl} onclick={() => programDialog?.close()}>
				Monte seu programa <ArrowRight size={18} aria-hidden="true" />
			</a>
		{/if}
	</dialog>
</main>
