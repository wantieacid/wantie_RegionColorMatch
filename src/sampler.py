"""Embedded in the RegionColorMatch ToolSet. Runs only when recording a sample."""
import colorsys
import math
import re
import xml.etree.ElementTree as ET

import nuke


def pixel_box(bounds, source):
    fmt = source.format()
    w, h, pa = fmt.width(), fmt.height(), fmt.pixelAspect()
    x0, y0, x1, y1 = bounds
    # Viewer picker coordinates are centred, in units of half the displayed width.
    xs = sorted(round((x + 1) * w / 2) for x in (x0, x1))
    ys = sorted(round((h + y * w * pa) / 2) for y in (y0, y1))
    data = source.bbox()
    box = (max(0, data.x(), xs[0]), max(0, data.y(), ys[0]),
           min(w, data.x() + data.w(), xs[1]), min(h, data.y() + data.h(), ys[1]))
    if box[0] >= box[2] or box[1] >= box[3]:
        raise ValueError("框内没有可采样的像素。请在画面内按 Ctrl+Shift 拖一个矩形。")
    return tuple(map(int, box))


def mean_rgba(source, box, frame, view):
    if not all("rgba." + c in source.channels() for c in ("red", "green", "blue")):
        raise ValueError("所选输入缺少 RGB 通道。请在 Viewer 的 A 输入显示彩色素材。")
    with source.parent():
        curve = nuke.nodes.CurveTool(inputs=[source], operation="Avg Intensities", channels="rgba")
        try:
            for i, value in enumerate(box):
                curve["ROI"].setValue(value, i)
            nuke.execute(curve, frame, frame, 1, [view])
            if curve.hasError() or not curve["intensitydata"].isAnimated():
                raise ValueError("Nuke 未能完成区域分析。请检查当前帧的输入图像。")
            rgba = tuple(curve["intensitydata"].valueAt(frame, i, view) for i in range(4))
        finally:
            nuke.delete(curve)
    if not all(math.isfinite(c) for c in rgba[:3]):
        raise ValueError("取样区域含有无效颜色值。请重新框选。")
    return rgba


def swatch(rgb):
    def srgb(value):
        value = min(1, max(0, value))
        encoded = 12.92 * value if value <= .0031308 else 1.055 * value**(1 / 2.4) - .055
        return round(255 * encoded)
    return "#{:02x}{:02x}{:02x}".format(*(srgb(c) for c in rgb))


def calculated_readout(rgba):
    r, g, b, a = rgba
    h, s, v = colorsys.rgb_to_hsv(*(max(0, c) for c in (r, g, b)))
    luma = .2126*r + .7152*g + .0722*b
    return ([format(c, ".5f") for c in rgba],
            [format(360*h, ".0f"), format(s, ".2f"), format(v, ".2f"), format(luma, ".5f")],
            swatch((r, g, b)))


