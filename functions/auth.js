import { json } from './_shared.js';

export async function onRequestPost({ request, env }) {
  let body;
  try { body = await request.json(); } catch { return json({ error: 'Invalid JSON' }, 400); }

  const code = (body.code || body.password || '').trim();
  if (!code) return json({ error: 'Code required' }, 400);

  const inviteData = await env.PRIVATE_DATA.get(`invite:${code}`);
  if (!inviteData) return json({ error: 'Invalid invite code' }, 401);

  const invite = JSON.parse(inviteData);

  if (invite.maxUses && invite.uses >= invite.maxUses) {
    return json({ error: 'Invite code already used' }, 401);
  }

  invite.uses = (invite.uses || 0) + 1;
  invite.lastUsed = new Date().toISOString();
  const ttl = invite.expiresIn || 86400 * 365;
  await env.PRIVATE_DATA.put(`invite:${code}`, JSON.stringify(invite), { expirationTtl: ttl });

  const access = invite.access || ['*'];
  const token = crypto.randomUUID() + '-' + crypto.randomUUID();
  await env.PRIVATE_DATA.put(`token:${token}`, JSON.stringify({ code, access, created: new Date().toISOString() }), { expirationTtl: 86400 });

  return json({ token, access });
}
