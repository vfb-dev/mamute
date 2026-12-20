<script>
	import {
		Activity,
		ArrowDown,
		ArrowRight,
		CalendarDays,
		Dumbbell,
		Sparkles,
		Utensils,
		X
	} from '@lucide/svelte';
	import { tick } from 'svelte';
	import { primaryButtonStyles } from '#lib/primary-button.js';
	import mamuteHero from '#lib/assets/mamute-hero.jpg';

	// Fotos de pessoas praticando exercícios, disponíveis gratuitamente no Pexels.
	// Fotos de Sarah e Elena por Gustavo Fring: https://www.pexels.com/photo/6496088/ e https://www.pexels.com/photo/4970978/
	// Foto de Michael por Tima Miroshnichenko: https://www.pexels.com/photo/5327506/
	import sarahPortrait from '#lib/assets/gallery/sarah.jpg';
	import michaelPortrait from '#lib/assets/gallery/michael.jpg';
	import elenaPortrait from '#lib/assets/gallery/elena.jpg';

	// Edite estes perfis fictícios para atualizar os cartões e as janelas de detalhes.
	const programs = [
		{
			id: 'build-a-base',
			name: 'Sarah',
			portrait: sarahPortrait,
			age: 34,
			days: 4,
			level: 'Iniciante',
			goal: 'Emagrecimento',
			training: 'Programa de emagrecimento para iniciantes',
			equipment: 'Academia em casa',
			nutrition: 'Plano alimentar equilibrado sem lactose',
			nutritionDetail: 'Refeições simples para a semana',
			mealExample: 'Experimente iogurte sem lactose com aveia e frutas vermelhas ou uma tigela de arroz integral com grão-de-bico e legumes.',
			focus: 'Movimentos de baixo impacto em ritmo constante',
			summary: 'Crie uma rotina com treinos curtos para o corpo todo, cardio de baixo impacto e tempo para recuperação.',
			week: [
				'Dia 1 · Treino de força para o corpo todo',
				'Dia 2 · Cardio de baixo impacto',
				'Dia 3 · Treino de força para o corpo todo',
				'Dia 4 · Caminhada e mobilidade'
			]
		},
		{
			id: 'build-muscle',
			name: 'Michael',
			portrait: michaelPortrait,
			age: 28,
			days: 5,
			level: 'Intermediário',
			goal: 'Ganho de massa',
			training: 'Treino com foco em hipertrofia',
			equipment: 'Academia equipada',
			nutrition: 'Plano alimentar para hipertrofia',
			nutritionDetail: 'Ideias de refeições ricas em proteína',
			mealExample: 'Exemplos de refeições incluem ovos com torradas no café da manhã ou frango com arroz e legumes no jantar.',
			focus: 'Progressão gradual ao longo da semana',
			summary: 'Siga uma divisão de treino de cinco dias na academia, com foco em cada grupo muscular e um dia dedicado aos braços e ao core.',
			week: [
				'Dia 1 · Exercícios de empurrar para membros superiores',
				'Dia 2 · Treino de força para membros inferiores',
				'Dia 3 · Braços e core',
				'Dia 4 · Exercícios de puxar para membros superiores',
				'Dia 5 · Exercícios complementares para membros inferiores'
			]
		},
		{
			id: 'move-better',
			name: 'Elena',
			portrait: elenaPortrait,
			age: 45,
			days: 3,
			level: 'Intermediário',
			goal: 'Condicionamento',
			training: 'Programa de treino funcional',
			equipment: 'Apenas com o peso do corpo',
			nutrition: 'Alimentação vegetariana equilibrada',
			nutritionDetail: 'Proteínas de origem vegetal',
			mealExample: 'Exemplos de refeições incluem sopa de lentilha com pão integral ou tofu salteado com legumes.',
			focus: 'Equilíbrio, mobilidade e coordenação',
			summary: 'Pratique movimentos do dia a dia, como dar passos, alcançar objetos, agachar e se equilibrar.',
			week: [
				'Dia 1 · Equilíbrio e core',
				'Dia 2 · Movimentos para o corpo todo',
				'Dia 3 · Mobilidade e coordenação'
			]
		}
	];

	const galleryMetrics = [
		{ value: '500+', label: 'Programas' },
		{ value: '3 min', label: 'Tempo de criação' },
		{ value: '100%', label: 'Personalizados' }
	];

	const generateUrl = '/generate-program';

	// Classes Tailwind compartilhadas pelos botões, títulos e ícones de treino da página inicial.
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
	const statusDotStyles = 'size-1.75 shrink-0 rounded-full bg-green-800';
	const artworkCornerStyles = 'absolute size-[clamp(1.125rem,3.35vw,2.75rem)] border-green-800/40';
	const featureIconStyles = 'grid size-8 shrink-0 place-items-center rounded-md border border-green-900/15 bg-[#eaf7ee] text-green-800';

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
	<title>Mamute | Transforme seu corpo</title>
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
			<div class="relative pt-8 min-[47rem]:pt-[clamp(2.75rem,5.45vw,4.75rem)]">
				<!-- A linha no canto superior esquerdo emoldura o título. -->
				<span
					class="pointer-events-none absolute top-0 left-0 h-[clamp(1.5rem,4.9vw,3.5rem)] w-[clamp(3.5rem,8.6vw,7.5rem)] border-t border-l border-green-800/40"
					aria-hidden="true"
				></span>
				<h1
					id="home-title"
					class={[
						'text-[clamp(2.25rem,10vw,4rem)] leading-[1.06] font-extrabold tracking-[-0.065em]',
						'min-[47rem]:text-[clamp(2.375rem,3.75vw,4.125rem)]'
					]}
				>
					<span class="block">Transforme</span>
					<span class="block text-green-800">seu corpo</span>
					<span class="block">com tecnologia</span>
					<span class="block">avançada de <span class="text-green-800">IA</span></span>
				</h1>
				<div class="mt-[clamp(1rem,1.8vw,1.625rem)] border-t border-green-800/30 pt-[clamp(0.875rem,1.65vw,1.5rem)]">
					<p class="max-w-[44ch] text-[clamp(0.875rem,1.25vw,1rem)] leading-relaxed text-[#43574a]">
						Converse com o assistente de IA e receba planos alimentares e rotinas de treino feitos para você.
					</p>
				</div>

				<!-- Os números abaixo são exemplos da referência visual. -->
				<div class="mt-[clamp(1.25rem,2.4vw,2.25rem)]">
					<p id="example-metrics-title" class="font-mono text-[0.6875rem] font-semibold tracking-wider text-[#43574a] uppercase">Dados ilustrativos</p>
					<dl class="mt-2 grid max-w-70 grid-cols-3 font-mono" aria-labelledby="example-metrics-title">
						<div class="flex flex-col-reverse gap-0.5">
							<dt class="text-[0.625rem] tracking-wide text-[#43574a]">USUÁRIOS ATIVOS</dt>
							<dd class="text-[clamp(1rem,1.5vw,1.25rem)] font-semibold text-green-800">500+</dd>
						</div>
						<div class="flex flex-col-reverse gap-0.5 border-l border-green-900/15 pl-2 sm:pl-4">
							<dt class="text-[0.625rem] tracking-wide text-[#43574a]">GERAÇÃO</dt>
							<dd class="text-[clamp(1rem,1.5vw,1.25rem)] font-semibold text-green-800">3 min</dd>
						</div>
						<div class="flex flex-col-reverse gap-0.5 border-l border-green-900/15 pl-2 sm:pl-4">
							<dt class="text-[0.625rem] tracking-wide text-[#43574a]">PERSONALIZADO</dt>
							<dd class="text-[clamp(1rem,1.5vw,1.25rem)] font-semibold text-green-800">100%</dd>
						</div>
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

			<!-- As linhas nos cantos emolduram o retrato do mamute. -->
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
						src={mamuteHero}
						alt="Mamute com armadura iluminado por uma luz verde"
						width="1000"
						height="1250"
						fetchpriority="high"
					/>
					<span class="pointer-events-none absolute top-0 left-1/2 h-1/5 border-l border-emerald-300/25" aria-hidden="true"></span>
					<figcaption
						class={[
							'absolute inset-x-2.5 bottom-2.5',
							'rounded-lg border border-green-900/15 bg-[#f8fff9] px-2.5 py-2 font-mono text-[0.6875rem] leading-snug text-[#43574a]'
						]}
					>
						<p class="text-[0.625rem] font-semibold tracking-wider uppercase">Exemplo de treino</p>
						<div class="mt-1 flex flex-wrap items-center justify-between gap-x-2 gap-y-1">
							<p class={eyebrowStyles}><span class={statusDotStyles}></span> SISTEMA ATIVO</p>
							<span>ID:78412.93</span>
						</div>
						<p class="mt-2 border-t border-green-900/15 pt-2 font-semibold text-[#14291c]">
							<span class="text-green-800" aria-hidden="true">/</span> ANÁLISE DO TREINO CONCLUÍDA
						</p>
						<ol class="mt-1 grid gap-0.5">
							<li class="flex gap-1.5"><span class="font-semibold text-green-800" aria-hidden="true">01</span> 30 min de treino de força (membros superiores)</li>
							<li class="flex gap-1.5"><span class="font-semibold text-green-800" aria-hidden="true">02</span> 20 min de cardio (intensidade moderada)</li>
							<li class="flex gap-1.5"><span class="font-semibold text-green-800" aria-hidden="true">03</span> 10 min de flexibilidade (recuperação)</li>
						</ol>
					</figcaption>
				</figure>
			</div>
		</section>

		<!-- A galeria exibe os perfis fictícios definidos no início deste arquivo. -->
		<section id="programs" class="mx-auto max-w-md scroll-mt-18 md:max-w-4xl" aria-labelledby="programs-title">
			<header class="overflow-hidden rounded-xl border border-green-900/15 bg-[#eef8f0]">
				<div class="flex items-center justify-between gap-2 border-b border-green-900/15 px-3 py-1.5 font-mono text-[0.6875rem] font-semibold tracking-wide text-[#43574a] uppercase max-[22rem]:text-[0.625rem]">
					<span class="flex items-center gap-2 text-green-800"><span class={statusDotStyles}></span> Galeria de programas</span>
					<span>Planos em destaque</span>
				</div>
				<div class="px-3 py-4 text-center sm:px-5 sm:py-5">
					<h2 id="programs-title" class={[headingStyles, 'text-[clamp(1.5rem,2.6vw,1.875rem)]']}>
						Programas gerados <span class="whitespace-nowrap text-green-800">por IA</span>
					</h2>
					<p class="mx-auto mt-2 max-w-[47ch] text-xs leading-relaxed text-[#43574a] sm:text-sm">
						Explore exemplos de planos de treino e alimentação para perfis fictícios ilustrados com fotos de banco de imagens.
					</p>
					<p id="gallery-metrics-title" class="mt-3 font-mono text-[0.625rem] font-semibold tracking-wider text-[#43574a] uppercase">Dados ilustrativos</p>
					<dl class="mx-auto mt-1.5 grid max-w-xs grid-cols-3 divide-x divide-green-900/15 font-mono" aria-labelledby="gallery-metrics-title">
						{#each galleryMetrics as { value, label } (label)}
							<div class="flex flex-col gap-0.5 px-1">
								<dt class="order-last text-[0.625rem] tracking-wide text-[#43574a] uppercase">{label}</dt>
								<dd class="text-base font-semibold text-green-800 sm:text-lg">{value}</dd>
							</div>
						{/each}
					</dl>
				</div>
			</header>

			<div class="mt-8 grid gap-4 md:grid-cols-3 lg:gap-5">
				{#each programs as program (program.id)}
					<article class="flex min-w-0 flex-col overflow-hidden rounded-xl border border-green-900/15 bg-white" aria-labelledby={program.id}>
						<header class="flex flex-wrap items-center justify-between gap-x-2 gap-y-1 border-b border-green-900/15 bg-[#f3faf5] px-4 py-2">
							<span class="flex items-center gap-1 rounded-sm bg-[#e2f4e8] px-2 py-0.5 text-[0.6875rem] font-semibold whitespace-nowrap text-green-800">
								<Sparkles size={12} aria-hidden="true" /> {program.goal}
							</span>
							<span class="font-mono text-[0.625rem] font-semibold text-[#43574a] uppercase">{program.level}</span>
						</header>

						<div class="flex flex-1 flex-col px-4 pt-5 pb-4">
							<!-- Foto, nome e frequência semanal do perfil. -->
							<div class="flex items-center gap-3">
								<img src={program.portrait} alt="" width="44" height="44" loading="lazy" decoding="async" class="size-11 shrink-0 rounded-full border border-green-900/15 object-cover" />
								<div>
									<h3 id={program.id} class="text-base leading-tight font-bold">{program.name}</h3>
									<p class="mt-1 flex flex-wrap items-center gap-x-1.5 text-xs text-[#43574a]">
										<CalendarDays size={13} aria-hidden="true" /> {program.age} anos · {program.days} dias/sem.
									</p>
								</div>
							</div>

							<ul class="my-4 grid gap-3 text-sm leading-snug">
								{#each [
									{ icon: Dumbbell, title: program.training, detail: program.equipment },
									{ icon: Utensils, title: program.nutrition, detail: program.nutritionDetail },
									{ icon: Activity, title: 'Foco do treino', detail: program.focus }
								] as { icon: Icon, title, detail } (title)}
									<li class="flex items-start gap-2.5">
										<span class={featureIconStyles}><Icon size={16} aria-hidden="true" /></span>
										<div>
											<span class="block font-semibold">{title}</span>
											<span class="mt-0.5 block text-xs text-[#43574a]">{detail}</span>
										</div>
									</li>
								{/each}
							</ul>

							<div class="mt-auto border-t border-green-900/15 pt-3">
								<p class="line-clamp-3 text-[0.8125rem] leading-relaxed text-[#43574a]">{program.summary}</p>
							</div>
						</div>

						<footer class="border-t border-green-900/15 bg-[#f9fcfa] px-4 py-3">
							<button
								class={[actionStyles, 'min-h-11 w-full cursor-pointer justify-between gap-2 px-3 py-2 text-left text-sm']}
								type="button"
								aria-label={'Ver detalhes do programa de ' + program.name}
								aria-haspopup="dialog"
								onclick={() => showProgram(program)}
							>
								Ver detalhes <ArrowRight class="shrink-0" size={16} aria-hidden="true" />
							</button>
						</footer>
					</article>
				{/each}
			</div>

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
					<p class={eyebrowStyles}>Programa de exemplo · {selectedProgram.goal}</p>
					<h2 id="dialog-title" class={[sectionHeadingStyles, 'mt-1.5']}>{selectedProgram.training}</h2>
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
			<p class="mt-3 text-sm font-semibold text-[#43574a]">
				{selectedProgram.name} · {selectedProgram.days} dias por semana · {selectedProgram.equipment}
			</p>
			<p class="mt-2 text-[#43574a]">{selectedProgram.summary}</p>
			<h3 class="mt-5 font-bold">Exemplo de semana</h3>
			<ul class="mt-2 list-disc pl-5 leading-[1.8] text-[#43574a] marker:text-green-800">
				{#each selectedProgram.week as session (session)}
					<li>{session}</li>
				{/each}
			</ul>
			<h3 class="mt-5 font-bold">{selectedProgram.nutrition}</h3>
			<p class="mt-2 text-[#43574a]">{selectedProgram.mealExample}</p>
			<a class={[primaryActionStyles, 'mt-5']} href={generateUrl} onclick={() => programDialog?.close()}>
				Monte seu programa <ArrowRight size={18} aria-hidden="true" />
			</a>
		{/if}
	</dialog>
</main>
