"""Telefondan / tabletten web tarayıcısıyla uzaktan kumanda (ek kütüphane gerektirmeyen küçük HTTP sunucusu).

Aynı ağdaki bir cihazdan http://<bilgisayar-ip>:<port>/ açılır. İstekler ana iş parçacığında işlenir,
böylece komutlar doğrudan ana pencereye iletilir.
"""
from __future__ import annotations

import json
from urllib.parse import parse_qs, unquote, urlsplit

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QObject
from PySide6.QtNetwork import QAbstractSocket, QHostAddress, QNetworkInterface, QTcpServer

from .i18n import lang, tr


class RemoteServer(QObject):
    def __init__(self, main):
        super().__init__(main)
        self.main = main
        self.server = QTcpServer(self)
        self.server.newConnection.connect(self._accept)
        self.port = 8088
        self.pin = ""
        self.last_error = ""
        self._buf: dict = {}

    # --- yönetim --------------------------------------------------------
    def is_running(self) -> bool:
        return self.server.isListening()

    def start(self, port: int, pin: str) -> bool:
        self.stop()
        self.port, self.pin = int(port), pin or ""
        if not self.server.listen(QHostAddress.Any, self.port):
            self.last_error = tr("Port açılamadı ({port}): {err}").format(port=self.port, err=self.server.errorString())
            return False
        self.last_error = ""
        return True

    def stop(self):
        if self.server.isListening():
            self.server.close()

    def urls(self) -> list[str]:
        out = []
        for a in QNetworkInterface.allAddresses():
            if a.protocol() == QAbstractSocket.IPv4Protocol and not a.isLoopback():
                ip = a.toString()
                if not ip.startswith("169.254."):
                    out.append(f"http://{ip}:{self.port}/")
        return out or [f"http://127.0.0.1:{self.port}/"]

    # --- bağlantılar ----------------------------------------------------
    def _accept(self):
        while self.server.hasPendingConnections():
            sock = self.server.nextPendingConnection()
            self._buf[sock] = b""
            sock.readyRead.connect(lambda s=sock: self._read(s))
            sock.disconnected.connect(lambda s=sock: self._drop(s))

    def _drop(self, sock):
        self._buf.pop(sock, None)
        sock.deleteLater()

    def _read(self, sock):
        data = self._buf.get(sock, b"") + bytes(sock.readAll())
        if len(data) > 65536:
            sock.abort()
            return
        self._buf[sock] = data
        if b"\r\n\r\n" not in data:
            return
        line = data.split(b"\r\n", 1)[0].decode("latin-1", errors="replace")
        parts = line.split(" ")
        if len(parts) < 2:
            sock.abort()
            return
        method, target = parts[0], parts[1]
        try:
            status, ctype, body = self._handle(method, target)
        except Exception as e:  # komut hatası sunucuyu düşürmesin
            status, ctype, body = 500, "application/json", json.dumps({"ok": False, "error": str(e)}).encode()
        reason = {200: "OK", 401: "Unauthorized", 404: "Not Found", 500: "Error"}.get(status, "OK")
        head = (f"HTTP/1.1 {status} {reason}\r\nContent-Type: {ctype}\r\nContent-Length: {len(body)}\r\n"
                "Cache-Control: no-store\r\nConnection: close\r\n\r\n").encode()
        sock.write(head + body)
        sock.flush()
        sock.disconnectFromHost()

    def _handle(self, method, target):
        u = urlsplit(target)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        path = unquote(u.path)
        if path in ("/", "/index.html"):
            return 200, "text/html; charset=utf-8", PAGE.replace("__LANG__", lang()).encode("utf-8")
        if path == "/favicon.ico":
            return 404, "text/plain", b""
        if self.pin and q.get("pin", "") != self.pin:
            return 401, "application/json", json.dumps({"ok": False, "error": "pin"}).encode()
        if path == "/api/state":
            return 200, "application/json", json.dumps(self.main.remote_state(), ensure_ascii=False).encode("utf-8")
        if path == "/api/cmd":
            ok = self.main.remote_command(q.get("a", ""), q.get("id", ""))
            return 200, "application/json", json.dumps({"ok": bool(ok)}).encode()
        if path.startswith("/snap/"):
            img = self.main.remote_snapshot(path[len("/snap/"):])
            if img is None:
                return 404, "text/plain", b""
            ba = QByteArray()
            buf = QBuffer(ba); buf.open(QIODevice.WriteOnly)
            img.save(buf, "JPG", 75)
            return 200, "image/jpeg", bytes(ba)
        if path.startswith("/thumb/"):
            iid = path[len("/thumb/"):]
            pm = self.main.remote_thumb(iid)
            if pm is None:
                return 404, "text/plain", b""
            ba = QByteArray()
            buf = QBuffer(ba); buf.open(QIODevice.WriteOnly)
            pm.save(buf, "JPG", 80)
            return 200, "image/jpeg", bytes(ba)
        return 404, "text/plain", b"not found"


