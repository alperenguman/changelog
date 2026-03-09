import { json, checkAdmin } from '../_shared.js';

export async function onRequestPut({ request, env }) {
  if (!checkAdmin(request, env)) return json({ error: 'Forbidden' }, 403);

  let body;
  try { body = await request.json(); } catch { return json({ error: 'Invalid JSON' }, 400); }

  await env.PRIVATE_DATA.put('private_content', JSON.stringify(body));

  return json({ ok: true });
}
