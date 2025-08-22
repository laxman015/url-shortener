from flask import Flask, request, redirect, render_template_string, abort
import string
import random
from collections import deque
from urllib.parse import urlparse

app = Flask(__name__)

# In-memory storage for shortened URLs
url_map = {}
recent_links = deque(maxlen=10)

# Template for the home page
HOME_PAGE = '''
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>URL Shortener</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    :root {
      --bg: #0f172a;
      --card: #111827;
      --text: #e5e7eb;
      --muted: #9ca3af;
      --primary: #4f46e5;
      --primary-hover: #4338ca;
      --accent: #22d3ee;
      --danger: #ef4444;
      --shadow: 0 10px 25px rgba(0,0,0,0.35);
      --radius: 14px;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      display: grid;
      place-items: center;
      background: radial-gradient(1200px 600px at 20% 10%, #1f2937, transparent),
                  radial-gradient(1200px 600px at 80% 0%, #0ea5e9, transparent),
                  linear-gradient(180deg, #0b1020, #0f172a);
      color: var(--text);
      font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial, "Apple Color Emoji", "Segoe UI Emoji";
      padding: 32px 16px;
    }
    .card {
      width: 100%;
      max-width: 880px;
      background: linear-gradient(180deg, rgba(255,255,255,0.04), rgba(255,255,255,0.02));
      border: 1px solid rgba(255,255,255,0.08);
      border-radius: var(--radius);
      backdrop-filter: blur(10px);
      box-shadow: var(--shadow);
      overflow: hidden;
    }
    .header {
      padding: 28px 28px 16px;
      display: flex;
      align-items: center;
      gap: 12px;
      border-bottom: 1px solid rgba(255,255,255,0.06);
    }
    .logo {
      width: 40px; height: 40px;
      display: grid; place-items: center;
      border-radius: 12px;
      background: radial-gradient(circle at 30% 30%, var(--accent), #60a5fa);
      color: #0b1020;
      font-weight: 800;
      letter-spacing: -0.02em;
    }
    .title-wrap { display: grid; gap: 4px; }
    h1 {
      margin: 0;
      font-size: 22px;
      letter-spacing: -0.02em;
    }
    .subtitle {
      margin: 0;
      color: var(--muted);
      font-size: 14px;
    }
    form {
      padding: 20px 28px 28px;
      display: grid;
      gap: 14px;
    }
    .input-row {
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 12px;
    }
    input[type="url"] {
      width: 100%;
      padding: 14px 16px;
      border-radius: 10px;
      border: 1px solid rgba(255,255,255,0.12);
      background: rgba(17,24,39,0.65);
      color: var(--text);
      outline: none;
      transition: border-color .2s, box-shadow .2s, background .2s;
    }
    input[type="url"]::placeholder { color: #94a3b8; }
    input[type="url"]:focus {
      border-color: rgba(79,70,229,0.6);
      box-shadow: 0 0 0 4px rgba(79,70,229,0.2);
      background: rgba(17,24,39,0.85);
    }
    .btn {
      padding: 14px 18px;
      border: none;
      border-radius: 10px;
      background: linear-gradient(180deg, var(--primary), var(--primary-hover));
      color: white;
      font-weight: 600;
      cursor: pointer;
      transition: transform .06s ease, filter .2s ease;
      white-space: nowrap;
    }
    .btn:hover { filter: brightness(1.05); }
    .btn:active { transform: translateY(1px); }
    .result {
      margin: 0 28px 16px;
      padding: 16px;
      border-radius: 10px;
      background: rgba(16,185,129,0.08);
      border: 1px solid rgba(16,185,129,0.25);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }
    .result a {
      color: #34d399;
      text-decoration: none;
      word-break: break-all;
    }
    .copy {
      padding: 10px 12px;
      border-radius: 8px;
      background: rgba(52,211,153,0.12);
      color: #a7f3d0;
      border: 1px solid rgba(52,211,153,0.25);
      cursor: pointer;
      font-weight: 600;
    }
    .footer {
      padding: 14px 20px;
      text-align: center;
      color: var(--muted);
      font-size: 12px;
    }
    .section {
      padding: 0 28px 28px;
    }
    .section h2 {
      margin: 8px 0 12px 0;
      font-size: 16px;
      color: var(--muted);
      font-weight: 600;
      letter-spacing: 0.02em;
    }
    .recent-list {
      display: grid;
      gap: 10px;
    }
    .recent-item {
      display: grid;
      grid-template-columns: 1fr auto auto;
      align-items: center;
      gap: 12px;
      padding: 12px 14px;
      border-radius: 10px;
      background: rgba(255,255,255,0.04);
      border: 1px solid rgba(255,255,255,0.06);
    }
    .recent-link { word-break: break-all; }
    .domain {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 8px 10px;
      border-radius: 8px;
      background: rgba(255,255,255,0.04);
      border: 1px solid rgba(255,255,255,0.06);
      color: #cbd5e1;
      font-size: 13px;
      white-space: nowrap;
    }
    .favicon { width: 16px; height: 16px; border-radius: 4px; }
    @media (max-width: 720px) {
      .recent-item { grid-template-columns: 1fr; }
    }
    @media (max-width: 560px) {
      .input-row { grid-template-columns: 1fr; }
      .btn { width: 100%; }
    }
  </style>
  <link rel="preconnect" href="https://www.google.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <meta name="color-scheme" content="dark light">
  <meta name="description" content="Simple, fast URL shortener">
</head>
<body>
  <div class="card">
    <div class="header">
      <div class="logo">U</div>
      <div class="title-wrap">
        <h1>URL Shortener</h1>
        <p class="subtitle">Paste a long link and get a clean, short URL.</p>
      </div>
    </div>

    <form method="post" action="/shorten" autocomplete="off">
      <div class="input-row">
        <input type="url" name="url" required placeholder="https://example.com/very/long/link..." />
        <button class="btn" type="submit">Shorten URL</button>
      </div>
    </form>

    {% if short_url %}
      <div class="result">
        <div>
          Shortened URL:
          <a id="shortLink" href="{{ short_url }}" target="_blank" rel="noopener" class="recent-link">{{ short_url }}</a>
        </div>
        <button class="copy" onclick="copyLink()">Copy</button>
      </div>
    {% endif %}

    <div class="section">
      <h2>Recent links</h2>
      {% if recent and recent|length > 0 %}
        <div class="recent-list">
          {% for item in recent %}
            <div class="recent-item">
              <a class="recent-link" href="{{ item.short_url }}" target="_blank" rel="noopener">{{ item.short_url }}</a>
              <span class="domain">
                <img class="favicon" src="https://www.google.com/s2/favicons?domain={{ item.domain }}&sz=32" alt="" />
                {{ item.domain }}
              </span>
              <a class="btn" style="padding: 8px 12px; font-weight:600;" href="{{ item.short_url }}" target="_blank" rel="noopener">Open</a>
            </div>
          {% endfor %}
        </div>
      {% else %}
        <p class="subtitle">No links yet. Shorten your first URL above.</p>
      {% endif %}
    </div>

    <div class="footer">
      Made with Flask • No tracking • Instant redirects
    </div>
  </div>

  <script>
    function copyLink() {
      const el = document.getElementById('shortLink');
      if (!el) return;
      const text = el.href;
      navigator.clipboard?.writeText(text).then(() => {
        const btns = document.getElementsByClassName('copy');
        if (btns[0]) {
          const prev = btns[0].textContent;
          btns[0].textContent = 'Copied!';
          setTimeout(() => btns[0].textContent = prev, 1200);
        }
      });
    }
  </script>
</body>
</html>
'''

# Generate a random short code
def generate_short_code(length=6):
    chars = string.ascii_letters + string.digits
    return ''.join(random.choices(chars, k=length))

@app.route('/', methods=['GET'])
def home():
    return render_template_string(HOME_PAGE, short_url=None, recent=list(recent_links))

@app.route('/shorten', methods=['POST'])
def shorten_url():
    original_url = request.form['url']
    short_code = generate_short_code()
    while short_code in url_map:
        short_code = generate_short_code()
    url_map[short_code] = original_url
    short_url = request.host_url + short_code
    # Extract domain for display
    try:
        parsed = urlparse(original_url)
        domain = parsed.netloc or parsed.path
    except Exception:
        domain = original_url
    recent_links.appendleft({
        'short_url': short_url,
        'domain': domain,
        'original_url': original_url,
    })
    return render_template_string(HOME_PAGE, short_url=short_url, recent=list(recent_links))

@app.route('/<short_code>')
def redirect_short_url(short_code):
    url = url_map.get(short_code)
    if url:
        return redirect(url)
    else:
        abort(404)

if __name__ == '__main__':
    app.run(debug=True) 