PAGE = r"""<!DOCTYPE html>
<html lang="__LANG__"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover">
<meta name="theme-color" content="#161619"><meta name="apple-mobile-web-app-capable" content="yes">
<title>xMix</title>
<style>
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent;-webkit-user-select:none;user-select:none}
body{margin:0;background:#161619;color:#eee;font:15px system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;padding-bottom:env(safe-area-inset-bottom)}
header{position:sticky;top:0;z-index:2;background:#161619f2;backdrop-filter:blur(8px);padding:10px 10px 8px;border-bottom:1px solid #2c2c31}
.top{display:flex;align-items:center;gap:8px;margin-bottom:8px}
.logo{font-weight:800;font-size:18px;letter-spacing:.3px}.logo span{color:#4f8df5}
.dot{width:9px;height:9px;border-radius:50%;background:#2e9e44;box-shadow:0 0 6px #2e9e44}.dot.off{background:#a31515;box-shadow:none}
.pl-info{margin-left:auto;font-size:12px;color:#9a9aa3}
.mons{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.mon{border-radius:8px;overflow:hidden;background:#000;border:2px solid #e67e22}
.mon.lv{border-color:#2e9e44}
.mon .h{font-size:11px;font-weight:700;padding:3px 6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;background:#e67e22}
.mon.lv .h{background:#2e9e44}
.mon img{display:block;width:100%;aspect-ratio:16/9;object-fit:contain;background:#000}
.row{display:flex;gap:6px;margin-top:8px}
button{flex:1;min-width:0;white-space:nowrap;overflow:hidden;border:0;border-radius:10px;padding:12px 4px;font:600 14px system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#fff;background:#33333a}
button:active{filter:brightness(1.35);transform:scale(.98)}
.quick{background:#1f5fa8;font-size:16px;flex:2}.plb{flex:1.4}.cut{background:#4a4a52}
.on{background:#a31515!important}.ov.on{background:#8a55d6!important}.plb.on{background:#2e9e44!important}
#grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;padding:10px}
.t{background:#232327;border:2px solid #333338;border-radius:10px;overflow:hidden;position:relative}
.t.p{border-color:#e67e22}.t.l{border-color:#2e9e44}
.tag{position:absolute;left:0;top:0;right:0;height:4px}
.t img{width:100%;aspect-ratio:16/9;display:block;background:#000;object-fit:contain}
.n{padding:5px 7px;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.n b{display:inline-block;min-width:18px;margin-right:4px;color:#9a9aa3}
.badge{position:absolute;right:6px;top:8px;font-size:10px;font-weight:800;padding:2px 6px;border-radius:5px;background:#2e9e44}
.badge.p{background:#e67e22}.badge.o{background:#8a55d6}
.tb{display:flex;gap:5px;padding:0 6px 6px}.tb button{padding:9px 2px;font-size:13px;border-radius:8px}
.tb .go{background:#2e9e44}
#msg{position:fixed;bottom:16px;left:50%;transform:translateX(-50%);background:#a31515;padding:9px 16px;border-radius:10px;display:none;font-weight:600}
</style></head><body>
<header>
<div class="top"><div class="logo">x<span>Mix</span></div><div class="dot" id="dot"></div><div class="pl-info" id="pli"></div></div>
<div class="mons">
<div class="mon"><div class="h" id="pv">-</div><img id="spv" alt=""></div>
<div class="mon lv"><div class="h" id="lv">-</div><img id="spg" alt=""></div>
</div>
<div class="row"><button class="quick" onclick="cmd('quick')" id="bq"></button><button class="cut" onclick="cmd('cut')" id="bc"></button></div>
<div class="row"><button onclick="cmd('prev')">◀</button><button onclick="cmd('next')">▶</button>
<button id="ftb" onclick="cmd('ftb')">FTB</button><button class="plb" id="pl" onclick="cmd('playlist')"></button>
<button class="ov" id="ovoff" onclick="cmd('overlay_off')">▣</button></div>
</header>
<div id="grid"></div><div id="msg"></div>
<script>
const EN=document.documentElement.lang=="en";
const T=EN?{quick:"QUICK TRANSITION",cut:"CUT",prev:"PREVIEW",live:"PROGRAM",go:"Live",pin:"PIN:",off:"Connection lost",black:"BLACK",pl:"Playlist",ovl:"OVERLAY",pvb:"PVW",lvb:"LIVE"}
 :{quick:"HIZLI GEÇİŞ",cut:"KES",prev:"ÖNİZLEME",live:"YAYIN",go:"Yayın",pin:"PIN:",off:"Bağlantı yok",black:"SİYAH",pl:"Playlist",ovl:"ÜST KATMAN",pvb:"ÖNİZ.",lvb:"YAYIN"};
const $=id=>document.getElementById(id);
$("bq").textContent=T.quick;$("bc").textContent=T.cut;
let pin=localStorage.getItem("xmix_pin")||"";
{const u=new URLSearchParams(location.search).get("pin");if(u!==null){pin=u;localStorage.setItem("xmix_pin",pin);history.replaceState(null,"",location.pathname)}}
let last="",snapKey="",n=0;
function q(){return pin?("&pin="+encodeURIComponent(pin)):""}
function esc(s){return String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]))}
async function api(u){const r=await fetch(u+(u.includes("?")?"":"?")+q());
 if(r.status==401){pin=prompt(T.pin)||"";localStorage.setItem("xmix_pin",pin);throw "pin"}return r.json()}
async function cmd(a,id){if(navigator.vibrate)navigator.vibrate(15);try{await api("/api/cmd?a="+a+(id?"&id="+id:""));snapKey="";refresh()}catch(e){}}
function msg(t){$("msg").textContent=t;$("msg").style.display=t?"block":"none";$("dot").classList.toggle("off",!!t)}
async function refresh(){let s;try{s=await api("/api/state")}catch(e){msg(T.off);return}msg("");
 $("pv").textContent=T.prev+" · "+(s.preview||"-");
 $("lv").textContent=T.live+" · "+(s.ftb?T.black:(s.live||"-"));
 $("ftb").classList.toggle("on",s.ftb);
 $("pl").classList.toggle("on",s.playlist_running);$("pl").textContent=(s.playlist_running?"■ ":"▶ ")+T.pl;
 $("ovoff").classList.toggle("on",!!s.overlay_id);$("ovoff").textContent=s.overlay?"▣ ✕":"▣";
 $("pli").textContent=s.overlay?("▣ "+s.overlay):(s.playlist_running?("Playlist "+(s.playlist_pos+1)+"/"+s.playlist_len):"");
 const k=s.preview_id+"|"+s.live_id+"|"+s.overlay_id+"|"+s.ftb;n++;
 if(k!=snapKey||n%3==0){snapKey=k;const t=Date.now();$("spv").src="/snap/preview?t="+t+q();$("spg").src="/snap/program?t="+t+q()}
 const key=JSON.stringify(s.items)+k;if(key==last)return;last=key;
 $("grid").innerHTML=s.items.map((it,i)=>{const L=it.id==s.live_id,P=it.id==s.preview_id,O=it.id==s.overlay_id;
  return `<div class="t ${L?"l":P?"p":""}">${it.tag?`<div class="tag" style="background:${it.tag}"></div>`:""}
  ${L?`<div class="badge">${T.lvb}</div>`:P?`<div class="badge p">${T.pvb}</div>`:""}${O?`<div class="badge o" style="top:${L||P?30:8}px">▣</div>`:""}
  <img src="/thumb/${it.id}?v=${it.v}${q()}" onclick="cmd('preview','${it.id}')" loading="lazy" alt="">
  <div class="n" onclick="cmd('preview','${it.id}')"><b>${i+1}</b>${esc(it.name)}</div>
  <div class="tb"><button class="go" onclick="cmd('live','${it.id}')">${T.go}</button>
  ${it.overlay_ok?`<button class="ov ${O?"on":""}" onclick="cmd('overlay','${it.id}')">▣</button>`:""}</div></div>`}).join("");
}
refresh();setInterval(refresh,1000);
</script></body></html>"""
