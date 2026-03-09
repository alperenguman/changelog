import { json, checkAdmin } from '../_shared.js';

export async function onRequestPost({ request, env }) {
  if (!checkAdmin(request, env)) return json({ error: 'Forbidden' }, 403);

  let body;
  try { body = await request.json(); } catch { body = {}; }

  const code = body.code || crypto.randomUUID().slice(0, 8);
  const maxUses = body.maxUses || 0;
  const label = body.label || '';
  const access = Array.isArray(body.access) ? body.access : [];
  const expiresIn = body.expiresIn || 86400 * 365;

  const invite = { code, label, maxUses, access, uses: 0, created: new Date().toISOString(), expiresIn };

  await env.PRIVATE_DATA.put(`invite:${code}`, JSON.stringify(invite), { expirationTtl: expiresIn });

  const idx = JSON.parse(await env.PRIVATE_DATA.get('invite_index') || '[]');
  if (!idx.includes(code)) idx.push(code);
  await env.PRIVATE_DATA.put('invite_index', JSON.stringify(idx));

  return json(invite, 201);
}

export async function onRequestGet({ request, env }) {
  if (!checkAdmin(request, env)) return json({ error: 'Forbidden' }, 403);

  const idx = JSON.parse(await env.PRIVATE_DATA.get('invite_index') || '[]');
  const invites = [];
  for (const code of idx) {
    const data = await env.PRIVATE_DATA.get(`invite:${code}`);
    if (data) invites.push(JSON.parse(data));
  }
  return json(invites);
}

export async function onRequestDelete({ request, env }) {
  if (!checkAdmin(request, env)) return json({ error: 'Forbidden' }, 403);

  let body;
  try { body = await request.json(); } catch { return json({ error: 'Invalid JSON' }, 400); }

  const code = body.code;
  if (!code) return json({ error: 'Code required' }, 400);

  await env.PRIVATE_DATA.delete(`invite:${code}`);

  const idx = JSON.parse(await env.PRIVATE_DATA.get('invite_index') || '[]');
  await env.PRIVATE_DATA.put('invite_index', JSON.stringify(idx.filter(c => c !== code)));

  return json({ ok: true, revoked: code });
}
