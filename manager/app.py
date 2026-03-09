#!/usr/bin/env python3
"""
Content Manager for alp.link
- Visual block editor at http://localhost:5111
- REST API for AI agents
- Builder that bakes content into static index.html
"""

import json
import os
import re
import shutil
import uuid
from datetime import date
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__)

BASE = Path(__file__).resolve().parent.parent
CONTENT = BASE / "content"
MEDIA = CONTENT / "media"
DOWNLOADS = CONTENT / "downloads"
DIST = BASE / "dist"
INDEX_HTML = BASE / "index.html"

CONTENT.mkdir(exist_ok=True)
(CONTENT / "projects").mkdir(exist_ok=True)
(CONTENT / "thoughts").mkdir(exist_ok=True)
MEDIA.mkdir(exist_ok=True)
DOWNLOADS.mkdir(exist_ok=True)

ALLOWED_MEDIA = {'.jpg', '.jpeg', '.png', '.gif', '.mp4', '.webp', '.webm'}


def load_manifest():
    mp = CONTENT / "manifest.json"
    if mp.exists():
        return json.loads(mp.read_text())
    return {"projects": [], "thoughts": []}


def save_manifest(m):
    (CONTENT / "manifest.json").write_text(json.dumps(m, indent=2))


# ---------------------------------------------------------------------------
# API: Projects
# ---------------------------------------------------------------------------

@app.route("/api/projects", methods=["GET"])
def list_projects():
    m = load_manifest()
    projects = []
    for p in m["projects"]:
        fp = CONTENT / p
        if fp.exists():
            projects.append(json.loads(fp.read_text()))
    return jsonify(projects)


@app.route("/api/projects/<project_id>", methods=["GET"])
def get_project(project_id):
    fp = CONTENT / "projects" / f"{project_id}.json"
    if not fp.exists():
        return jsonify({"error": "not found"}), 404
    return jsonify(json.loads(fp.read_text()))


@app.route("/api/projects", methods=["POST"])
def create_project():
    data = request.json
    if not data.get("id"):
        data["id"] = data.get("name", "project").lower().replace(" ", "-")
    if not data.get("timeline"):
        data["timeline"] = []

    rel = f"projects/{data['id']}.json"
    fp = CONTENT / rel
    fp.write_text(json.dumps(data, indent=2))

    m = load_manifest()
    if rel not in m["projects"]:
        m["projects"].append(rel)
        save_manifest(m)

    return jsonify(data), 201


@app.route("/api/projects/<project_id>", methods=["PUT"])
def update_project(project_id):
    fp = CONTENT / "projects" / f"{project_id}.json"
    if not fp.exists():
        return jsonify({"error": "not found"}), 404
    data = request.json
    data["id"] = project_id
    fp.write_text(json.dumps(data, indent=2))
    return jsonify(data)


@app.route("/api/projects/<project_id>", methods=["DELETE"])
def delete_project(project_id):
    fp = CONTENT / "projects" / f"{project_id}.json"
    rel = f"projects/{project_id}.json"
    if fp.exists():
        fp.unlink()
    m = load_manifest()
    if rel in m["projects"]:
        m["projects"].remove(rel)
        save_manifest(m)
    return jsonify({"ok": True})


# Add a release to a project
@app.route("/api/projects/<project_id>/releases", methods=["POST"])
def add_release(project_id):
    fp = CONTENT / "projects" / f"{project_id}.json"
    if not fp.exists():
        return jsonify({"error": "not found"}), 404
    proj = json.loads(fp.read_text())
    release = request.json
    if not release.get("type"):
        release["type"] = "release"
    proj.setdefault("timeline", []).insert(0, release)
    if release.get("version"):
        proj["latestVersion"] = release["version"]
    if release.get("date"):
        proj["updated"] = release["date"]
    fp.write_text(json.dumps(proj, indent=2))
    return jsonify(proj), 201


# Add a thought to a project timeline
@app.route("/api/projects/<project_id>/thoughts", methods=["POST"])
def add_project_thought(project_id):
    fp = CONTENT / "projects" / f"{project_id}.json"
    if not fp.exists():
        return jsonify({"error": "not found"}), 404
    proj = json.loads(fp.read_text())
    thought = request.json
    thought["type"] = "thought"
    if not thought.get("date"):
        thought["date"] = date.today().isoformat()
    proj.setdefault("timeline", []).insert(0, thought)
    fp.write_text(json.dumps(proj, indent=2))
    return jsonify(proj), 201


# ---------------------------------------------------------------------------
# API: Thoughts
# ---------------------------------------------------------------------------

