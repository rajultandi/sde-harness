import os, time, json, base64, glob
exec(open("/tmp/claude/wma5/lib.py").read())
PART = os.environ["PART"]
E = "$OSS/_evidence/windmill-6287/"
DL = "/tmp/claude/wma5/dl/"
JOBS = dict(l.split() for l in open("/tmp/claude/wma5/jobs.txt"))
FLOW_JOB = open("/tmp/claude/wma5/seed2.out").read().split()[1]
os.makedirs(E + "frames/" + PART, exist_ok=True)
for f in glob.glob(E + "frames/" + PART + "/*"):
    os.remove(f)
for f in glob.glob(DL + "*"):
    os.remove(f)
em()
T0 = time.time()
marks, log, man = [], [], []


def snap(kind="h"):
    t = time.time() - T0
    try:
        d = cdp("Page.captureScreenshot", format="png")["data"]
        open(E + "frames/%s/%09.3f.png" % (PART, t), "wb").write(base64.b64decode(d))
        man.append(["%09.3f.png" % t, kind])
    except Exception:
        time.sleep(0.2)


def hold(s):
    end = time.time() + s
    while time.time() < end:
        snap()
        time.sleep(0.12)


def mark(name):
    marks.append([name, round(time.time() - T0, 2)])


def until(expr, timeout=90):
    end = time.time() + timeout
    while time.time() < end:
        snap("w")
        try:
            if js(expr):
                return
        except Exception:
            pass
        time.sleep(0.15)
    raise AssertionError("timeout " + expr)


def center(expr):
    r = js(
        "(()=>{const e=%s;if(!e)return null;e.scrollIntoView({block:'nearest'});const q=e.getBoundingClientRect();return JSON.stringify([q.x+q.width/2,q.y+q.height/2])})()"
        % expr
    )
    assert r, expr
    return json.loads(r)


def move_click(expr):
    x, y = center(expr)
    cdp("Input.dispatchMouseEvent", type="mouseMoved", x=x, y=y)
    hold(0.5)
    click_xy(x, y)


def leaf(text):
    return "[...document.querySelectorAll('*')].find(x=>x.children.length==0&&x.textContent.trim()==%s&&x.getBoundingClientRect().width>0)" % json.dumps(text)


DLBTN = "[...document.querySelectorAll('a[download],button')].find(e=>/^Download/.test(e.innerText.trim())&&e.getBoundingClientRect().width>0)"


def download_label():
    return js("(()=>{const e=%s;return e?e.innerText.trim():null})()" % DLBTN)


def download(label):
    until("(()=>{const e=%s;return e&&e.innerText.trim()===%s})()" % (DLBTN, json.dumps(label)))
    hold(1.0)
    move_click(DLBTN)
    end = time.time() + 15
    while time.time() < end and not [f for f in glob.glob(DL + "*") if not f.endswith(".crdownload")]:
        hold(0.2)
    hold(0.6)


def saved():
    return sorted((os.path.basename(f), os.path.getsize(f)) for f in glob.glob(DL + "*"))


def listing():
    cdp("Page.navigate", url="file://" + DL)
    until("document.body.innerText.includes('Index of')")
    hold(0.5)


def open_run(jid, label):
    cdp("Page.navigate", url=URL + "/run/%s?workspace=demo" % jid)
    em()
    until("(()=>{const e=%s;return e&&e.innerText.trim()===%s})()" % (DLBTN, json.dumps(label)))
    hold(1.0)


if PART in ("before", "after"):
    cdp("Page.navigate", url=URL + "/")
    time.sleep(3)
    js("fetch('/api/auth/logout',{method:'POST'}).then(()=>1)")
    time.sleep(1.5)
    cdp("Page.navigate", url=URL + "/user/login")
    time.sleep(1.0)
    em()
    T0 = time.time()
    until("!!document.querySelector('input[type=password]')")
    hold(0.7)
    js("document.querySelector('input[type=email]').focus()")
    ins("dev@example.com")
    hold(0.3)
    js("document.querySelector('input[type=password]').focus()")
    ins("devpassword1")
    hold(0.4)
    key("Enter", vk=13)
    until("location.pathname==='/' && !!(%s)" % leaf("Big file"))
    hold(0.8)
    move_click(leaf("Big file"))
    EDIT = "[...document.querySelectorAll('a,button')].find(e=>e.innerText.trim()==='Edit'&&e.getBoundingClientRect().width>0)"
    until("location.pathname.startsWith('/scripts/get/') && !!(%s)" % EDIT)
    hold(1.0)
    move_click(EDIT)
    TEST = "[...document.querySelectorAll('button')].find(b=>/^Test\\b/.test(b.innerText.trim())&&b.getBoundingClientRect().width>0)"
    until("location.pathname.startsWith('/scripts/edit/') && !!(%s) && document.body.innerText.includes('data.bin')" % TEST)
    hold(1.0)
    mark("editor")
    hold(3.0)
    mark("test")
    move_click(TEST)
    label = "Download data.bin" if PART == "after" else "Download as JSON"
    until("(()=>{const e=%s;return e&&e.innerText.trim()===%s})()" % (DLBTN, json.dumps(label)))
    hold(0.5)
    mark("result")
    shot(E + PART + ".png")
    download(label)
    log.append([PART, label, saved()])
    hold(2.0)
    mark("saved")
    listing()
    shot(E + PART + "_saved.png")
    hold(4.0)
else:
    cdp("Page.navigate", url=URL + "/")
    em()
    until("!!(%s)" % leaf("Big file"))
    T0 = time.time()
    man.clear()
    mark("edge: flow")
    open_run(FLOW_JOB, "Download data.bin")
    shot(E + "checks_flow.png")
    download("Download data.bin")
    log.append(["flow", download_label(), saved()])
    hold(2.0)
    mark("edge: preview")
    cdp("Page.navigate", url=URL + "/runs?workspace=demo")
    em()
    until("!!(%s)" % leaf("u/dev/big_file"))
    hold(0.8)
    move_click(leaf("u/dev/big_file"))
    until("(()=>{const e=%s;return e&&e.innerText.trim()==='Download data.bin'})()" % DLBTN)
    hold(1.5)
    log.append(["preview big_file", download_label()])
    move_click(leaf("u/dev/big_json"))
    until("(()=>{const e=%s;return e&&e.innerText.trim()==='Download as JSON'})()" % DLBTN)
    hold(1.5)
    shot(E + "checks_preview.png")
    log.append(["preview big_json", download_label()])
    move_click(leaf("u/dev/big_file"))
    until("(()=>{const e=%s;return e&&e.innerText.trim()==='Download data.bin'})()" % DLBTN)
    hold(1.5)
    log.append(["preview big_file again", download_label()])
    mark("unchanged: small")
    open_run(JOBS["small_file"], "Download")
    shot(E + "checks_small.png")
    download("Download")
    hold(1.5)
    mark("unchanged: json")
    open_run(JOBS["big_json"], "Download as JSON")
    shot(E + "checks_json.png")
    download("Download as JSON")
    log.append(["all saved", saved()])
    hold(0.8)
    listing()
    shot(E + "checks_saved.png")
    hold(4.0)
json.dump(man, open(E + "frames/" + PART + "/manifest.json", "w"))
out = {"marks": marks, "log": log, "dur": round(time.time() - T0, 2)}
json.dump(out, open(E + PART + ".json", "w"), indent=1)
print(json.dumps(out, indent=1))
