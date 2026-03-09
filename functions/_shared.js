// Shared utilities for Pages Functions

export function json(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

export function checkAdmin(request, env) {
  const key = request.headers.get('X-Admin-Key');
  return key && key === env.ADMIN_KEY;
}

export async function checkRateLimit(env, ip) {
  const maxPerMinute = parseInt(env.MAX_REQUESTS_PER_MINUTE) || 10;
  const maxPerDay = parseInt(env.MAX_REQUESTS_PER_DAY) || 100;

  const minuteKey = `rl:min:${ip}`;
  const dayKey = `rl:day:${ip}`;

  const [minuteCount, dayCount] = await Promise.all([
    env.PRIVATE_DATA.get(minuteKey).then(v => parseInt(v) || 0),
    env.PRIVATE_DATA.get(dayKey).then(v => parseInt(v) || 0),
  ]);

  if (minuteCount >= maxPerMinute) {
    return { ok: false, message: 'Too many requests per minute.', retry_after: 60 };
  }
  if (dayCount >= maxPerDay) {
    return { ok: false, message: 'Daily limit reached.', retry_after: 3600 };
  }

  return { ok: true, remaining: maxPerMinute - minuteCount };
}

export async function incrementRateLimit(env, ip) {
  const minuteKey = `rl:min:${ip}`;
  const dayKey = `rl:day:${ip}`;

  const [minuteCount, dayCount] = await Promise.all([
    env.PRIVATE_DATA.get(minuteKey).then(v => parseInt(v) || 0),
    env.PRIVATE_DATA.get(dayKey).then(v => parseInt(v) || 0),
  ]);

  await Promise.all([
    env.PRIVATE_DATA.put(minuteKey, String(minuteCount + 1), { expirationTtl: 60 }),
    env.PRIVATE_DATA.put(dayKey, String(dayCount + 1), { expirationTtl: 86400 }),
  ]);
}
