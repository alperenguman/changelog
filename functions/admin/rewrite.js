import { json, checkAdmin } from '../_shared.js';

export async function onRequestPost({ request, env }) {
  if (!checkAdmin(request, env)) return json({ error: 'Forbidden' }, 403);

  let body;
  try { body = await request.json(); } catch { return json({ error: 'Invalid JSON' }, 400); }

  const { prompt, text } = body;
  if (!prompt || !text) return json({ error: 'prompt and text required' }, 400);

  if (!env.LLM_URL || !env.LLM_MODEL || !env.LLM_API_KEY) {
    return json({ error: 'LLM not configured' }, 503);
  }

  try {
    const llmRes = await fetch(env.LLM_URL, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${env.LLM_API_KEY}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        model: env.LLM_MODEL,
        messages: [
          { role: 'system', content: prompt },
          { role: 'user', content: text },
        ],
        max_tokens: parseInt(env.LLM_MAX_TOKENS) || 1024,
        temperature: 0.5,
        stream: false,
      }),
    });

    if (!llmRes.ok) {
      console.error('LLM error:', await llmRes.text());
      return json({ error: 'LLM request failed' }, 502);
    }

    const data = await llmRes.json();
    const reply = (data.choices?.[0]?.message?.content || '').trim();

    return json({ reply });
  } catch (err) {
    console.error('Rewrite error:', err);
    return json({ error: 'Service error' }, 500);
  }
}
