"""MINI (Ibrahim 2026-12-03): Manar on the Mac mini through Tailscale — three ways in, told apart by the port.

  local   (8802 here 18802)  this computer: keys and the first account
  tailnet (serve)            the admin from Ibrahim's / the staff's devices — never «this computer»
  public  (funnel)           visitors from anywhere — the admin is not served at all
Part 1 uses the Flask test client with SERVER_PORT set as the server would; part 2 starts the real waitress server
on three free ports and asks it over HTTP."""
import os, sys, json, socket, subprocess, time, urllib.request, urllib.error
sys.path.insert(0, os.getcwd())


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


LOCAL, TAILNET, PUBLIC = free_port(), free_port(), free_port()
os.environ["LIBRARY_KEEPER_PORT"] = str(LOCAL)
os.environ["LIBRARY_KEEPER_TAILNET_PORT"] = str(TAILNET)
os.environ["LIBRARY_KEEPER_PUBLIC_PORT"] = str(PUBLIC)
import auth, app as A

P = F = 0
def ok(cond, msg):
    global P, F
    print(("PASS " if cond else "FAIL ") + msg); P += bool(cond); F += (not cond)


def env(port, addr="127.0.0.1"):
    # the test client sets SERVER_PORT from base_url (environ_base cannot override it)
    return {"base_url": f"http://localhost:{port}", "environ_base": {"REMOTE_ADDR": addr}}


ok(A.PUBLIC_PORT == PUBLIC and A.TAILNET_PORT == TAILNET, "ports read from the environment")
c = A.app.test_client()
pub, tail, loc = env(PUBLIC), env(TAILNET), env(LOCAL)

# ---- public (funnel): visitors only
ok(c.get("/", **pub).status_code == 200, "public: the visitor page opens")
ok(c.get("/api/books", **pub).status_code == 200, "public: the visitor book list opens")
ok(c.post("/api/recommend", json={"query": "رواية"}, **pub).status_code == 200, "public: recommendations work")
ok(c.get("/admin", **pub).status_code == 404, "public: /admin is not served")
ok(c.get("/admin/", **pub).status_code == 404, "public: /admin/ is not served")
for path in ("/api/admin/session", "/api/admin/catalog", "/api/admin/llm"):
    ok(c.get(path, **pub).status_code == 404, f"public: {path} is not served")
ok(c.post("/api/admin/login", json={"username": "x", "password": "y"}, **pub).status_code == 404,
   "public: no sign-in from the internet")
ok(c.post("/api/admin/setup", json={"username": "boss", "name": "x", "password": "Strong-pass-9"},
          **pub).status_code == 404, "public: no first account from the internet")
ok(c.patch("/api/books/1", json={"price": 1}, **pub).status_code == 404, "public: no book edits")

# ---- tailnet (serve): the admin, but never «this computer»
s = c.get("/api/admin/session", **tail)
ok(s.status_code == 401 and s.get_json().get("setup_allowed") is False, "tailnet: admin reachable, setup not allowed")
ok(c.get("/admin", **tail).status_code == 200, "tailnet: the admin page opens")
r = c.post("/api/admin/setup", json={"username": "boss", "name": "إبراهيم", "password": "Strong-pass-9"}, **tail)
ok(r.status_code == 403, "tailnet: the first account only from this computer (every Tailscale request is 127.0.0.1)")

# ---- local (this computer)
s = c.get("/api/admin/session", **loc)
ok(s.status_code == 401 and s.get_json().get("setup_allowed") is True, "local: setup allowed")
r = c.post("/api/admin/setup", json={"username": "boss", "name": "إبراهيم", "password": "Strong-pass-9"}, **loc)
ok(r.status_code == 200, "local: first account created")

# signed in through the tailnet: the admin works, keys stay local-only
t = A.app.test_client()
r = t.post("/api/admin/login", json={"username": "boss", "password": "Strong-pass-9"}, **tail)
ok(r.status_code == 200, "tailnet: sign-in works")
h = {"X-CSRF-Token": r.get_json()["csrf"]}
ok(t.get("/api/admin/catalog", **tail).status_code == 200, "tailnet: signed-in manager reads the catalog")
r = t.post("/api/admin/llm/key", json={"provider": "openai", "key": "sk-test"}, headers=h, **tail)
ok(r.status_code == 403, "tailnet: saving a key stays this-computer-only")
ok(t.get("/api/admin/catalog", **pub).status_code == 404, "public: a signed-in session still gets no admin")

