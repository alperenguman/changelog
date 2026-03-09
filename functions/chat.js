import { json, checkRateLimit, incrementRateLimit } from './_shared.js';

export async function onRequestPost({ request, env }) {
  const ip = request.headers.get('CF-Connecting-IP') || 'unknown';

  // Check ban list
  const banned = await env.PRIVATE_DATA.get(`ban:${ip}`);
  if (banned) return json({ error: 'Access restricted.' }, 403);

  // Rate limit
  const rateLimitResult = await checkRateLimit(env, ip);
  if (!rateLimitResult.ok) {
    return json({ error: `Rate limit exceeded. ${rateLimitResult.message}`, retry_after: rateLimitResult.retry_after }, 429);
  }

  // Parse request
  let body;
  try { body = await request.json(); } catch { return json({ error: 'Invalid JSON' }, 400); }

  const { message, context, history } = body;
  if (!message || typeof message !== 'string' || message.length > 2000) {
    return json({ error: 'Invalid message (max 2000 chars)' }, 400);
  }

  // Build messages
  const systemPrompt = buildSystemPrompt(context);
  const messages = [{ role: 'system', content: systemPrompt }];

  if (Array.isArray(history)) {
    for (const h of history.slice(-10)) {
      if (h.role === 'user' || h.role === 'assistant') {
        messages.push({ role: h.role, content: String(h.content).slice(0, 2000) });
      }
    }
  }
  messages.push({ role: 'user', content: message });

  // Call LLM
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
        messages,
        max_tokens: parseInt(env.LLM_MAX_TOKENS) || 1024,
        temperature: 0.7,
        stream: false,
      }),
    });

    if (!llmRes.ok) {
      console.error('LLM error:', await llmRes.text());
      return json({ error: 'Inference service unavailable' }, 502);
    }

    const data = await llmRes.json();
    const reply = data.choices?.[0]?.message?.content || '';

    await incrementRateLimit(env, ip);

    return json({ reply, remaining: rateLimitResult.remaining - 1 });
  } catch (err) {
    console.error('Fetch error:', err);
    return json({ error: 'Service error' }, 500);
  }
}

function buildSystemPrompt(context) {
  let prompt = `You are a helpful assistant embedded in a personal project changelog and blog website. You answer questions about the projects and thoughts (blog posts) on this site. Be concise, technical, and match the tone of a developer's personal site. Use short paragraphs. If you don't know something, say so. Do not make up project details that aren't in the provided context.`;

  if (context) {
    if (context.type === 'site') {
      prompt += `\n\nHere is the site content:\n${context.data}`;
    } else if (context.type === 'project') {
      prompt += `\n\nThe user is currently viewing this project:\n${context.data}`;
    } else if (context.type === 'thought') {
      prompt += `\n\nThe user is currently reading this thought/article:\n${context.data}`;
    }
  }

  return prompt;
}