@app.route("/api/thoughts", methods=["GET"])
def list_thoughts():
    m = load_manifest()
    thoughts = []
    for t in m.get("thoughts", []):
        fp = CONTENT / t
        if fp.exists():
            thoughts.append(json.loads(fp.read_text()))
    return jsonify(thoughts)


@app.route("/api/thoughts/<thought_id>", methods=["GET"])
def get_thought(thought_id):
    fp = CONTENT / "thoughts" / f"{thought_id}.json"
    if not fp.exists():
        return jsonify({"error": "not found"}), 404
    return jsonify(json.loads(fp.read_text()))


@app.route("/api/thoughts", methods=["POST"])
def create_thought():
    data = request.json
    if not data.get("date"):
        data["date"] = date.today().isoformat()
    if not data.get("id"):
        data["id"] = f"thought-{data['date']}-{uuid.uuid4().hex[:6]}"
    if not data.get("content"):
        data["content"] = []
    if not data.get("tags"):
        data["tags"] = []
    # Auto-generate body from first text block if missing
    if not data.get("body") and data["content"]:
        for block in data["content"]:
            if block.get("type") == "text":
                data["body"] = block["value"][:200]
                break

    rel = f"thoughts/{data['id']}.json"
    fp = CONTENT / rel
    fp.write_text(json.dumps(data, indent=2))

    m = load_manifest()
    if rel not in m.get("thoughts", []):
        m.setdefault("thoughts", []).append(rel)
        save_manifest(m)

    return jsonify(data), 201


@app.route("/api/thoughts/<thought_id>", methods=["PUT"])
def update_thought(thought_id):
    fp = CONTENT / "thoughts" / f"{thought_id}.json"
    if not fp.exists():
        return jsonify({"error": "not found"}), 404
    data = request.json
    data["id"] = thought_id
    fp.write_text(json.dumps(data, indent=2))
    return jsonify(data)


@app.route("/api/thoughts/<thought_id>", methods=["DELETE"])
def delete_thought(thought_id):
    fp = CONTENT / "thoughts" / f"{thought_id}.json"
    rel = f"thoughts/{thought_id}.json"
    if fp.exists():
        fp.unlink()
    m = load_manifest()
    if rel in m.get("thoughts", []):
        m["thoughts"].remove(rel)
        save_manifest(m)
    return jsonify({"ok": True})


# ---------------------------------------------------------------------------
# API: Media upload
# ---------------------------------------------------------------------------

@app.route("/api/media", methods=["POST"])
def upload_media():
    if 'file' not in request.files:
        return jsonify({"error": "no file"}), 400
    f = request.files['file']
    if not f.filename:
        return jsonify({"error": "no filename"}), 400

    ext = os.path.splitext(f.filename)[1].lower()
    if ext not in ALLOWED_MEDIA:
        return jsonify({"error": f"unsupported type: {ext}"}), 400

    name = f"{uuid.uuid4().hex[:12]}{ext}"
    path = MEDIA / name
    f.save(str(path))

    return jsonify({"url": f"content/media/{name}", "name": name}), 201


@app.route("/api/media", methods=["GET"])
def list_media():
    files = []
    for f in sorted(MEDIA.iterdir()):
        if f.is_file() and f.suffix.lower() in ALLOWED_MEDIA:
            files.append({"name": f.name, "url": f"content/media/{f.name}", "size": f.stat().st_size})
    return jsonify(files)


@app.route("/api/media/<filename>", methods=["DELETE"])
def delete_media(filename):
    path = MEDIA / filename
    if path.exists():
        path.unlink()
    return jsonify({"ok": True})


# Serve media files
@app.route("/content/media/<filename>")
def serve_media(filename):
    return send_from_directory(MEDIA, filename)


# ---------------------------------------------------------------------------
# Downloads
# ---------------------------------------------------------------------------

@app.route("/api/downloads", methods=["POST"])
def upload_download():
    if 'file' not in request.files:
        return jsonify({"error": "no file"}), 400
    f = request.files['file']
    if not f.filename:
        return jsonify({"error": "no filename"}), 400

    original = f.filename
    ext = os.path.splitext(original)[1].lower()
    name = f"{uuid.uuid4().hex[:12]}{ext}"
    path = DOWNLOADS / name
    f.save(str(path))

    size_bytes = path.stat().st_size
    if size_bytes > 1024 * 1024:
        size_str = f"{size_bytes / (1024*1024):.1f} MB"
    elif size_bytes > 1024:
        size_str = f"{size_bytes / 1024:.0f} KB"
    else:
        size_str = f"{size_bytes} B"

    return jsonify({"file": name, "originalName": original, "size": size_str})


