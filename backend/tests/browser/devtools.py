"""Drive Chrome or Edge with the DevTools protocol, with real mouse and key events.

Every control that is seen or used on a page is written down, so that the report can say which ones no test touched.
"""
import asyncio
import base64
import json
import re
import subprocess
import tempfile
from pathlib import Path

import aiohttp

PROGRAMS = {"chrome": "C:/Program Files/Google/Chrome/Application/chrome.exe",
            "edge": "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"}

# Small helpers inside the page. rm.list() gives all visible controls as [kind, name, element].
HELPERS = r"""
window.rm = {
  seen: e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
               return r.width > 0 && r.height > 0 && s.visibility != 'hidden' && s.display != 'none' && !e.closest('[aria-hidden=true]') },
  text: e => { const c = e.cloneNode(true); c.querySelectorAll('i,.q-icon,.q-badge,svg').forEach(x => x.remove());
               return c.textContent.replace(/\s+/g, ' ').trim() },
  name: e => { const by = e.getAttribute('aria-labelledby');
               const field = e.closest('label.q-field'), label = field && field.querySelector('.q-field__label');
               return (e.getAttribute('aria-label') || (by && document.getElementById(by) ? rm.text(document.getElementById(by)) : '')
                      || (label ? rm.text(label) : '') || rm.text(e) || e.getAttribute('placeholder') || '').replace(/, \d+ unread$/, '') },
  root: () => { const d = [...document.querySelectorAll('.q-dialog')].filter(x => x.querySelector('.q-card') && rm.seen(x.querySelector('.q-card')));
                return d.length ? d[d.length - 1] : document },
  list: () => { const found = [];
    const wanted = 'button,a[href],input,textarea,[role=tab],[role=slider],[role=option],.q-btn,.leaflet-control-zoom a,th.sortable';
    for (const e of new Set(rm.root().querySelectorAll(wanted))) {
      if (!rm.seen(e) && !(e.tagName == 'INPUT' && e.closest('.q-field') && rm.seen(e.closest('.q-field')))) continue;
      if (e.closest('.leaflet-control-attribution')) continue;
      let kind = e.tagName == 'A' ? 'link' : e.tagName == 'TH' ? 'sort' : e.getAttribute('role') == 'tab' ? 'tab'
               : e.getAttribute('role') == 'slider' ? 'slider' : e.getAttribute('role') == 'option' ? 'option'
               : e.tagName == 'INPUT' ? 'field' : 'button';
      let name = rm.name(e);
      if (e.closest('.leaflet-control-zoom')) kind = 'map', name = e.title;
      else if (kind == 'link') name = e.getAttribute('href').replace(/\d+/g, '#') || name;
      found.push([kind, name, e]);
    }
    return found },
  find: (kind, name, nth) => { const all = rm.list().filter(x => x[0] == kind && (x[1] == name || rm.text(x[2]) == name));
                               return all.length ? all[nth < 0 ? all.length + nth : nth] && all[nth < 0 ? all.length + nth : nth][2] : null },
}; true"""


class Problem(Exception):
    """The page did not do what the test expected."""


