import { redirect } from '@sveltejs/kit';

/** @type {import('@sveltejs/kit').ServerLoad} */
export const load = ({ locals, url }) => {
	if (!locals.auth().userId) {
		const query = new URLSearchParams({
			redirect_url: url.pathname + url.search
		});

		redirect(303, `/sign-in?${query}`);
	}
};
