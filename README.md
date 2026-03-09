# Changelog

A personal project archive and thought stream that people can actually talk to.

Most personal sites are static dead-ends — you publish, visitors scroll, nobody learns anything deeply. Changelog treats your body of work as a living knowledge base. Visitors ask questions and get answers grounded in your actual projects and writing. You author with AI inline — rewrite, clarify, tighten — without leaving the editor. And you control exactly who sees what through tiered access with invite codes.

It's a single static HTML file with edge functions. No CMS, no database, no framework, no build pipeline. Write locally, deploy to the edge, done.

## How it works

**For visitors** — a conversational interface over your projects and thoughts. Instead of scanning pages hoping to find what's relevant, they ask. The AI answers using your actual content as context.

**For you** — a block editor that doubles as a thinking tool. Projects track what you've built, with entries for progress, notes, media, and code. Thoughts capture long-form writing. Both support AI rewriting — select text, right-click, rewrite shorter / clearer / more technical, or give it a custom prompt.

**For different audiences** — public content is visible to everyone. Private content is gated behind invite codes you generate and control. Share different depths of your work with different people — public portfolio for the world, detailed project logs for collaborators, raw thinking for close peers.

## Architecture

```
index.html              # site template (content baked in at build time)
manager/
  app.py                # local editor + builder + REST API
  editor.html           # block editor UI
  requirements.txt      # flask
functions/              # Cloudflare Pages Functions (deployed with the site)
  _shared.js            # shared utilities (json, auth, rate limiting)
  chat.js               # POST /chat — visitor AI chat
  auth.js               # POST /auth — invite code → session token
  private.js            # GET /private — gated content
  admin/
    invites.js           # CRUD /admin/invites — manage invite codes
    rewrite.js           # POST /admin/rewrite — AI text rewriting
wrangler.toml           # reference config for CLI users
```

The manager runs locally, reads/writes JSON files in `content/`, and builds everything into `dist/index.html`. Deploy `dist/` to Cloudflare Pages via dashboard upload or git push. The `functions/` directory deploys automatically alongside the static site.

## Setup

### 1. Run the manager

```bash
cd manager
pip install -r requirements.txt
python app.py
```

Open `http://localhost:5111`. Enter your Cloudflare Pages site URL and admin key on first run.

### 2. Deploy to Cloudflare Pages

Create a Pages project in the Cloudflare dashboard. Deploy the `dist/` folder along with the `functions/` directory.

Or connect a git repo and set the build output directory to `dist/`.

### 3. Configure Cloudflare

In your Pages project settings:

**KV namespace binding:**
- Create a KV namespace and bind it as `PRIVATE_DATA`

**R2 bucket binding (for private downloads):**
- Create an R2 bucket and bind it as `PRIVATE_FILES`

**Environment variables:**
- `LLM_URL` — any OpenAI-compatible endpoint (e.g. `https://api.groq.com/openai/v1/chat/completions`)
- `LLM_MODEL` — model name (e.g. `llama-3.3-70b-versatile`)
- `LLM_MAX_TOKENS` — max response tokens (default `1024`)
- `MAX_REQUESTS_PER_MINUTE` — chat rate limit per IP (default `10`)
- `MAX_REQUESTS_PER_DAY` — chat daily limit per IP (default `100`)

**Secrets:**
- `LLM_API_KEY` — API key for your LLM provider
- `ADMIN_KEY` — key for admin endpoints (invites, rewrite)

### 4. Private content (optional)

In the editor, toggle any project or thought as "private". When you build, private content is automatically synced to Cloudflare KV. Visitors see blurred stubs — unlocking requires an invite code you generate through the manager's admin panel.

## Updating

If you're running a private instance, set `UPSTREAM_REPO` in `manager/app.py` to this repo's URL. Use "check for updates" in the manager settings to pull the latest framework files. Your content and configuration are never overwritten.

## Stack

- **Frontend:** vanilla HTML/CSS/JS — no build tools, no dependencies
- **Manager:** Python/Flask
- **API:** Cloudflare Pages Functions
- **Storage:** Cloudflare KV
- **LLM:** any OpenAI-compatible API (Groq, OpenAI, Ollama, etc.)
