<script>
	import { page } from '$app/state';
	import mamuteLogo from '#lib/assets/mamute-logo-engraved.png';
	import { ArrowUpRight, House, Menu, Sparkles, UserRound, X } from '@lucide/svelte';
	import { UserButton, useClerkContext } from 'svelte-clerk';

	// Use the server session until Clerk finishes loading in the browser.
	const clerk = useClerkContext();
	const signedIn = $derived(clerk.isLoaded ? Boolean(clerk.auth.userId) : page.data.signedIn);

	// Signed-in navigation links and their icons.
	const links = [
		{ href: '/', label: 'Home', icon: House },
		{ href: '/generate-program', label: 'Generate', icon: Sparkles },
		{ href: '/profile', label: 'Profile', icon: UserRound }
	];

	// Shared Tailwind classes for links, primary buttons, and keyboard focus.
	const focusStyles = 'focus-visible:outline-2 focus-visible:outline-offset-[3px] focus-visible:outline-ring';
	const linkStyles = 'inline-flex min-h-11 items-center gap-1.75 rounded-md text-[0.8125rem] whitespace-nowrap sm:min-h-9';
	const primaryLinkStyles =
		'bg-primary px-3 font-[650] text-primary-foreground hover:bg-[#36ee73]';

	// Mobile menu state and keyboard controls.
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

<!-- Sticky header and page-width container -->
<header class="sticky top-0 z-10 border-b border-[#dbeae1] bg-white text-[#172b20]">
	<div class="mx-auto flex min-h-14 w-(--app-content-width) items-center justify-between">
		<!-- Mamute logo and wordmark linking to Home -->
		<a
			class={['inline-flex items-center gap-2.5 rounded-md text-xl leading-normal font-[760] tracking-[-0.045em]', focusStyles]}
			href="/"
			onclick={closeMenu}
		>
			<img src={mamuteLogo} alt="" width="36" height="36" class="size-9 shrink-0 rounded-lg" />
			Mamute
		</a>

		{#if signedIn}
			<!-- Mobile menu toggle for signed-in users -->
			<button
				bind:this={menuButton}
				class={[
					'inline-flex size-11 cursor-pointer items-center justify-center rounded-md border border-[#dbeae1] text-[#465950]',
					'hover:bg-accent hover:text-accent-foreground sm:hidden',
					focusStyles
				]}
				type="button"
				aria-label={menuOpen ? 'Close navigation' : 'Open navigation'}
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

			<!-- Signed-in navigation and its mobile dropdown layout -->
			<nav
				id="main-navigation"
				class={[
					menuOpen ? 'flex' : 'hidden',
					'gap-1 sm:flex sm:items-center',
					'max-sm:absolute max-sm:inset-x-0 max-sm:top-[calc(100%+0.5rem)] max-sm:mx-auto max-sm:w-(--app-content-width)',
					'max-sm:flex-col max-sm:rounded-[0.75rem] max-sm:border max-sm:border-[#dbeae1] max-sm:bg-white max-sm:p-2',
				]}
				aria-label="Main navigation"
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

				<!-- Get Started button and Clerk account menu -->
				<div class="flex items-center gap-2 max-sm:mt-1 sm:ms-2.5">
					<a
						class={[
							linkStyles,
							focusStyles,
							primaryLinkStyles,
							'max-sm:flex-1 max-sm:justify-between'
						]}
						href="/generate-program"
						onclick={closeMenu}
					>
						Get Started
						<ArrowUpRight size={15} aria-hidden="true" />
					</a>

					<div class="grid size-11 shrink-0 place-items-center sm:size-9">
						<UserButton />
					</div>
				</div>
			</nav>
		{:else}
			<!-- Sign In and Sign Up buttons for guests -->
			<nav class="flex items-center gap-2 sm:gap-3" aria-label="Account">
				<a
					class={[
						linkStyles,
						focusStyles,
						'border border-[#24834a] px-3 font-[650] text-accent-foreground hover:bg-accent'
					]}
					href="/sign-in"
				>
					Sign In
				</a>
				<a class={[linkStyles, focusStyles, primaryLinkStyles]} href="/sign-up">
					Sign Up
				</a>
			</nav>
		{/if}
	</div>
</header>
