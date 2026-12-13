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
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<meta name="theme-color" content="#1d1d20"><title>xMix</title>
<style>
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{margin:0;background:#1d1d20;color:#eee;font:15px system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
header{position:sticky;top:0;background:#1d1d20;padding:8px;z-index:2;border-bottom:1px solid #333}
.st{display:flex;gap:6px;font-size:13px;margin-bottom:6px}
.st div{flex:1;border-radius:6px;padding:5px 8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pv{background:#e67e22}.lv{background:#2e9e44}
.row{display:flex;gap:6px;margin-top:6px}
button{flex:1;border:0;border-radius:8px;padding:12px 4px;font-size:15px;font-weight:600;color:#fff;background:#3a3a3e}
button:active{filter:brightness(1.3)}
.quick{background:#1f5fa8;font-size:17px}.cut{background:#555}.ftb.on{background:#a31515}
.pl.on{background:#8a1c1c}
#grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;padding:8px}
.t{background:#26262a;border:3px solid #3a3a3d;border-radius:8px;overflow:hidden}
.t.p{border-color:#e67e22}.t.l{border-color:#2e9e44}
.t img{width:100%;aspect-ratio:16/9;display:block;background:#000;object-fit:contain}
.n{padding:4px 6px;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.n b{margin-right:4px}
.tb{display:flex;gap:4px;padding:0 4px 4px}.tb button{padding:8px 2px;font-size:13px}
.tb .go{background:#2e9e44}.tb .ov.on{background:#8a55d6}
#msg{position:fixed;bottom:10px;left:50%;transform:translateX(-50%);background:#a31515;padding:8px 14px;border-radius:8px;display:none}
</style></head><body>
<header>
<div class="st"><div class="pv" id="pv">-</div><div class="lv" id="lv">-</div></div>
<div class="row"><button class="quick" onclick="cmd('quick')" id="bq">HIZLI GEÇİŞ</button><button class="cut" onclick="cmd('cut')" id="bc">KES</button></div>
<div class="row"><button onclick="cmd('prev')">◀</button><button onclick="cmd('next')">▶</button>
<button class="ftb" id="ftb" onclick="cmd('ftb')">FTB</button><button class="pl" id="pl" onclick="cmd('playlist')">▶ PL</button>
<button id="ovoff" onclick="cmd('overlay_off')">▣ ✕</button></div>
</header>
<div id="grid"></div><div id="msg"></div>
<script>
const EN=document.documentElement.lang=="en";
const T=EN?{quick:"QUICK TRANSITION",cut:"CUT",prev:"PREVIEW",live:"LIVE",go:"Live",pin:"PIN:",off:"Connection lost",black:"BLACK",empty:"empty"}
 :{quick:"HIZLI GEÇİŞ",cut:"KES",prev:"ÖNİZLEME",live:"YAYIN",go:"Yayın",pin:"PIN:",off:"Bağlantı yok",black:"SİYAH",empty:"boş"};
document.getElementById("bq").textContent=T.quick;document.getElementById("bc").textContent=T.cut;
let pin=localStorage.getItem("xmix_pin")||"";let last="";
function q(){return pin?("&pin="+encodeURIComponent(pin)):""}
function esc(s){return String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]))}
async function api(u){const r=await fetch(u+(u.includes("?")?"":"?")+q());
 if(r.status==401){pin=prompt(T.pin)||"";localStorage.setItem("xmix_pin",pin);throw "pin"}return r.json()}
async function cmd(a,id){try{await api("/api/cmd?a="+a+(id?"&id="+id:""));refresh()}catch(e){}}
function msg(t){const m=document.getElementById("msg");m.textContent=t;m.style.display=t?"block":"none"}
async function refresh(){let s;try{s=await api("/api/state")}catch(e){msg(T.off);return}msg("");
 document.getElementById("pv").textContent=T.prev+": "+(s.preview||"-");
 document.getElementById("lv").textContent=T.live+": "+(s.ftb?T.black:(s.live||"-"))+(s.overlay?"  + ▣ "+s.overlay:"");
 document.getElementById("ftb").classList.toggle("on",s.ftb);
 const pl=document.getElementById("pl");pl.classList.toggle("on",s.playlist_running);pl.textContent=s.playlist_running?"■ PL":"▶ PL";
 const key=JSON.stringify(s.items)+s.preview_id+s.live_id+s.overlay_id;if(key==last)return;last=key;
 document.getElementById("grid").innerHTML=s.items.map((it,i)=>
  `<div class="t ${it.id==s.live_id?"l":it.id==s.preview_id?"p":""}" style="${it.tag?"border-top-color:"+it.tag:""}">
  <img src="/thumb/${it.id}?v=${it.v}${q()}" onclick="cmd('preview','${it.id}')" loading="lazy">
  <div class="n" onclick="cmd('preview','${it.id}')"><b>${i+1}</b>${esc(it.name)}</div>
  <div class="tb"><button class="go" onclick="cmd('live','${it.id}')">${T.go}</button>
  ${it.overlay_ok?`<button class="ov ${it.id==s.overlay_id?"on":""}" onclick="cmd('overlay','${it.id}')">▣</button>`:""}</div></div>`).join("");
}
refresh();setInterval(refresh,1000);
</script></body></html>"""