@app.route("/content/downloads/<filename>")
def serve_download(filename):
    return send_from_directory(DOWNLOADS, filename)


# ---------------------------------------------------------------------------
# Builder: bake content into index.html
# ---------------------------------------------------------------------------

def make_private_stub(item, item_type):
    """Create a blurred stub for private content — just enough to show it exists."""
    stub = {
        "id": item["id"],
        "private": True,
        "access": item.get("access", "private"),
    }
    if item_type == "project":
        stub["name"] = item.get("name", "Private Project")
        stub["desc"] = item.get("desc", "")[:60] + "..."
        stub["image"] = item.get("image", "")
        stub["latestVersion"] = item.get("latestVersion", "")
        stub["updated"] = item.get("updated", "")
        stub["timeline"] = []
        stub["github"] = ""
        stub["latestRelease"] = ""
    elif item_type == "thought":
        stub["date"] = item.get("date", "")
        stub["title"] = item.get("title", "Private Thought")
        stub["body"] = item.get("body", "")[:60] + "..."
        stub["tags"] = item.get("tags", [])
        stub["content"] = []
    return stub


def strip_private_blocks_project(proj):
    """Strip private timeline items from a project, returning (public_proj, patches_by_tier).
    Access is at the timeline entry level — whole releases or notes are private, not individual entries within them."""
    patches = {}  # tier -> {"timeline": [...]}
    pub = json.loads(json.dumps(proj))  # deep copy
    pub_timeline = []

    for tl_item in pub.get("timeline", []):
        tier = tl_item.get("access")
        if tier:
            patches.setdefault(tier, {"timeline": []})
            patches[tier]["timeline"].append(tl_item)
            pub_timeline.append({"type": "private", "access": tier})
        else:
            pub_timeline.append(tl_item)

    pub["timeline"] = pub_timeline
    return pub, patches


def strip_private_blocks_thought(thought):
    """Strip private content blocks and downloads from a thought, returning (public_thought, patches_by_tier)."""
    patches = {}  # tier -> {"content": [], "downloads": []}
    pub = json.loads(json.dumps(thought))  # deep copy
    pub_content = []

    for block in pub.get("content", []):
        tier = block.get("access")
        if tier:
            patches.setdefault(tier, {"content": [], "downloads": []})
            patches[tier]["content"].append(block)
            pub_content.append({"type": "private", "access": tier})
        else:
            pub_content.append(block)

    pub["content"] = pub_content

    # Strip private downloads
    pub_downloads = []
    for dl in pub.get("downloads", []):
        tier = dl.get("access")
        if tier:
            patches.setdefault(tier, {"content": [], "downloads": []})
            patches[tier]["downloads"].append(dl)
            pub_downloads.append({"type": "private", "access": tier, "name": dl.get("name", "")})
        else:
            pub_downloads.append(dl)

    pub["downloads"] = pub_downloads
    return pub, patches