class Tab:
    """One browser page with its own cookies, like a private window."""

    def __init__(self, browser, session, target, context):
        self.browser, self.session, self.target, self.context = browser, session, target, context
        self.errors, self.requests, self.width = [], {}, 1280

    async def call(self, method, **values):
        return await self.browser.call(method, self.session, **values)

    async def js(self, code):
        answer = await self.call("Runtime.evaluate", expression=code, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in answer:
            raise Problem(f"{code[:90]}: {answer['exceptionDetails'].get('exception', {}).get('description', '')[:200]}")
        return answer["result"].get("value")

    # ---- waiting and reading ----

    async def path(self):
        return await self.js("location.pathname + location.search")

    async def text(self):
        return await self.js("document.body.innerText")

    async def until(self, code, seconds=15):
        for _ in range(int(seconds * 10)):
            try:
                if await self.js(code):
                    return
            except Problem:
                pass                    # the page is just changing
            await asyncio.sleep(0.1)
        raise Problem(f"waited {seconds} s for {code} on {await self.path()}: {(await self.text())[:400]!r}")

    async def see(self, text, seconds=15):
        await self.until(f"document.body.innerText.includes({json.dumps(text)})", seconds)

    async def gone(self, text, seconds=15):
        await self.until(f"!document.body.innerText.includes({json.dumps(text)})", seconds)

    async def at(self, path, seconds=15):
        await self.until(f"location.pathname == {json.dumps(path)}", seconds)
        await self.ready()

    async def ready(self):
        await self.until("document.readyState == 'complete' && window.socket && socket.connected")
        await self.js(HELPERS)
        await asyncio.sleep(0.4)
        await self.note()

    async def note(self):
        """Write down every control that is on the page now."""
        await self.js(HELPERS)
        page = re.sub(r"\d+", "#", await self.js("location.pathname"))
        for kind, name in await self.js("rm.list().map(x => [x[0], x[1]])"):
            self.browser.seen.add((page, kind, self.browser.common(name)))

    async def go(self, path):
        await self.call("Page.navigate", url=self.browser.address + path)
        await asyncio.sleep(0.3)
        await self.ready()

    # ---- mouse and keys ----

    async def used(self, kind, name):
        page = re.sub(r"\d+", "#", await self.js("location.pathname"))
        self.browser.used.add((page, kind, self.browser.common(name)))

    async def spot(self, kind, name, nth=0):
        """Scroll to a control and return its middle. Fails when something else covers it."""
        await self.js(HELPERS)
        find = f"rm.find({json.dumps(kind)}, {json.dumps(name)}, {nth})"
        for _ in range(50):
            if await self.js(f"!!{find}"):
                break
            await asyncio.sleep(0.1)
        else:
            raise Problem(f"no {kind} {name!r} on {await self.path()}; there are {await self.js('rm.list().map(x => x[0] + ` ` + x[1])')}")
        await self.note()
        await self.js(f"{find}.scrollIntoView({{block: 'center', behavior: 'instant'}})")
        await asyncio.sleep(0.25)
        for _ in range(30):
            spot = await self.js(f"""(() => {{ const e = {find}, r = e.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2;
                const top = document.elementFromPoint(x, y), box = e.closest('.q-field') || e;
                return [x, y, !!top && (box.contains(top) || top.contains(e) && !top.matches('.q-dialog__backdrop')), top && top.className] }})()""")
            if spot[2]:
                return spot[0], spot[1]
            await asyncio.sleep(0.1)
        raise Problem(f"{kind} {name!r} is covered by {spot[3]!r} on {await self.path()}")

    async def press_at(self, x, y, times=1):
        await self.call("Input.dispatchMouseEvent", type="mouseMoved", x=x, y=y)
        for count in range(1, times + 1):
            for kind in ("mousePressed", "mouseReleased"):
                await self.call("Input.dispatchMouseEvent", type=kind, x=x, y=y, button="left", clickCount=count)

    async def click(self, name, kind="button", nth=0, times=1):
        spot = await self.spot(kind, name, nth)
        await self.used(kind, name)
        await self.press_at(*spot, times)
        await asyncio.sleep(0.35)

    async def link(self, address, nth=0):
        await self.click(re.sub(r"\d+", "#", address), "link", nth)

    async def fill(self, name, value, nth=0):
        """Click into a field, select the old text and type over it."""
        spot = await self.spot("field", name, nth)
        await self.used("field", name)
        await self.press_at(*spot)
        await self.js(f"(() => {{ const e = rm.find('field', {json.dumps(name)}, {nth}); e.focus(); if (e.select) e.select(); }})()")
        if value == "":
            await self.key("Delete")
        elif await self.js("['date', 'time'].includes(document.activeElement.type)"):
            await self.js(f"""(() => {{ const e = document.activeElement;
                Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(e, {json.dumps(value)});
                e.dispatchEvent(new Event('input', {{bubbles: true}})); e.dispatchEvent(new Event('change', {{bubbles: true}})) }})()""")
        else:
            await self.call("Input.insertText", text=value)
        await asyncio.sleep(0.2)

    async def key(self, name, shift=False):
        codes = {"Tab": 9, "Enter": 13, "Escape": 27, "Delete": 46, "ArrowLeft": 37, "ArrowRight": 39, "ArrowDown": 40, " ": 32}
        more = {"text": "\r"} if name == "Enter" else {"text": " "} if name == " " else {}
        for kind in ("keyDown", "keyUp"):
            await self.call("Input.dispatchKeyEvent", type=kind, key=name, code="Space" if name == " " else name,
                            windowsVirtualKeyCode=codes[name], modifiers=8 if shift else 0, **(more if kind == "keyDown" else {}))
        await asyncio.sleep(0.12)

    async def choose(self, field, option):
        """Open a select field and click one of its options."""
        await self.press_at(*await self.spot("field", field))
        await self.used("field", field)
        await asyncio.sleep(0.4)
        if await self.js("document.activeElement.tagName == 'INPUT' && !document.activeElement.readOnly"):
            await self.call("Input.insertText", text=option)
        await self.until(f"[...document.querySelectorAll('.q-menu .q-item')].some(x => x.innerText.trim() == {json.dumps(option)})")
        await asyncio.sleep(0.3)
        x, y = await self.js(f"""(() => {{ const e = [...document.querySelectorAll('.q-menu .q-item')].find(x => x.innerText.trim() == {json.dumps(option)});
            e.scrollIntoView({{block: 'center'}}); const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2] }})()""")
        await self.press_at(x, y)
        await asyncio.sleep(0.4)

    # ---- the window ----

    async def size(self, width, height=900, scale=1):
        self.width = width
        await self.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=scale, mobile=width < 600)

    async def picture(self, path):
        answer = await self.call("Page.captureScreenshot", format="png")
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(base64.b64decode(answer["data"]))

    async def close(self):
        await self.browser.call("Target.closeTarget", targetId=self.target)


