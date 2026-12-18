<script>
	import './layout.css';
	import favicon from '#lib/assets/favicon.svg';

	/** @type {{children: import('svelte').Snippet}} */

	import { ClerkProvider, Show, SignInButton, SignUpButton, UserButton } from 'svelte-clerk';
	
	let { children } = $props();
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
</svelte:head>

<ClerkProvider>
	<header>
    <Show when="signed-out">
      <SignInButton mode="modal" />
      <SignUpButton mode="modal" />
    </Show>
    <Show when="signed-in">
      <UserButton />
    </Show>
  </header>

	{@render children()}
</ClerkProvider>