@app.route("/api/build", methods=["POST"])
def build():
    m = load_manifest()

    public_projects = []
    public_thoughts = []
    # private_data[tier] = {"items": [...full items...], "patches": {item_id: {...}}}
    private_data = {}
    private_count = 0

    for p in m.get("projects", []):
        fp = CONTENT / p
        if not fp.exists():
            continue
        proj = json.loads(fp.read_text())
        if proj.get("access"):
            # Fully private project
            tier = proj["access"]
            public_projects.append(make_private_stub(proj, "project"))
            private_data.setdefault(tier, {"items": [], "patches": {}})
            private_data[tier]["items"].append(proj)
            private_count += 1
        else:
            # Check for private blocks within
            pub_proj, patches = strip_private_blocks_project(proj)
            if patches:
                tiers = list(patches.keys())
                pub_proj["privateAccess"] = tiers
                for tier, patch in patches.items():
                    private_data.setdefault(tier, {"items": [], "patches": {}})
                    private_data[tier]["patches"][proj["id"]] = patch
                private_count += 1
            public_projects.append(pub_proj)

    for t in m.get("thoughts", []):
        fp = CONTENT / t
        if not fp.exists():
            continue
        thought = json.loads(fp.read_text())
        if thought.get("access"):
            # Fully private thought
            tier = thought["access"]
            public_thoughts.append(make_private_stub(thought, "thought"))
            private_data.setdefault(tier, {"items": [], "patches": {}})
            private_data[tier]["items"].append(thought)
            private_count += 1
        else:
            # Check for private blocks within
            pub_thought, patches = strip_private_blocks_thought(thought)
            if patches:
                tiers = list(patches.keys())
                pub_thought["privateAccess"] = tiers
                for tier, patch in patches.items():
                    private_data.setdefault(tier, {"items": [], "patches": {}})
                    private_data[tier]["patches"][thought["id"]] = patch
                private_count += 1
            public_thoughts.append(pub_thought)

    DIST.mkdir(exist_ok=True)

    # Copy media files to dist
    if MEDIA.exists():
        dist_media = DIST / "content" / "media"
        dist_media.mkdir(parents=True, exist_ok=True)
        for f in MEDIA.iterdir():
            if f.is_file():
                shutil.copy2(f, dist_media / f.name)

    # Resolve download URLs
    # Public downloads go to dist/, private downloads served via /dl/ function from R2
    dist_dl = DIST / "content" / "downloads"
    dist_dl.mkdir(parents=True, exist_ok=True)
    private_files = []  # list of local filenames to upload to R2

    for thought in public_thoughts:
        for dl in thought.get("downloads", []):
            if dl.get("type") == "private":
                continue
            if dl.get("file"):
                src = DOWNLOADS / dl["file"]
                if src.exists():
                    shutil.copy2(src, dist_dl / dl["file"])
                dl["url"] = f"content/downloads/{dl['file']}"

    for tier_data in private_data.values():
        for item in tier_data.get("items", []):
            for dl in item.get("downloads", []):
                if dl.get("file"):
                    dl["url"] = f"dl/{dl['file']}"
                    if dl["file"] not in private_files:
                        private_files.append(dl["file"])
        for patch in tier_data.get("patches", {}).values():
            for dl in patch.get("downloads", []):
                if dl.get("file"):
                    dl["url"] = f"dl/{dl['file']}"
                    if dl["file"] not in private_files:
                        private_files.append(dl["file"])

    # Bake public data into dist/index.html
    site_data = json.dumps(
        {"projects": public_projects, "thoughts": public_thoughts},
        indent=2,
    )
    html = INDEX_HTML.read_text()
    pattern = r"(<!--SITE_DATA_START-->\s*<script id=\"siteData\" type=\"application/json\">).*?(</script>\s*<!--SITE_DATA_END-->)"
    replacement = rf"\g<1>\n{site_data}\n\g<2>"
    (DIST / "index.html").write_text(re.sub(pattern, replacement, html, flags=re.DOTALL))

    # Write private content file (served by worker, not deployed publicly)
    (CONTENT / "private.json").write_text(json.dumps(private_data, indent=2))

    return jsonify({
        "ok": True,
        "projects": len(public_projects),
        "thoughts": len(public_thoughts),
        "private_count": private_count,
        "private_files": private_files,
    })


@app.route("/api/private-content", methods=["GET"])
def get_private_content():
    pf = CONTENT / "private.json"
    if pf.exists():
        return app.response_class(pf.read_text(), mimetype="application/json")
    return jsonify({"projects": [], "thoughts": []})


# ---------------------------------------------------------------------------
# AI Agent endpoint: accepts natural-language-ish payloads
# ---------------------------------------------------------------------------

@app.route("/api/ai/thought", methods=["POST"])
def ai_create_thought():
    """
    Simplified endpoint for AI agents.
    Accepts: { title, body, tags[], blocks[], downloads[], links[] }
    blocks: [{ type: "text"|"heading"|"subheading"|"image"|"code", ... }]
    """
    data = request.json
    today = date.today().isoformat()

    thought = {
        "id": f"thought-{today}-{uuid.uuid4().hex[:6]}",
        "date": data.get("date", today),
        "title": data.get("title", "Untitled"),
        "body": data.get("body", ""),
        "tags": data.get("tags", []),
        "links": data.get("links", []),
        "downloads": data.get("downloads", []),
        "content": [],
    }

    # Accept either 'content' or 'blocks'
    blocks = data.get("content") or data.get("blocks") or []
    for b in blocks:
        if isinstance(b, str):
            thought["content"].append({"type": "text", "value": b})
        elif isinstance(b, dict):
            thought["content"].append(b)

    # If no content but body exists, use body as first block
    if not thought["content"] and thought["body"]:
        thought["content"].append({"type": "text", "value": thought["body"]})

    # Auto body from first text
    if not thought["body"] and thought["content"]:
        for block in thought["content"]:
            if block.get("type") == "text":
                thought["body"] = block["value"][:200]
                break

    rel = f"thoughts/{thought['id']}.json"
    fp = CONTENT / rel
    fp.write_text(json.dumps(thought, indent=2))

    m = load_manifest()
    m.setdefault("thoughts", []).append(rel)
    save_manifest(m)

    return jsonify(thought), 201


