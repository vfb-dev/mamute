/** @type {import('./$types').LayoutServerLoad} */
export const load = ({ locals }) => ({
	signedIn: Boolean(locals.auth().userId)
});