# ---- the developer account: keys and addresses from his own devices through the tailnet (remote support)
dev = A.app.test_client()
auth.create_user("ibrahim-dev", "إبراهيم", "manager", "Developer-pass-1")
import models
con = models.get_connection(); con.execute("UPDATE staff_users SET role='developer' WHERE username='ibrahim-dev'"); con.commit(); con.close()
r = dev.post("/api/admin/login", json={"username": "ibrahim-dev", "password": "Developer-pass-1"}, **tail)
dh = {"X-CSRF-Token": r.get_json()["csrf"]}
r = dev.post("/api/admin/llm/key", json={"provider": "openai", "key": "sk-test-" + "a" * 40}, headers=dh, **tail)
ok(r.status_code == 200, "tailnet: the developer saves a key remotely")
r = dev.post("/api/admin/llm/key", json={"provider": "openai", "key": ""}, headers=dh, **tail)
ok(r.status_code == 200, "tailnet: the developer removes it again")
r = dev.post("/api/admin/llm/endpoint", json={"provider": "ollama", "url": "http://127.0.0.1:11434"}, headers=dh, **tail)
ok(r.status_code == 200, "tailnet: the developer changes a model address remotely")
r = t.post("/api/admin/llm/endpoint", json={"provider": "ollama", "url": "http://127.0.0.1:11434"}, headers=h, **tail)
ok(r.status_code == 403, "tailnet: a manager cannot change addresses remotely")
r = dev.post("/api/admin/llm/key", json={"provider": "openai", "key": "sk-test-" + "b" * 40}, headers=dh, **pub)
ok(r.status_code == 404, "public: not even the developer gets the admin")

# ---- the visitor's own address
with A.app.test_request_context("/", **pub, headers={"X-Forwarded-For": "9.9.9.9, 203.0.113.7"}):
    ok(A.client_addr() == "203.0.113.7", "public: the address Tailscale added last (a written one is ignored)")
with A.app.test_request_context("/", **pub):
    ok(A.client_addr() == "127.0.0.1", "public without the header: the socket address")
with A.app.test_request_context("/", **env(LOCAL, "192.168.1.9"), headers={"X-Forwarded-For": "203.0.113.7"}):
    ok(A.client_addr() == "192.168.1.9", "local: a sent header is never trusted")
with A.app.test_request_context("/", **env(TAILNET), headers={"X-Forwarded-For": "100.64.0.5"}):
    ok(A.client_addr() == "100.64.0.5" and not A._is_local_request(), "tailnet: own address, not this computer")
with A.app.test_request_context("/", **loc):
    ok(A._is_local_request() and A.entry_kind() == "local", "local port from 127.0.0.1 is this computer")

# sign-in throttling counts the real visitor, not 127.0.0.1 for everyone
for _ in range(6):
    A.app.test_client().post("/api/admin/login", json={"username": "nobody", "password": "bad"},
                             **tail, headers={"X-Forwarded-For": "100.64.0.66"})
r = A.app.test_client().post("/api/admin/login", json={"username": "boss", "password": "Strong-pass-9"},
                             **tail, headers={"X-Forwarded-For": "100.64.0.77"})
ok(r.status_code == 200, "a locked address through the tailnet does not lock another device")

# ---- one port cannot be both
src = open(A.__file__, encoding="utf-8").read()
ok("TAILNET_PORT = None" in src, "a port set as both tailnet and public stays public")

# ---- part 2: the real waitress server
envp = dict(os.environ, LIBRARY_KEEPER_PUBLIC_URL="https://manar-test.example.ts.net", PYTHONUTF8="1")
proc = subprocess.Popen([sys.executable, "app.py"], cwd=os.getcwd(), env=envp,
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def status(port, path):
    try:
        return urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=10).status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return None


def status_at(host, port):
    try:
        return urllib.request.urlopen(f"http://{host}:{port}/", timeout=3).status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return None


try:
    t0 = time.time()
    while time.time() - t0 < 120 and status(PUBLIC, "/") is None:
        if proc.poll() is not None:
            break
        time.sleep(1)
    ok(status(PUBLIC, "/") == 200, "waitress: visitors on the public port")
    ok(status(PUBLIC, "/admin") == 404 and status(PUBLIC, "/api/admin/session") == 404, "waitress: no admin on the public port")
    ok(status(TAILNET, "/admin") == 200 and status(TAILNET, "/api/admin/session") == 401, "waitress: admin on the tailnet port")
    ok(status(LOCAL, "/admin") == 200, "waitress: admin on the local port")
    try:
        body = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{TAILNET}/api/admin/session", timeout=10).read())
    except urllib.error.HTTPError as e:
        body = json.loads(e.read())
    ok(body.get("setup_allowed") is False, "waitress: the tailnet port is not «this computer»")
    try:
        body = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{LOCAL}/api/admin/session", timeout=10).read())
    except urllib.error.HTTPError as e:
        body = json.loads(e.read())
    ok("setup_allowed" in body, "waitress: the local port answers the session")
    lan = None
    try:
        lan = A.lan_address()
    except Exception:
        pass
    if lan and not lan.startswith("127."):
        ok(status_at(lan, PUBLIC) is None, f"waitress: nothing listens on the Wi-Fi address {lan}")
    else:
        print("(no Wi-Fi address on this computer: the Wi-Fi check is skipped)")
finally:
    proc.terminate()
    try:
        out = proc.communicate(timeout=15)[0]
    except subprocess.TimeoutExpired:
        proc.kill(); out = proc.communicate()[0]
ok("Manar server - public" in out and "Manar server - tailnet" in out, "waitress: both Tailscale ports announced")
ok("visitors (QR): https://manar-test.example.ts.net" in out, "waitress: the visitors' address is printed")
print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
