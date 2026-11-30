"""Rauchtest für Start (Playwright, Chromium). GitHub wird nachgebildet, sonstiges Netz ist gesperrt.

Aufruf:  python3 tests/smoke.py [Pfad/zu/projekt.html]
Das Projekt (Standard: eine kleine Testseite) wird als Inhalt von life-os.html im Repo 'lifeos' ausgeliefert.
"""
import functools, http.server, json, pathlib, re, sys, threading
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent.parent
APP = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8") if len(sys.argv) > 1 else """<!doctype html><title>T</title>
<nav><a href="#a">A</a> <a href="#b" id="tob">B</a> <a href="https://example.com/x" id="ext">raus</a></nav><main id="view"></main>
<script>function r(){document.getElementById('view').innerHTML='<h1>Bereich '+(location.hash||'#a')+'</h1><button data-act="go">Los</button><p>Text</p>';}
addEventListener('hashchange',r);r();localStorage.setItem('app-ok','1');</script>"""

class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=str(HERE)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_address[1]}/index.html"

issues, comments, calls = [], {}, []
def gh(route):
    req = route.request; u = req.url.split("api.github.com", 1)[1]; m = req.method
    calls.append((m, u))
    def js(o, st=200): route.fulfill(status=st, content_type="application/json", body=json.dumps(o))
    if req.headers.get("authorization") != "Bearer good": return js({"message": "Bad credentials"}, 401)
    if u == "/user": return js({"login": "jens"})
    if u.startswith("/user/repos"): return js([{"full_name": "jens/lifeos", "name": "lifeos", "owner": {"login": "jens"}}])
    if u == "/repos/jens/lifeos/contents/":
        return js([{"type": "file", "name": "life-os.html", "path": "life-os.html"}, {"type": "file", "name": "index.html", "path": "index.html"}, {"type": "file", "name": "README.md", "path": "README.md"}])
    if u.startswith("/repos/jens/lifeos/contents/life-os.html"):
        body = APP if "ref=" not in u else APP.replace("Bereich", "Zweig")
        return route.fulfill(status=200, content_type="text/plain", body=body, headers={"ETag": '"e1"', "Access-Control-Expose-Headers": "ETag"})
    if u == "/repos/jens/lifeos": return js({"default_branch": "main"})
    if u.startswith("/repos/jens/lifeos/branches"): return js([{"name": "main"}, {"name": "claude/test"}])
    if u.startswith("/repos/jens/lifeos/issues") and m == "GET" and "/comments" not in u:
        return js([i for i in issues if i["state"] == "open"])
    if u == "/repos/jens/lifeos/issues" and m == "POST":
        b = json.loads(req.post_data); n = len(issues) + 1
        i = {"number": n, "title": b["title"], "body": b["body"], "state": "open", "comments": 0, "html_url": f"https://github.com/jens/lifeos/issues/{n}", "labels": b.get("labels")}
        issues.append(i); return js(i, 201)
    mm = re.match(r"/repos/jens/lifeos/issues/(\d+)(/comments)?", u)
    if mm:
        n = int(mm.group(1))
        if mm.group(2) and m == "GET": return js(comments.get(n, []))
        if mm.group(2) and m == "POST":
            c = {"user": {"login": "jens"}, "created_at": "2026-11-29T20:00:00Z", "body": json.loads(req.post_data)["body"]}
            comments.setdefault(n, []).append(c); return js(c, 201)
        if m == "PATCH":
            for i in issues:
                if i["number"] == n: i["state"] = "closed"
            return js({})
    return js({"message": "Not Found"}, 404)

fails = []
def check(name, ok, info=""):
    print(("ok   " if ok else "FAIL ") + name + ((" | " + str(info)) if info and not ok else ""))
    if not ok: fails.append(name)

def frame(pg): return pg.frame_locator("#frame")

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/opt/pw-browsers/chromium") if pathlib.Path("/opt/pw-browsers/chromium").exists() else p.chromium.launch()
    for vp_name, vp in [("rechner", {"width": 1280, "height": 860}), ("handy", {"width": 390, "height": 844})]:
        issues.clear(); comments.clear()
        ctx = b.new_context(viewport=vp, has_touch=vp_name == "handy")
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        popups = []
        ctx.on("page", lambda np: popups.append(np.url))
        net = {"on": True}
        def router(r):
            u = r.request.url
            if u.startswith("http://127.0.0.1"): return r.continue_()
            if u.startswith("https://api.github.com/") and net["on"]: return gh(r)
            return r.abort()
        pg.route("**/*", router)
        pg.goto(URL); pg.wait_for_selector("#tokform")
        pg.fill("#tok", "bad"); pg.click("#tokform button"); pg.wait_for_selector(".msg.err")
        check(f"{vp_name}: falscher Schlüssel abgelehnt", "nicht angenommen" in pg.inner_text(".msg"))
        pg.fill("#tok", "good"); pg.click("#tokform button"); pg.wait_for_selector(".tile")
        check(f"{vp_name}: Projekte gefunden (ohne index.html, ohne README)", pg.locator(".tile").count() == 1 and "Life os" in pg.inner_text(".tile"), pg.inner_text(".tiles"))
        check(f"{vp_name}: kein seitliches Scrollen (Start)", pg.evaluate("document.documentElement.scrollWidth<=innerWidth"))
        pg.click(".tile"); pg.wait_for_selector("#frame")
        fr = frame(pg); fr.locator("h1").wait_for()
        check(f"{vp_name}: Projekt startet", "Bereich #a" in fr.locator("h1").inner_text())
        check(f"{vp_name}: Projekt speichert in localStorage", pg.evaluate("localStorage.getItem('app-ok')") == "1")
        fr.locator("#tob").click(); pg.wait_for_timeout(150)
        check(f"{vp_name}: Bereichswechsel im Projekt", "Bereich #b" in fr.locator("h1").inner_text())
        with ctx.expect_page(timeout=5000):
            fr.locator("#ext").click()
        pg.wait_for_timeout(200)
        check(f"{vp_name}: Link nach außen öffnet neues Fenster", len(popups) == 1 and "Bereich #b" in fr.locator("h1").inner_text(), popups)
        check(f"{vp_name}: kein seitliches Scrollen (Projekt)", pg.evaluate("document.documentElement.scrollWidth<=innerWidth"))
        check(f"{vp_name}: Leiste hat Artifact-Knopf", pg.get_attribute('.bar a[aria-label="Als Artifact öffnen"]', "href") == "https://claude.ai/artifact/7hJr3GfG84YrsDuvvf88FN")
        check(f"{vp_name}: Leiste passt in die Breite", pg.evaluate("[...document.querySelectorAll('.bar > *')].every(e=>e.getBoundingClientRect().right<=innerWidth+1) && document.querySelector('.bar .name').getBoundingClientRect().width>60"))
        # Kommentar an ein Element
        pg.click('[data-act="cmode"]'); pg.wait_for_selector(".hint")
        fr.locator('[data-act="go"]').click(); pg.wait_for_selector("#ctext")
        check(f"{vp_name}: Klick im Kommentarmodus löst keine Aktion aus", "Los" in pg.inner_text(".sheet .quote"))
        pg.fill("#ctext", "Knopf größer machen"); pg.click("#cform button"); pg.wait_for_selector(".pin")
        i = issues[0]
        check(f"{vp_name}: Issue angelegt mit Anker", i["title"] == "Kommentar: Knopf größer machen" and '"hash":"#b"' in i["body"] and 'data-act=\\"go\\"' in i["body"] and i["labels"] == ["kommentar"], i["body"][-200:])
        check(f"{vp_name}: Punkt sitzt am Element", pg.locator(".pin").count() == 1)
        check(f"{vp_name}: Zähler zeigt 1", "1 offene" in pg.get_attribute('[data-act="list"]', "aria-label"))
        fr.locator("nav a").first.click(); pg.wait_for_timeout(200)
        check(f"{vp_name}: Punkt nur im eigenen Bereich", pg.locator(".pin").count() == 0)
        fr.locator("#tob").click(); pg.wait_for_timeout(200)
        pg.click(".pin")
        pg.wait_for_selector("#rtext")
        pg.fill("#rtext", "Erledigt?"); pg.press("#rtext", "Control+Enter"); pg.wait_for_selector(".sheet .cm", timeout=3000)
        check(f"{vp_name}: Strg+Enter sendet die Antwort", len(comments.get(issues[0]["number"], [])) == 1)
        check(f"{vp_name}: Antwort erscheint", "Erledigt?" in pg.inner_text(".sheet"))
        pg.click('[data-act="done"]'); pg.wait_for_timeout(200)
        check(f"{vp_name}: Erledigt schließt Issue", issues[0]["state"] == "closed" and pg.locator(".pin").count() == 0)
        pg.click('[data-act="list"]'); pg.wait_for_selector(".sheet")
        check(f"{vp_name}: Liste leer", "Keine offenen" in pg.inner_text(".sheet"))
        pg.click('.sheet [data-act="shclose"]')
        # Version (Branch)
        pg.click('[data-act="refs"]'); pg.wait_for_selector('[data-ref="claude/test"]')
        pg.click('[data-ref="claude/test"]'); pg.wait_for_timeout(400)
        check(f"{vp_name}: andere Version geladen", "Zweig" in frame(pg).locator("h1").inner_text() and "claude/test" in pg.inner_text(".bar"))
        # Neu laden: direkt wieder im Projekt, auch offline aus dem Zwischenspeicher
        pg.reload(); frame(pg).locator("h1").wait_for()
        check(f"{vp_name}: Neuladen bleibt im Projekt", "Bereich" in frame(pg).locator("h1").inner_text())
        net["on"] = False
        pg.reload(); frame(pg).locator("h1").wait_for(timeout=5000)
        check(f"{vp_name}: ohne Netz aus dem Zwischenspeicher", "Bereich" in frame(pg).locator("h1").inner_text())
        pg.click('[data-act="home"]'); pg.wait_for_selector(".tile")
        check(f"{vp_name}: zurück zur Übersicht", pg.locator(".tile").count() == 1)
        # Als Artifact öffnen: nur bei Projekten mit fester Artifact-Adresse, öffnet neues Fenster statt des Projekts
        art = pg.locator(".tile .art")
        check(f"{vp_name}: Kachel hat Artifact-Link", art.count() == 1 and art.get_attribute("href") == "https://claude.ai/artifact/7hJr3GfG84YrsDuvvf88FN")
        n0 = len(popups)
        with ctx.expect_page(timeout=5000):
            art.click()
        pg.wait_for_timeout(200)
        check(f"{vp_name}: Artifact-Link öffnet neues Fenster, nicht das Projekt", len(popups) == n0 + 1 and "claude.ai/artifact/" in popups[-1] and pg.locator(".tile").count() == 1, popups)
        check(f"{vp_name}: kein seitliches Scrollen (Kachel mit Artifact)", pg.evaluate("document.documentElement.scrollWidth<=innerWidth"))
        pg.fill("#addp", "lifeos/andere.html"); pg.click("#addform button"); pg.wait_for_timeout(100)
        check(f"{vp_name}: ohne Artifact-Adresse kein Link", pg.locator(".tile").count() == 2 and pg.locator(".tile .art").count() == 1)
        check(f"{vp_name}: Skriptfehler", not errs, errs)
        ctx.close()
    b.close()

print("\n" + ("ALLES OK" if not fails else f"{len(fails)} FEHLSCHLÄGE: " + ", ".join(fails)))
sys.exit(1 if fails else 0)
