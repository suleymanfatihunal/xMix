"""PowerPoint gerektirmeden PPTX slaytlarını PDF'e çizer.

python-pptx ile slayt içeriği (arka plan, şekiller, metinler, resimler, tablolar, gruplar)
okunur ve Qt ile vektörel bir PDF'e çizilir. Tema renkleri, ana slayt / düzen (master /
layout) dekorasyonları, yer tutucu stilleri, madde işaretleri ve otomatik sığdırma
desteklenir. Grafikler (chart), SmartArt, animasyon ve bazı özel efektler gösterilmez;
bunlar için PowerPoint veya LibreOffice kuruluysa onlar kullanılır.
"""
from __future__ import annotations

import colorsys
import html
import math

from lxml import etree
from PySide6.QtCore import QMarginsF, QPointF, QRectF, QSizeF, Qt
from PySide6.QtGui import (QBrush, QColor, QFont, QImage, QPageSize, QPainter,
                           QPainterPath, QPdfWriter, QPen, QTextDocument,
                           QTextOption)

from pptx import Presentation
from pptx.opc.constants import RELATIONSHIP_TYPE as RT

from .i18n import tr

EMU_PX = 9525.0           # 96 dpi'da 1 piksel
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS = {"a": A, "p": P, "r": R}

SCHEME_ALIAS = {"bg1": "lt1", "tx1": "dk1", "bg2": "lt2", "tx2": "dk2"}
DEFAULT_THEME = {"dk1": "#000000", "lt1": "#FFFFFF", "dk2": "#44546A", "lt2": "#E7E6E6",
                 "accent1": "#4472C4", "accent2": "#ED7D31", "accent3": "#A5A5A5",
                 "accent4": "#FFC000", "accent5": "#5B9BD5", "accent6": "#70AD47",
                 "hlink": "#0563C1", "folHlink": "#954F72"}
TITLE_TYPES = {"title", "ctrTitle"}


def _ln(el):
    return etree.QName(el).localname


def _px(v):
    return float(v) / EMU_PX


# ---------------------------------------------------------------- renkler
class Theme:
    def __init__(self, prs):
        self.colors = dict(DEFAULT_THEME)
        self.major = "Calibri Light"
        self.minor = "Calibri"
        try:
            master = prs.slide_masters[0]
            root = etree.fromstring(master.part.part_related_by(RT.THEME).blob)
            cs = root.find(".//a:clrScheme", NS)
            if cs is not None:
                for c in cs:
                    v = c[0] if len(c) else None
                    if v is None:
                        continue
                    if _ln(v) == "srgbClr":
                        self.colors[_ln(c)] = "#" + v.get("val")
                    elif _ln(v) == "sysClr":
                        self.colors[_ln(c)] = "#" + (v.get("lastClr") or "000000")
            mj = root.find(".//a:fontScheme/a:majorFont/a:latin", NS)
            mn = root.find(".//a:fontScheme/a:minorFont/a:latin", NS)
            if mj is not None and mj.get("typeface"):
                self.major = mj.get("typeface")
            if mn is not None and mn.get("typeface"):
                self.minor = mn.get("typeface")
        except Exception:
            pass

    def font(self, face):
        if not face:
            return None
        if face.startswith("+mj"):
            return self.major
        if face.startswith("+mn"):
            return self.minor
        return face


def _mods(color: QColor, el) -> QColor:
    """lumMod / lumOff / tint / shade / alpha değiştiricilerini uygula."""
    h, l, s = colorsys.rgb_to_hls(color.redF(), color.greenF(), color.blueF())
    alpha = 1.0
    r, g, b = color.redF(), color.greenF(), color.blueF()
    changed_hls = False
    for m in el:
        name, val = _ln(m), m.get("val")
        if val is None:
            continue
        v = int(val) / 100000.0
        if name == "lumMod":
            l *= v; changed_hls = True
        elif name == "lumOff":
            l += v; changed_hls = True
        elif name == "alpha":
            alpha = v
        elif name in ("tint", "shade"):
            if changed_hls:
                r, g, b = colorsys.hls_to_rgb(h, max(0, min(1, l)), s); changed_hls = False
            if name == "tint":
                r, g, b = (r + (1 - r) * (1 - v), g + (1 - g) * (1 - v), b + (1 - b) * (1 - v))
            else:
                r, g, b = r * v, g * v, b * v
            h, l, s = colorsys.rgb_to_hls(r, g, b)
    if changed_hls:
        r, g, b = colorsys.hls_to_rgb(h, max(0, min(1, l)), s)
    c = QColor.fromRgbF(max(0, min(1, r)), max(0, min(1, g)), max(0, min(1, b)))
    c.setAlphaF(alpha)
    return c


