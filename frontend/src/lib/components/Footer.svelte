<script>
	import mamuteLogo from '#lib/assets/mamute-logo-engraved.png';
	import { ArrowUpRight } from '@lucide/svelte';

	// Edite os grupos abaixo para atualizar os links do rodapé.
	const linkGroups = [
		{
			title: 'Explorar',
			links: [
				{ href: '/', label: 'Início' },
				{ href: '/#programs', label: 'Galeria de programas' }
			]
		},
		{
			title: 'Minha conta',
			links: [
				{ href: '/generate-program', label: 'Gerar programa' },
				{ href: '/profile', label: 'Perfil' }
			]
		}
	];

	const githubUser = 'vfb-dev';
	const year = new Date().getUTCFullYear();
	const focusStyles = 'focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring';
	const linkStyles = [
		'inline-flex min-h-8 items-center rounded-sm hover:text-green-800 hover:underline underline-offset-4',
		focusStyles
	];
</script>

<footer class="border-t border-green-900/15 bg-[#eef5f0] text-[0.8125rem] text-[#465950]">
	<div class="mx-auto w-(--app-content-width)">
		<!-- Marca e grupos de navegação. -->
		<div class="grid items-start gap-x-8 gap-y-6 py-8 sm:grid-cols-[minmax(0,1fr)_minmax(0,1.25fr)] lg:py-10">
			<a class={['inline-flex w-fit items-center gap-2 rounded-md text-lg font-bold tracking-tight text-[#172b20]', focusStyles]} href="/">
				<img src={mamuteLogo} alt="" width="28" height="28" class="size-7 shrink-0 rounded-md" />
				Mamute IA
			</a>

			<nav class="grid grid-cols-2 gap-6" aria-label="Navegação do rodapé">
				{#each linkGroups as { title, links } (title)}
					<div>
						<h2 class="mb-1 text-sm font-semibold text-[#172b20]">{title}</h2>
						<ul>
							{#each links as { href, label } (href)}
								<li><a class={linkStyles} {href}>{label}</a></li>
							{/each}
						</ul>
					</div>
				{/each}
			</nav>
		</div>

		<!-- Direitos autorais e crédito do projeto. -->
		<div class="flex flex-wrap items-center justify-between gap-x-6 gap-y-1 border-t border-green-900/15 py-3">
			<p>© {year} Mamute IA</p>
			<p>
				Desenvolvido por
				<a class={[linkStyles, 'gap-1 font-semibold text-green-800']} href={`https://github.com/${githubUser}`} aria-label={`${githubUser} no GitHub`}>
					{githubUser} <ArrowUpRight size={13} aria-hidden="true" />
				</a>
			</p>
		</div>
	</div>
</footer>