@app.route("/api/ai/project", methods=["POST"])
def ai_create_project():
    """
    Simplified endpoint for AI agents.
    Accepts: { name, desc, image, github, releases[] }
    Each release: { version, date, entries: [{ type, title, body }] }
    """
    data = request.json
    pid = data.get("id") or data.get("name", "project").lower().replace(" ", "-")

    proj = {
        "id": pid,
        "name": data.get("name", pid),
        "desc": data.get("desc", ""),
        "image": data.get("image", ""),
        "github": data.get("github", ""),
        "latestRelease": data.get("latestRelease", ""),
        "latestVersion": "",
        "updated": date.today().isoformat(),
        "timeline": [],
    }

    for rel in data.get("releases", []):
        entry = {
            "type": "release",
            "version": rel.get("version", "v0.1.0"),
            "date": rel.get("date", date.today().isoformat()),
            "entries": rel.get("entries", []),
        }
        proj["timeline"].append(entry)
        proj["latestVersion"] = entry["version"]
        proj["updated"] = entry["date"]

    rel_path = f"projects/{pid}.json"
    fp = CONTENT / rel_path
    fp.write_text(json.dumps(proj, indent=2))

    m = load_manifest()
    if rel_path not in m.get("projects", []):
        m.setdefault("projects", []).append(rel_path)
        save_manifest(m)

    return jsonify(proj), 201


# ---------------------------------------------------------------------------
# Self-update from public repo
# ---------------------------------------------------------------------------

UPSTREAM_REPO = ""  # e.g. "https://github.com/yourname/changelog"

# Framework files that get overwritten on update (never touches content/, dist/, wrangler.toml)
FRAMEWORK_FILES = [
    "index.html",
    "manager/app.py",
    "manager/editor.html",
    "manager/requirements.txt",
    "functions/_shared.js",
    "functions/chat.js",
    "functions/auth.js",
    "functions/private.js",
    "functions/admin/invites.js",
    "functions/admin/rewrite.js",
    "functions/admin/private.js",
    "functions/admin/upload.js",
    "functions/dl/[filename].js",
]


@app.route("/api/update/check", methods=["GET"])
def update_check():
    if not UPSTREAM_REPO:
        return jsonify({"error": "no upstream repo configured"}), 400
    repo_path = UPSTREAM_REPO.rstrip("/").split("github.com/")[-1]
    try:
        import urllib.request
        url = f"https://api.github.com/repos/{repo_path}/commits/main"
        req = urllib.request.Request(url, headers={"User-Agent": "changelog-manager"})
        with urllib.request.urlopen(req) as r:
            data = json.loads(r.read())
        return jsonify({
            "latest_sha": data["sha"][:8],
            "latest_date": data["commit"]["committer"]["date"],
            "latest_message": data["commit"]["message"].split("\n")[0],
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/update", methods=["POST"])
def update():
    if not UPSTREAM_REPO:
        return jsonify({"error": "no upstream repo configured"}), 400
    repo_path = UPSTREAM_REPO.rstrip("/").split("github.com/")[-1]
    import tempfile
    import urllib.request
    import zipfile

    try:
        # Download latest main branch as zip
        url = f"https://github.com/{repo_path}/archive/refs/heads/main.zip"
        req = urllib.request.Request(url, headers={"User-Agent": "changelog-manager"})
        with urllib.request.urlopen(req) as r:
            zip_data = r.read()

        updated = []
        with tempfile.TemporaryDirectory() as tmp:
            zip_path = Path(tmp) / "repo.zip"
            zip_path.write_bytes(zip_data)
            with zipfile.ZipFile(zip_path) as zf:
                zf.extractall(tmp)
            # Find extracted root (e.g. "changelog-main/")
            extracted = [d for d in Path(tmp).iterdir() if d.is_dir() and d.name != "__MACOSX"]
            if not extracted:
                return jsonify({"error": "empty archive"}), 500
            root = extracted[0]

            for rel in FRAMEWORK_FILES:
                src = root / rel
                dst = BASE / rel
                if src.exists():
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst)
                    updated.append(rel)

        return jsonify({"ok": True, "updated": updated, "restart_required": "manager/app.py" in updated})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ---------------------------------------------------------------------------
# Serve the editor UI
# ---------------------------------------------------------------------------

@app.route("/")
def editor():
    return send_from_directory(Path(__file__).parent, "editor.html")


if __name__ == "__main__":
    print(f"  Content dir: {CONTENT}")
    print(f"  Index file:  {INDEX_HTML}")
    print(f"  Editor:      http://localhost:5111")
    print(f"  API base:    http://localhost:5111/api")
    app.run(host="0.0.0.0", port=5111, debug=True)