def color_from(el, theme: Theme, ph_color: QColor | None = None) -> QColor | None:
    """Bir solidFill / gs / fontRef vb. öğenin içindeki renk."""
    if el is None:
        return None
    for c in el:
        name = _ln(c)
        if name == "srgbClr":
            return _mods(QColor("#" + c.get("val")), c)
        if name == "schemeClr":
            key = c.get("val")
            if key == "phClr":
                base = ph_color or QColor("black")
            else:
                base = QColor(theme.colors.get(SCHEME_ALIAS.get(key, key), "#000000"))
            return _mods(base, c)
        if name == "sysClr":
            return _mods(QColor("#" + (c.get("lastClr") or "000000")), c)
        if name == "prstClr":
            return _mods(QColor(c.get("val") or "black"), c)
        if name == "scrgbClr":
            return _mods(QColor.fromRgbF(int(c.get("r")) / 100000, int(c.get("g")) / 100000,
                                         int(c.get("b")) / 100000), c)
    return None


def fill_from(parent, theme, ph_color=None):
    """spPr / bgPr altındaki dolgu: ('none'|'solid'|'grad'|'blip', veri) veya None (tanımsız)."""
    if parent is None:
        return None
    for c in parent:
        n = _ln(c)
        if n == "noFill":
            return ("none", None)
        if n == "solidFill":
            col = color_from(c, theme, ph_color)
            return ("solid", col) if col is not None else None
        if n == "gradFill":
            stops = []
            for gs in c.findall("a:gsLst/a:gs", NS):
                col = color_from(gs, theme, ph_color)
                if col is not None:
                    stops.append((int(gs.get("pos", "0")) / 100000.0, col))
            lin = c.find("a:lin", NS)
            ang = int(lin.get("ang", "0")) / 60000.0 if lin is not None else 90.0
            return ("grad", (stops, ang)) if stops else None
        if n == "blipFill":
            blip = c.find("a:blip", NS)
            if blip is not None:
                return ("blip", blip.get(f"{{{R}}}embed"))
        if n == "grpFill":
            return ("group", None)
    return None


