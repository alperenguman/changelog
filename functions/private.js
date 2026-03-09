import { json } from './_shared.js';

export async function onRequestGet({ request, env }) {
  const authHeader = request.headers.get('Authorization') || '';
  const token = authHeader.replace('Bearer ', '');
  if (!token) return json({ error: 'Unauthorized' }, 401);

  const tokenData = await env.PRIVATE_DATA.get(`token:${token}`);
  if (!tokenData) return json({ error: 'Invalid or expired token' }, 401);

  const { access } = JSON.parse(tokenData);
  const isGlobal = Array.isArray(access) && access.includes('*');

  const privateRaw = await env.PRIVATE_DATA.get('private_content');
  if (!privateRaw) return json({});

  const allData = JSON.parse(privateRaw);

  // Filter: return only tiers the user has access to
  const result = {};
  for (const [tier, tierData] of Object.entries(allData)) {
    if (isGlobal || (Array.isArray(access) && access.includes(tier))) {
      result[tier] = tierData;
    }
  }

  return json(result);
}
