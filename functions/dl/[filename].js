import { json } from '../_shared.js';

export async function onRequestGet({ request, env, params }) {
  const authHeader = request.headers.get('Authorization') || '';
  const token = authHeader.replace('Bearer ', '');
  if (!token) return json({ error: 'Unauthorized' }, 401);

  const tokenData = await env.PRIVATE_DATA.get(`token:${token}`);
  if (!tokenData) return json({ error: 'Invalid or expired token' }, 401);

  if (!env.PRIVATE_FILES) return json({ error: 'Storage not configured' }, 503);

  const filename = params.filename;
  const object = await env.PRIVATE_FILES.get(filename);
  if (!object) return json({ error: 'File not found' }, 404);

  return new Response(object.body, {
    headers: {
      'Content-Type': object.httpMetadata?.contentType || 'application/octet-stream',
      'Content-Disposition': `attachment; filename="${filename}"`,
    },
  });
}
