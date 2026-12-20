<script>
	import { Show, SignOutButton } from 'svelte-clerk';
</script>

<h1 class="text-3xl font-bold">Home Page</h1>

<Show when="signed-in">
	<SignOutButton />
</Show>
