import { json, checkAdmin } from '../_shared.js';

export async function onRequestPost({ request, env }) {
  if (!checkAdmin(request, env)) return json({ error: 'Forbidden' }, 403);

  if (!env.PRIVATE_FILES) return json({ error: 'R2 bucket not configured' }, 503);

  const contentType = request.headers.get('Content-Type') || '';

  if (contentType.includes('multipart/form-data')) {
    // File upload via FormData
    const formData = await request.formData();
    const file = formData.get('file');
    const filename = formData.get('filename') || file.name;
    if (!file) return json({ error: 'No file provided' }, 400);

    await env.PRIVATE_FILES.put(filename, file.stream(), {
      httpMetadata: { contentType: file.type },
    });

    return json({ ok: true, filename });
  }

  return json({ error: 'Unsupported content type' }, 400);
}