def status_readout(viewer_node):
    """Read the text and chip painted by Nuke 16's visible Viewer status bar."""
    if not nuke.GUI:
        return None
    from PySide6 import QtCore, QtGui, QtSvg, QtWidgets

    panels = [w for w in QtWidgets.QApplication.allWidgets()
              if w.metaObject().className() == "Viewer_Window" and w.isVisible()
              and w.windowTitle() in (viewer_node.name(), viewer_node.fullName())]
    if len(panels) != 1:
        return None
    bars = [w for w in panels[0].findChildren(QtWidgets.QWidget)
            if w.metaObject().className() == "Foundry::UI::ImageStatsWidget"
            and w.isVisible() and w.height() > 0]
    if len(bars) != 1:
        return None
    bar = bars[0]
    buffer = QtCore.QBuffer()
    buffer.open(QtCore.QIODevice.OpenModeFlag.WriteOnly)
    generator = QtSvg.QSvgGenerator()
    generator.setOutputDevice(buffer)
    generator.setSize(bar.size())
    generator.setViewBox(bar.rect())
    bar.render(generator, QtCore.QPoint(), QtGui.QRegion(),
               QtWidgets.QWidget.RenderFlag.DrawWindowBackground)
    svg = ET.fromstring(bytes(buffer.data()))
    words = " ".join("".join(el.itertext()).strip() for el in svg.findall(".//{*}text"))
    number = r"([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)"
    pattern = r"\s+".join([number]*4) + r"\s+" + r"\s*".join(
        key + r"\s*:\s*" + number for key in "HSVL")
    match = re.search(pattern, words)
    if not match:
        return None
    values = match.groups()
    chip = swatch([float(c) for c in values[:3]])
    for group in svg.iter():
        for rect in group.findall("{*}rect"):
            width = float(rect.get("width", 0))
            height = float(rect.get("height", 0))
            fill = rect.get("fill", group.get("fill", ""))
            if 0 < height <= bar.height() and height <= width <= 4*height and re.fullmatch(r"#[\da-fA-F]{6}", fill):
                chip = fill
    return values[:4], values[4:], chip


def history_row(role, readout):
    rgba, hsvl, chip = readout
    fields = ["参考" if role == "ref" else "素材"]
    for color, value in zip(("#ff5050", "#40db67", "#49a6ff", "#eeeeee"), rgba):
        fields.append('<font color="{}">{}</font>'.format(color, value))
    fields.append('<font color="{}">██</font>'.format(chip))
    fields.extend(key + ":" + value for key, value in zip("HSVL", hsvl))
    return "<nobr>" + "&nbsp;".join(fields) + "</nobr>"


def record(node, role, viewer):
    if viewer is None:
        raise ValueError("请先在 Viewer 显示画面并按 Ctrl+Shift 框选。")
    if nuke.root().proxy():
        raise ValueError("请关闭工程的 Proxy 模式，重新框选后按记录。")
    v = viewer.node()
    slot = viewer.activeInput()
    shown = v.input(slot) if slot is not None and slot >= 0 else None
    if shown is None:
        raise ValueError("请把要取样的画面接到 Viewer 的 A 输入。")
    picker = v["colour_sample_bbox"]
    if not picker.notDefault() and not v["samplepoints"].value():
        raise ValueError("尚未检测到取色框。请在 Viewer 按 Ctrl+Shift 拖选后再记录。")
    source = shown
    if role == "plate":
        source = node.input(0)
        if source is None or shown not in (source, node):
            raise ValueError("请把素材接到 Plate，并在 Viewer A 显示该素材或本节点的输出，再框选门板。")
    frame, view = nuke.frame(), viewer.view()
    box = pixel_box(picker.value(), source)
    try:
        readout = status_readout(v)
    except (ImportError, RuntimeError, AttributeError, TypeError, ValueError, ET.ParseError):
        readout = None
    # Keep temporary analysis nodes out of the artist's undo history.
    nuke.Undo.disable()
    try:
        rgba = mean_rgba(source, box, frame, view)
        if readout is None:
            shown_rgba = rgba if shown == source else mean_rgba(shown, box, frame, view)
            readout = calculated_readout(shown_rgba)
    finally:
        nuke.Undo.enable()
    row = history_row(role, readout)
    history = node["sample_history"]
    with nuke.Undo("记录参考色" if role == "ref" else "记录素材色"):
        node[role + "_rgb"].setValue(list(rgba[:3]))
        rows = "<br>".join(filter(None, (history.value(), row)))
        if node.knob("saved_history"):
            node["saved_history"].setValue(rows)
        history.setValue(rows)
        if role == "plate":
            for i, value in enumerate(box):
                node["plate_box"].setValue(value, i)
        node[role + "_saved"].setValue(True)


def capture(node, role):
    try:
        record(node, role, nuke.activeViewer())
    except (RuntimeError, ValueError) as error:
        nuke.message(str(error))