# ---------------------------------------------------------------- çizim
class Renderer:
    def __init__(self, prs, painter: QPainter):
        self.prs = prs
        self.p = painter
        self.theme = Theme(prs)

    # --- yardımcılar
    def _brush(self, fill, rect: QRectF, part):
        kind, data = fill
        if kind == "solid":
            return QBrush(data)
        if kind == "grad":
            from PySide6.QtGui import QLinearGradient
            stops, ang = data
            a = math.radians(ang)
            cx, cy = rect.center().x(), rect.center().y()
            dx, dy = math.cos(a) * rect.width() / 2, math.sin(a) * rect.height() / 2
            g = QLinearGradient(cx - dx, cy - dy, cx + dx, cy + dy)
            for pos, col in stops:
                g.setColorAt(max(0.0, min(1.0, pos)), col)
            return QBrush(g)
        return None

    def _image(self, part, rid):
        try:
            return QImage.fromData(part.related_part(rid).blob)
        except Exception:
            return QImage()

    def _paint_fill(self, fill, rect, path, part):
        if fill is None or fill[0] in ("none", "group"):
            return
        if fill[0] == "blip":
            img = self._image(part, fill[1])
            if not img.isNull():
                self.p.save()
                self.p.setClipPath(path)
                self.p.drawImage(rect, img)
                self.p.restore()
            return
        br = self._brush(fill, rect, part)
        if br is not None:
            self.p.fillPath(path, br)

    # --- arka plan
    def background(self, slide, W, H):
        rect = QRectF(0, 0, W, H)
        for obj in (slide, slide.slide_layout, slide.slide_layout.slide_master):
            bg = obj._element.find("p:cSld/p:bg", NS)
            if bg is None:
                continue
            bgpr = bg.find("p:bgPr", NS)
            fill = None
            if bgpr is not None:
                fill = fill_from(bgpr, self.theme)
            else:
                ref = bg.find("p:bgRef", NS)
                if ref is not None:
                    col = color_from(ref, self.theme)
                    fill = ("solid", col) if col is not None else None
            if fill is not None:
                path = QPainterPath(); path.addRect(rect)
                self.p.fillRect(rect, QColor("white"))
                self._paint_fill(fill, rect, path, obj.part)
                return self._lum(fill)
        self.p.fillRect(rect, QColor("white"))
        return 1.0

    @staticmethod
    def _lum(fill):
        if fill and fill[0] == "solid":
            c = fill[1]
            return 0.299 * c.redF() + 0.587 * c.greenF() + 0.114 * c.blueF()
        if fill and fill[0] == "grad":
            c = fill[1][0][0][1]
            return 0.299 * c.redF() + 0.587 * c.greenF() + 0.114 * c.blueF()
        return 1.0

    # --- slayt
    def slide(self, slide, W, H):
        self.p.save()
        self.p.setRenderHint(QPainter.Antialiasing)
        self.p.setRenderHint(QPainter.SmoothPixmapTransform)
        self.background(slide, W, H)
        layout = slide.slide_layout
        master = layout.slide_master
        show_master_on_slide = slide._element.get("showMasterSp") != "0"
        show_master_on_layout = layout._element.get("showMasterSp") != "0"
        if show_master_on_slide:
            if show_master_on_layout:
                self.shapes(master.shapes, master, decorations_only=True)
            self.shapes(layout.shapes, layout, decorations_only=True)
        self.shapes(slide.shapes, slide)
        self.p.restore()

    def shapes(self, shapes, owner, decorations_only=False):
        for sh in shapes:
            try:
                if decorations_only and sh.is_placeholder:
                    continue
                self.shape(sh, owner)
            except Exception:
                continue

    def _xfrm(self, sh):
        try:
            x, y, w, h = _px(sh.left or 0), _px(sh.top or 0), _px(sh.width or 0), _px(sh.height or 0)
        except Exception:
            x = y = w = h = 0
        return QRectF(x, y, w, h)

    def shape(self, sh, owner):
        el = sh._element
        cnv = el.find(".//p:cNvPr", NS)
        if cnv is not None and cnv.get("hidden") in ("1", "true"):
            return
        rect = self._xfrm(sh)
        tag = _ln(el)
        self.p.save()
        rot = 0.0
        try:
            rot = float(sh.rotation or 0)
        except Exception:
            pass
        if rot:
            c = rect.center()
            self.p.translate(c); self.p.rotate(rot); self.p.translate(-c)
        try:
            if tag == "grpSp":
                self.group(sh, owner, rect)
            elif tag == "pic":
                self.picture(sh, owner, rect)
            elif tag == "graphicFrame":
                if getattr(sh, "has_table", False) and sh.has_table:
                    self.table(sh, owner, rect)
                elif getattr(sh, "has_chart", False) and sh.has_chart:
                    self.p.setPen(QPen(QColor(160, 160, 160), 1, Qt.DashLine))
                    self.p.drawRect(rect)
                    self.p.drawText(rect, Qt.AlignCenter, tr("Grafik"))
            elif tag in ("sp", "cxnSp"):
                self.autoshape(sh, owner, rect, connector=(tag == "cxnSp"))
        finally:
            self.p.restore()

    def group(self, sh, owner, rect):
        x = sh._element.find("p:grpSpPr/a:xfrm", NS)
        if x is not None:
            off, ext = x.find("a:off", NS), x.find("a:ext", NS)
            choff, chext = x.find("a:chOff", NS), x.find("a:chExt", NS)
            if None not in (off, ext, choff, chext):
                cw, ch = float(chext.get("cx")) or 1, float(chext.get("cy")) or 1
                self.p.translate(_px(off.get("x")), _px(off.get("y")))
                self.p.scale(float(ext.get("cx")) / cw if cw else 1, float(ext.get("cy")) / ch if ch else 1)
                self.p.translate(-_px(choff.get("x")), -_px(choff.get("y")))
        self.shapes(sh.shapes, owner)

    def picture(self, sh, owner, rect):
        blip = sh._element.find(".//a:blip", NS)
        if blip is None:
            return
        img = self._image(sh.part, blip.get(f"{{{R}}}embed"))
        if img.isNull():
            return
        src = QRectF(0, 0, img.width(), img.height())
        try:
            cl, cr, ct, cb = sh.crop_left, sh.crop_right, sh.crop_top, sh.crop_bottom
            src = QRectF(img.width() * cl, img.height() * ct,
                         img.width() * (1 - cl - cr), img.height() * (1 - ct - cb))
        except Exception:
            pass
        geom = sh._element.find("p:spPr/a:prstGeom", NS)
        if geom is not None and geom.get("prst") in ("ellipse", "roundRect"):
            path = self._geom_path(geom.get("prst"), rect, geom)
            self.p.setClipPath(path)
        self.p.drawImage(rect, img, src)

    # --- geometri
    def _geom_path(self, prst, r: QRectF, geom_el=None):
        path = QPainterPath()
        x, y, w, h = r.x(), r.y(), r.width(), r.height()
        if prst == "ellipse":
            path.addEllipse(r)
        elif prst in ("roundRect", "round2SameRect"):
            adj = 16667
            if geom_el is not None:
                gd = geom_el.find("a:avLst/a:gd", NS)
                if gd is not None and gd.get("fmla", "").startswith("val "):
                    adj = int(gd.get("fmla")[4:])
            rad = min(w, h) * adj / 100000.0
            path.addRoundedRect(r, rad, rad)
        elif prst in ("triangle", "isoTriangle"):
            path.moveTo(x + w / 2, y); path.lineTo(x + w, y + h); path.lineTo(x, y + h); path.closeSubpath()
        elif prst == "rtTriangle":
            path.moveTo(x, y); path.lineTo(x + w, y + h); path.lineTo(x, y + h); path.closeSubpath()
        elif prst == "diamond":
            path.moveTo(x + w / 2, y); path.lineTo(x + w, y + h / 2); path.lineTo(x + w / 2, y + h)
            path.lineTo(x, y + h / 2); path.closeSubpath()
        elif prst == "parallelogram":
            o = min(w, h) * 0.25
            path.moveTo(x + o, y); path.lineTo(x + w, y); path.lineTo(x + w - o, y + h); path.lineTo(x, y + h)
            path.closeSubpath()
        elif prst in ("homePlate", "chevron"):
            o = min(w, h) * 0.5
            path.moveTo(x, y); path.lineTo(x + w - o, y); path.lineTo(x + w, y + h / 2)
            path.lineTo(x + w - o, y + h); path.lineTo(x, y + h)
            if prst == "chevron":
                path.lineTo(x + o, y + h / 2)
            path.closeSubpath()
        elif prst in ("rightArrow", "leftArrow"):
            hw = min(w, h) * 0.5
            if prst == "rightArrow":
                path.moveTo(x, y + h * 0.25); path.lineTo(x + w - hw, y + h * 0.25); path.lineTo(x + w - hw, y)
                path.lineTo(x + w, y + h / 2); path.lineTo(x + w - hw, y + h); path.lineTo(x + w - hw, y + h * 0.75)
                path.lineTo(x, y + h * 0.75)
            else:
                path.moveTo(x + w, y + h * 0.25); path.lineTo(x + hw, y + h * 0.25); path.lineTo(x + hw, y)
                path.lineTo(x, y + h / 2); path.lineTo(x + hw, y + h); path.lineTo(x + hw, y + h * 0.75)
                path.lineTo(x + w, y + h * 0.75)
            path.closeSubpath()
        else:
            path.addRect(r)
        return path

    def _cust_path(self, cust, r: QRectF):
        path = QPainterPath()
        for pth in cust.findall("a:pathLst/a:path", NS):
            pw = float(pth.get("w") or 0) or r.width() * EMU_PX
            ph = float(pth.get("h") or 0) or r.height() * EMU_PX
            sx, sy = r.width() / pw if pw else 1, r.height() / ph if ph else 1

            def pt(e):
                return QPointF(r.x() + float(e.get("x")) * sx, r.y() + float(e.get("y")) * sy)
            for cmd in pth:
                n = _ln(cmd)
                pts = cmd.findall("a:pt", NS)
                if n == "moveTo" and pts:
                    path.moveTo(pt(pts[0]))
                elif n == "lnTo" and pts:
                    path.lineTo(pt(pts[0]))
                elif n == "cubicBezTo" and len(pts) == 3:
                    path.cubicTo(pt(pts[0]), pt(pts[1]), pt(pts[2]))
                elif n == "quadBezTo" and len(pts) == 2:
                    path.quadTo(pt(pts[0]), pt(pts[1]))
                elif n == "close":
                    path.closeSubpath()
        return path

    def autoshape(self, sh, owner, rect, connector=False):
        el = sh._element
        sppr = el.find("p:spPr", NS)
        style = el.find("p:style", NS)
        # dolgu
        fill = fill_from(sppr, self.theme) if sppr is not None else None
        if fill is None and style is not None:
            fr = style.find("a:fillRef", NS)
            if fr is not None and fr.get("idx") not in (None, "0"):
                col = color_from(fr, self.theme)
                if col is not None:
                    fill = ("solid", col)
        # çizgi
        pen = None
        ln = sppr.find("a:ln", NS) if sppr is not None else None
        lw = int(ln.get("w")) / EMU_PX if ln is not None and ln.get("w") else 1.0
        lfill = fill_from(ln, self.theme) if ln is not None else None
        if lfill is not None and lfill[0] == "solid":
            pen = QPen(lfill[1], max(0.5, lw))
        elif lfill is None and style is not None:
            lr = style.find("a:lnRef", NS)
            if lr is not None and lr.get("idx") not in (None, "0"):
                col = color_from(lr, self.theme)
                if col is not None:
                    pen = QPen(col, max(0.5, lw if ln is not None and ln.get("w") else 1.0))
        geom = sppr.find("a:prstGeom", NS) if sppr is not None else None
        cust = sppr.find("a:custGeom", NS) if sppr is not None else None
        prst = geom.get("prst") if geom is not None else "rect"
        if connector or prst in ("line", "straightConnector1", "bentConnector3", "curvedConnector3"):
            if pen is not None:
                xf = el.find(".//a:xfrm", NS)
                fh = xf is not None and xf.get("flipH") == "1"
                fv = xf is not None and xf.get("flipV") == "1"
                x1, x2 = (rect.right(), rect.left()) if fh else (rect.left(), rect.right())
                y1, y2 = (rect.bottom(), rect.top()) if fv else (rect.top(), rect.bottom())
                self.p.setPen(pen)
                self.p.drawLine(QPointF(x1, y1), QPointF(x2, y2))
            return
        path = self._cust_path(cust, rect) if cust is not None else self._geom_path(prst, rect, geom)
        xf = sppr.find("a:xfrm", NS) if sppr is not None else None
        fh = xf is not None and xf.get("flipH") in ("1", "true")
        fv = xf is not None and xf.get("flipV") in ("1", "true")
        self.p.save()
        if fh or fv:
            c = rect.center()
            self.p.translate(c); self.p.scale(-1 if fh else 1, -1 if fv else 1); self.p.translate(-c)
        self._paint_fill(fill, rect, path, sh.part)
        if pen is not None:
            self.p.strokePath(path, pen)
        self.p.restore()
        if getattr(sh, "has_text_frame", False) and sh.has_text_frame:
            font_col = None
            if style is not None:
                font_col = color_from(style.find("a:fontRef", NS), self.theme)
            self.text(sh, rect, el.find("p:txBody", NS), fill, default_color=font_col)

    # --- tablo
    def table(self, sh, owner, rect):
        tbl = sh.table
        widths = [_px(c.width) for c in tbl.columns]
        heights = [_px(r.height) for r in tbl.rows]
        y = rect.y()
        for ri, row in enumerate(tbl.rows):
            x = rect.x()
            for ci, cell in enumerate(row.cells):
                cr = QRectF(x, y, widths[ci], heights[ri])
                tcpr = cell._tc.find("a:tcPr", NS)
                fill = fill_from(tcpr, self.theme) if tcpr is not None else None
                if fill is None:
                    fill = ("solid", QColor(self.theme.colors["accent1"]) if ri == 0 else
                            (QColor(233, 235, 245) if ri % 2 else QColor(207, 213, 234)))
                path = QPainterPath(); path.addRect(cr)
                self._paint_fill(fill, cr, path, sh.part)
                self.p.setPen(QPen(QColor(255, 255, 255), 1))
                self.p.drawRect(cr)
                self.text(None, cr, cell._tc.find("a:txBody", NS), fill,
                          default_color=QColor("white") if ri == 0 and fill[0] == "solid" and self._lum(fill) < 0.5 else None)
                x += widths[ci]
            y += heights[ri]

    # --- metin
    def _chain(self, sh):
        """Yer tutucu miras zinciri: [slayt şekli, düzen yer tutucusu, ana yer tutucu]."""
        chain = []
        cur = sh
        for _ in range(3):
            if cur is None:
                break
            chain.append(cur._element)
            cur = getattr(cur, "_base_placeholder", None) if getattr(cur, "is_placeholder", False) else None
        return chain

    def _master_style(self, sh):
        master = self.prs.slide_masters[0]
        tx = master._element.find("p:txStyles", NS)
        if tx is None:
            return None
        if sh is not None and getattr(sh, "is_placeholder", False):
            t = sh._element.find(".//p:nvPr/p:ph", NS)
            ptype = t.get("type", "body") if t is not None else "body"
            if ptype in TITLE_TYPES:
                return tx.find("p:titleStyle", NS)
            if ptype in ("body", "subTitle", "obj"):
                return tx.find("p:bodyStyle", NS)
            return tx.find("p:otherStyle", NS)
        return tx.find("p:otherStyle", NS)

    def _ph_type(self, sh):
        if sh is None or not getattr(sh, "is_placeholder", False):
            return None
        t = sh._element.find(".//p:nvPr/p:ph", NS)
        return (t.get("type") or "body") if t is not None else None

    def _lvl(self, sources, lvl):
        """Seviye özelliklerini (boyut, hizalama, renk, madde) birleştir."""
        out = {}
        for lst in sources:
            if lst is None:
                continue
            pp = lst.find(f"a:lvl{lvl + 1}pPr", NS)
            if pp is None:
                continue
            self._merge_ppr(out, pp)
        return out

    def _merge_ppr(self, out, pp):
        for key in ("algn", "marL", "indent"):
            if key not in out and pp.get(key) is not None:
                out[key] = pp.get(key)
        if "bu" not in out:
            if pp.find("a:buNone", NS) is not None:
                out["bu"] = None
            else:
                bc = pp.find("a:buChar", NS)
                if bc is not None:
                    out["bu"] = bc.get("char", "•")
                elif pp.find("a:buAutoNum", NS) is not None:
                    out["bu"] = "#"
        sb = pp.find("a:spcBef/a:spcPts", NS)
        if "spcBef" not in out and sb is not None:
            out["spcBef"] = int(sb.get("val")) / 100.0
        lsp = pp.find("a:lnSpc/a:spcPct", NS)
        if "lnSpc" not in out and lsp is not None:
            out["lnSpc"] = int(lsp.get("val")) / 100000.0
        d = pp.find("a:defRPr", NS)
        if d is not None:
            self._merge_rpr(out, d)

    def _merge_rpr(self, out, r):
        if "sz" not in out and r.get("sz"):
            out["sz"] = int(r.get("sz")) / 100.0
        if "b" not in out and r.get("b") is not None:
            out["b"] = r.get("b") in ("1", "true")
        if "i" not in out and r.get("i") is not None:
            out["i"] = r.get("i") in ("1", "true")
        if "u" not in out and r.get("u") not in (None, "none"):
            out["u"] = True
        if "color" not in out:
            sf = r.find("a:solidFill", NS)
            if sf is not None:
                col = color_from(sf, self.theme)
                if col is not None:
                    out["color"] = col
        if "font" not in out:
            lat = r.find("a:latin", NS)
            if lat is not None and lat.get("typeface"):
                out["font"] = self.theme.font(lat.get("typeface"))

    def text(self, sh, rect, txbody, fill, default_color=None):
        if txbody is None:
            return
        paras = txbody.findall("a:p", NS)
        if not any((r.text or "").strip() for p in paras for r in p.iter(f"{{{A}}}t")):
            return
        chain = self._chain(sh) if sh is not None else [None]
        ptype = self._ph_type(sh)
        # bodyPr özellikleri: zincirde ilk tanımlı olan
        body_attrs, autofit_scale, autofit = {}, 1.0, False
        bodies = [txbody.find("a:bodyPr", NS)] + [
            (c.find("p:txBody/a:bodyPr", NS) if c is not None else None) for c in chain[1:]]
        for b in bodies:
            if b is None:
                continue
            for k in ("anchor", "lIns", "rIns", "tIns", "bIns", "wrap", "vert"):
                if k not in body_attrs and b.get(k) is not None:
                    body_attrs[k] = b.get(k)
            na = b.find("a:normAutofit", NS)
            if na is not None and not autofit:
                autofit = True
                if na.get("fontScale"):
                    autofit_scale = int(na.get("fontScale")) / 100000.0
        lst_sources = [txbody.find("a:lstStyle", NS)] + [
            (c.find("p:txBody/a:lstStyle", NS) if c is not None else None) for c in chain[1:]]
        lst_sources.append(self._master_style(sh))
        is_body_ph = ptype in ("body", "obj") or (ptype is not None and ptype not in TITLE_TYPES
                                                  and ptype not in ("subTitle", "ctrTitle", "dt", "ftr", "sldNum"))
        lum = self._lum(fill) if fill and fill[0] in ("solid", "grad") else None
        base_font = self.theme.major if ptype in TITLE_TYPES else self.theme.minor

        l_ins = _px(body_attrs.get("lIns", 91440)); r_ins = _px(body_attrs.get("rIns", 91440))
        t_ins = _px(body_attrs.get("tIns", 45720)); b_ins = _px(body_attrs.get("bIns", 45720))
        inner = rect.adjusted(l_ins, t_ins, -r_ins, -b_ins)
        if inner.width() <= 2 or inner.height() <= 0:
            inner = QRectF(rect)
        wrap = body_attrs.get("wrap") != "none"

        def build(scale):
            parts = []
            counters = {}
            for p in paras:
                ppr = p.find("a:pPr", NS)
                lvl = int(ppr.get("lvl", "0")) if ppr is not None else 0
                props = {}
                if ppr is not None:
                    self._merge_ppr(props, ppr)
                for k, v in self._lvl(lst_sources, lvl).items():
                    props.setdefault(k, v)
                size = props.get("sz") or (44.0 if ptype in TITLE_TYPES else (24.0 if ptype else 18.0))
                algn = {"ctr": "center", "r": "right", "just": "justify", "dist": "justify"}.get(props.get("algn"), "left")
                marl = _px(props.get("marL", 0)); indent = _px(props.get("indent", 0))
                runs_html = []
                first_size = None
                for r in p:
                    n = _ln(r)
                    if n not in ("r", "fld", "br"):
                        continue
                    if n == "br":
                        runs_html.append("<br/>"); continue
                    t = r.find("a:t", NS)
                    txt = t.text if t is not None and t.text else ""
                    rp = {}
                    rpr = r.find("a:rPr", NS)
                    if rpr is not None:
                        self._merge_rpr(rp, rpr)
                    explicit_color = rp.get("color")
                    for k in ("sz", "b", "i", "u", "color", "font"):
                        if k not in rp and k in props:
                            rp[k] = props[k]
                    sz = (rp.get("sz") or size) * scale
                    first_size = first_size or sz
                    col = explicit_color or default_color or rp.get("color")
                    if col is None:
                        col = QColor("white") if (lum is not None and lum < 0.45) else QColor("black")
                    font = rp.get("font") or base_font
                    css = (f"font-family:'{html.escape(font)}'; font-size:{sz * 96 / 72:.1f}px; color:{col.name()};")
                    if rp.get("b"):
                        css += "font-weight:bold;"
                    if rp.get("i"):
                        css += "font-style:italic;"
                    if rp.get("u"):
                        css += "text-decoration:underline;"
                    runs_html.append(f'<span style="{css}">{html.escape(txt)}</span>')
                if not runs_html:
                    end = p.find("a:endParaRPr", NS)
                    sz = (int(end.get("sz")) / 100.0 if end is not None and end.get("sz") else size) * scale
                    runs_html.append(f'<span style="font-size:{sz * 96 / 72:.1f}px;">&nbsp;</span>')
                    first_size = sz
                bullet = ""
                has_text = any((t.text or "").strip() for t in p.iter(f"{{{A}}}t"))
                bu = props.get("bu", "•" if is_body_ph else None)
                if has_text and bu:
                    if bu == "#":
                        counters[lvl] = counters.get(lvl, 0) + 1
                        bu = f"{counters[lvl]}."
                    bsz = (first_size or size * scale) * 96 / 72
                    bullet = f'<span style="font-size:{bsz:.1f}px;">{html.escape(bu)}&nbsp;&nbsp;</span>'
                    if not marl:
                        marl = (lvl + 1) * 28 * scale
                        indent = -20 * scale
                spc = props.get("spcBef", (10.0 if is_body_ph else 0.0)) * scale * 96 / 72
                lh = props.get("lnSpc", 0.9 if ptype in TITLE_TYPES else 1.0)
                parts.append(
                    f'<p align="{algn}" style="margin-top:{spc:.1f}px; margin-bottom:0; margin-left:{marl:.1f}px;'
                    f' text-indent:{indent:.1f}px; line-height:{int(lh * 100)}%;">{bullet}{"".join(runs_html)}</p>')
            doc = QTextDocument()
            doc.setDocumentMargin(0)
            opt = QTextOption()
            opt.setWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere if wrap else QTextOption.NoWrap)
            doc.setDefaultTextOption(opt)
            doc.setHtml("<body>" + "".join(parts) + "</body>")
            doc.setTextWidth(inner.width() if wrap else -1)
            return doc

        scale = autofit_scale
        doc = build(scale)
        if autofit:
            for _ in range(8):
                if doc.size().height() <= inner.height() + 1 or scale < 0.35:
                    break
                scale *= 0.88
                doc = build(scale)
        h = doc.size().height()
        anchor = body_attrs.get("anchor", "t")
        if ptype == "ctrTitle" and "anchor" not in body_attrs:
            anchor = "b"
        y = inner.y()
        if anchor == "ctr":
            y = inner.y() + (inner.height() - h) / 2
        elif anchor == "b":
            y = inner.bottom() - h
        x = inner.x()
        if not wrap:
            # sarma yoksa yatay hizalamayı kutuya göre yap
            w = doc.size().width()
            if w < inner.width():
                algn0 = doc.firstBlock().blockFormat().alignment()
                if algn0 & Qt.AlignHCenter:
                    x = inner.x() + (inner.width() - w) / 2
                elif algn0 & Qt.AlignRight:
                    x = inner.right() - w
        self.p.save()
        self.p.translate(x, y)
        doc.drawContents(self.p)
        self.p.restore()


