import threading

from flask import Flask, render_template_string
from werkzeug.serving import make_server

ARTICLE = (
    "Quarterly infrastructure report. Latency dropped across all regions after the cache rollout, "
    "while error rates stayed flat. The platform team attributes the gain to connection pooling "
    "and a smaller payload size on the search endpoints. Follow-up work covers autoscaling limits. "
) * 2

SHELL = """
<!doctype html>
<html>
<head><title>{{ title }}</title></head>
<body>
<nav>Home Pricing Docs</nav>
<main><div id="root"></div></main>
<footer>All rights reserved</footer>
<script>
  const body = {{ body|tojson }};
  setTimeout(function () {
    document.getElementById("root").innerHTML =
      "<article><h1>Report 42</h1><p>" + body + "</p><a href='/reports/42'>Full report</a></article>";
  }, {{ delay }});
</script>
</body>
</html>
"""

CONSENT = """
<!doctype html>
<html>
<head><title>Consent gate</title></head>
<body>
<div id="banner"><p>We use cookies.</p><button id="accept-all">Accept all</button></div>
<main id="content"></main>
<script>
  const body = {{ body|tojson }};
  document.getElementById("accept-all").addEventListener("click", function () {
    document.getElementById("banner").remove();
    document.getElementById("content").innerHTML = "<article><p>" + body + "</p></article>";
  });
</script>
</body>
</html>
"""

STATIC = """
<!doctype html>
<html>
<head><title>Static page</title></head>
<body><article><h1>Static report</h1><p>{{ body }}</p><a href="/reports/7">Details</a></article></body>
</html>
"""


def create_app():
    app = Flask(__name__)

    @app.get("/static-page")
    def static_page():
        return render_template_string(STATIC, body=ARTICLE)

    @app.get("/dynamic")
    def dynamic():
        return render_template_string(SHELL, title="Dynamic report", body=ARTICLE, delay=600)

    @app.get("/consent")
    def consent():
        return render_template_string(CONSENT, body=ARTICLE)

    return app


class FixtureServer(threading.Thread):
    def __init__(self, app):
        super().__init__(daemon=True)
        self._server = make_server("127.0.0.1", 0, app, threaded=True)
        self.port = self._server.server_port

    @property
    def base_url(self):
        return f"http://127.0.0.1:{self.port}"

    def run(self):
        self._server.serve_forever()

    def stop(self):
        self._server.shutdown()