class Browser:
    def __init__(self, name, address, port, people=()):
        self.program, self.address, self.port = PROGRAMS[name], address, port
        self.seen, self.used, self.people = set(), set(), people
        self.answers, self.tabs, self.number = {}, {}, 0

    def common(self, name):
        """Names of people and numbers do not make a new control."""
        for person in self.people:
            name = name.replace(person, "NAME")
        return re.sub(r"\d+", "#", name)

    async def __aenter__(self):
        self.folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.process = subprocess.Popen(
            [self.program, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={self.folder.name}",
             f"--remote-debugging-port={self.port}", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.web = aiohttp.ClientSession()
        for _ in range(100):
            try:
                async with self.web.get(f"http://127.0.0.1:{self.port}/json/version") as answer:
                    version = await answer.json()
                break
            except aiohttp.ClientError:
                await asyncio.sleep(0.3)
        self.version = version["Browser"]
        self.socket = await self.web.ws_connect(version["webSocketDebuggerUrl"], max_msg_size=0)
        self.reader = asyncio.create_task(self.read())
        return self

    async def read(self):
        async for message in self.socket:
            event = json.loads(message.data)
            if "id" in event:
                self.answers.pop(event["id"]).set_result(event)
                continue
            tab, values = self.tabs.get(event.get("sessionId")), event.get("params", {})
            if tab is None:
                continue
            if event["method"] == "Runtime.exceptionThrown":
                tab.errors.append(str(values["exceptionDetails"].get("exception", {}).get("description"))[:300])
            elif event["method"] == "Runtime.consoleAPICalled" and values["type"] == "error":
                tab.errors.append(str([item.get("value", item.get("description")) for item in values["args"]])[:300])
            elif event["method"] == "Network.responseReceived":
                answer = values["response"]
                tab.requests[answer["url"]] = (answer["status"], answer["headers"])

    async def call(self, method, session=None, **values):
        self.number += 1
        waiting = self.answers[self.number] = asyncio.get_running_loop().create_future()
        await self.socket.send_json({"id": self.number, "method": method, "params": values}
                                    | ({"sessionId": session} if session else {}))
        answer = await asyncio.wait_for(waiting, 60)
        if "error" in answer:
            raise Problem(f"{method}: {answer['error']}")
        return answer["result"]

    async def tab(self, same_as=None, width=1280):
        """A new page. same_as is a Tab whose cookies are shared, like a second tab of one window."""
        context = same_as.context if same_as else (await self.call("Target.createBrowserContext"))["browserContextId"]
        target = (await self.call("Target.createTarget", url="about:blank", browserContextId=context))["targetId"]
        session = (await self.call("Target.attachToTarget", targetId=target, flatten=True))["sessionId"]
        tab = self.tabs[session] = Tab(self, session, target, context)
        for area in ("Page", "Runtime", "Network"):
            await tab.call(area + ".enable")
        await tab.call("Emulation.setFocusEmulationEnabled", enabled=True)
        await tab.size(width)
        return tab

    async def __aexit__(self, *error):
        try:
            await self.call("Browser.close")
        except Exception:
            pass
        self.reader.cancel()
        await self.web.close()
        try:
            self.process.wait(10)
        except subprocess.TimeoutExpired:
            self.process.terminate()
        self.folder.cleanup()