def _open(src: str):
    """PPTX / PPSX / POTX / PPTM dosyasını aç (python-pptx yalnızca .pptx içerik türünü kabul eder)."""
    try:
        return Presentation(src)
    except ValueError:
        import io
        import zipfile
        buf = io.BytesIO()
        with zipfile.ZipFile(src) as zin, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
            for info in zin.infolist():
                data = zin.read(info.filename)
                if info.filename == "[Content_Types].xml":
                    txt = data.decode("utf-8")
                    for kind in ("slideshow.main+xml", "template.main+xml",
                                 "presentation.macroEnabled.main+xml", "slideshow.macroEnabled.main+xml",
                                 "template.macroEnabled.main+xml"):
                        txt = txt.replace("presentationml." + kind, "presentationml.presentation.main+xml")
                    txt = txt.replace("application/vnd.ms-powerpoint.presentation.main+xml",
                                      "application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml")
                    data = txt.encode("utf-8")
                zout.writestr(info, data)
        buf.seek(0)
        return Presentation(buf)


def render_pptx_to_pdf(src: str, out: str):
    prs = _open(src)
    W, H = prs.slide_width / EMU_PX, prs.slide_height / EMU_PX
    writer = QPdfWriter(out)
    writer.setResolution(96)
    writer.setPageSize(QPageSize(QSizeF(W * 72 / 96, H * 72 / 96), QPageSize.Point))
    writer.setPageMargins(QMarginsF(0, 0, 0, 0))
    writer.setTitle("xMix")
    painter = QPainter(writer)
    try:
        rnd = Renderer(prs, painter)
        # cihaz boyutu ile slayt boyutu arasında küçük yuvarlama farklarını düzelt
        sx = painter.device().width() / W if W else 1
        sy = painter.device().height() / H if H else 1
        slides = list(prs.slides)
        if not slides:
            painter.fillRect(QRectF(0, 0, painter.device().width(), painter.device().height()), QColor("white"))
        for i, slide in enumerate(slides):
            if i:
                writer.newPage()
            painter.save()
            painter.scale(sx, sy)
            try:
                rnd.slide(slide, W, H)
            except Exception:
                pass
            painter.restore()
    finally:
        painter.end()
