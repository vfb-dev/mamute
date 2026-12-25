<script>
	import { page } from '$app/state';
	import mamuteLogo from '#lib/assets/mamute-logo-engraved.png';
	import { primaryButtonStyles } from '#lib/primary-button.js';
	import { ArrowUpRight, House, Menu, Sparkles, UserRound, X } from '@lucide/svelte';
	import { UserButton, useClerkContext } from 'svelte-clerk';

	// Use a sessão do servidor enquanto o Clerk carrega no navegador.
	const clerk = useClerkContext();
	const signedIn = $derived(clerk.isLoaded ? Boolean(clerk.auth.userId) : page.data.signedIn);

	// Links e ícones da navegação de usuários conectados.
	const links = [
		{ href: '/', label: 'Início', icon: House },
		{ href: '/generate-program', label: 'Gerar', icon: Sparkles },
		{ href: '/profile', label: 'Perfil', icon: UserRound }
	];

	// Classes Tailwind dos links de navegação e do foco do teclado.
	const focusStyles = 'focus-visible:outline-2 focus-visible:outline-offset-[3px] focus-visible:outline-ring';
	const linkStyles = 'inline-flex min-h-11 items-center gap-1.75 rounded-md text-[0.8125rem] whitespace-nowrap sm:min-h-9';

	// Estado do menu no celular e controles de teclado.
	let menuOpen = $state(false);
	/** @type {HTMLButtonElement | undefined} */
	let menuButton = $state();

	function closeMenu() {
		menuOpen = false;
	}

	/** @param {KeyboardEvent} event */
	function handleKeydown(event) {
		if (event.key === 'Escape' && !event.defaultPrevented && menuOpen && menuButton?.getClientRects().length) {
			closeMenu();
			menuButton.focus();
		}
	}
</script>

<svelte:window onkeydown={handleKeydown} />

<!-- Cabeçalho fixo e contêiner com a largura da página. -->
<header class="sticky top-0 z-10 border-b border-[#dbeae1] bg-white text-[#172b20]">
	<div class="mx-auto flex min-h-14 w-(--app-content-width) items-center justify-between">
		<!-- Logo e nome do Mamute IA com link para o início. -->
		<a
			class={['inline-flex items-center gap-2.5 rounded-md text-xl leading-normal font-[760] tracking-[-0.045em] max-[22rem]:text-base', focusStyles]}
			href="/"
			onclick={closeMenu}
		>
			<img src={mamuteLogo} alt="" width="36" height="36" class="size-9 shrink-0 rounded-lg" />
			Mamute IA
		</a>

		{#if signedIn}
			<!-- Botão do menu no celular para usuários conectados. -->
			<button
				bind:this={menuButton}
				class={[
					'inline-flex size-11 cursor-pointer items-center justify-center rounded-md border border-[#dbeae1] text-[#465950]',
					'hover:bg-accent hover:text-accent-foreground sm:hidden',
					focusStyles
				]}
				type="button"
				aria-label={menuOpen ? 'Fechar menu de navegação' : 'Abrir menu de navegação'}
				aria-expanded={menuOpen}
				aria-controls="main-navigation"
				onclick={() => (menuOpen = !menuOpen)}
			>
				{#if menuOpen}
					<X size={20} aria-hidden="true" />
				{:else}
					<Menu size={20} aria-hidden="true" />
				{/if}
			</button>

			<!-- Navegação de usuários conectados e menu no celular. -->
			<nav
				id="main-navigation"
				class={[
					menuOpen ? 'flex' : 'hidden',
					'gap-1 sm:flex sm:items-center',
					'max-sm:absolute max-sm:inset-x-0 max-sm:top-[calc(100%+0.5rem)] max-sm:mx-auto max-sm:w-(--app-content-width)',
					'max-sm:flex-col max-sm:rounded-[0.75rem] max-sm:border max-sm:border-[#dbeae1] max-sm:bg-white max-sm:p-2',
				]}
				aria-label="Navegação principal"
			>
				{#each links as { href, label, icon: Icon } (href)}
					<a
						class={[
							linkStyles,
							focusStyles,
							'px-2.5 font-[550] text-[#465950] hover:bg-accent hover:text-accent-foreground',
							'aria-[current=page]:bg-accent aria-[current=page]:text-accent-foreground'
						]}
						href={href}
						aria-current={page.route.id === href ? 'page' : undefined}
						onclick={closeMenu}
					>
						<Icon size={15} aria-hidden="true" />
						{label}
					</a>
				{/each}

				<!-- Botão de início e menu da conta do Clerk. -->
				<div class="flex items-center gap-2 max-sm:mt-1 sm:ms-2.5">
					<a
						class={[
							linkStyles,
							focusStyles,
							primaryButtonStyles,
							'px-3 max-sm:flex-1 max-sm:justify-between'
						]}
						href="/generate-program"
						onclick={closeMenu}
					>
						Começar
						<ArrowUpRight size={15} aria-hidden="true" />
					</a>

					<div class="grid size-11 shrink-0 place-items-center sm:size-9">
						<UserButton />
					</div>
				</div>
			</nav>
		{:else}
			<!-- Botões para entrar e criar uma conta. -->
			<nav class="flex items-center gap-2 sm:gap-3" aria-label="Conta">
				<a
					class={[
						linkStyles,
						focusStyles,
						'border border-[#24834a] px-3 font-[650] text-accent-foreground hover:bg-accent max-[22rem]:px-2'
					]}
					href="/sign-in"
				>
					Entrar
				</a>
				<a class={[linkStyles, focusStyles, primaryButtonStyles, 'px-3 max-[22rem]:px-2']} href="/sign-up">
					Criar conta
				</a>
			</nav>
		{/if}
	</div>
</header>
