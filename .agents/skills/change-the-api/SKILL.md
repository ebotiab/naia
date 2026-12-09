---
name: change-the-api
description: >-
  Add or change an API route in NaIA end to end — route, pytest test, regenerated OpenAPI schema, typed client in the visor and a Playwright test. Use it for any task that changes what the API returns or accepts, including replacing the example route `/api/messages`.
---

# Change the API

The contract between the API and its clients is `backend/openapi.json`, generated from the code.
Work outward from the database to the visor, so each layer is typed by the one before it.
1. **Route.** In `backend/src/naia/api/routes.py` (or a new module included in `api/main.py`
   under the `/api` prefix): a Pydantic response model, a typed handler. Responses
   are `Cache-Control: no-store` by default; set the header in the route only if its data is public.
2. **Test.** A pytest test in `backend/tests/` for the new behaviour, including its error cases.
3. **Contract.** `make types`. Review the diff of `backend/openapi.json`: it is what clients see.
4. **Visor.** Read it with `$api.useQuery('get', '/api/…')` and change it with
   `$api.useMutation('post', '/api/…')` from `frontend/src/api/client.ts`, in a screen under
   `src/<feature>/` with its `<Route>` in `src/App.tsx`; the types come from `schema.d.ts`, so a
   wrong path, parameter or field fails `make check`. A form only calls `mutate(…, { onSuccess })`:
   the list it changes refreshes by itself (`src/api/queryClient.ts`). Show a failure with
   `problem(error, { 409: text.… })` from `src/api/errors.ts`, and put every new string in
   `src/text.ts`. Add or update a Playwright test in `frontend/e2e/` that answers the route with
   `mockApi` from `e2e/api.ts` (imported as `./api.ts`), one line:
   `'GET /api/things': { json: [...] }`; `src/messages/` and `e2e/messages.spec.ts` show each case.
5. **Check and ship.** `make check`, then follow the `ship-a-change` skill.

## Replace the example

The project starts with an example, `/api/messages` (list, add, read one), kept in memory, and its two screens. Replace it with the first real feature in one pull
request, in this order:

1. **Routes.** In `backend/src/naia/api/routes.py`, delete `Message`, `NewMessage`, `MESSAGES` and
   the three `/messages` routes; keep `/api/healthz`, which the platform calls. Delete
   `backend/tests/test_messages.py`, the example's only tests.
2. **Your route**, with the steps above, then `make types`.
3. **Visor.** Delete `frontend/src/messages/` and `e2e/messages.spec.ts`, and replace the example's
   two `<Route>`s in `src/App.tsx` with your screens (the `index` route is the first one). Then the
   example's strings in `src/text.ts` (under their comment), and `src/lib/format.ts` and its test
   if nothing else formats dates. Keep `e2e/home.spec.ts`, `src/NotFound.tsx` and all of
   `src/api/`: they are the visor's, not the example's.
4. **Docs.** The sentence of the README that names `/api/messages`, if any.
5. **Check.** `make check`. The template's tests of sign-in and of the migration runner define
   their own routes and never call the example: if one fails, the change broke what it tests.
