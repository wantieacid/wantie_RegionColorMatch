"""Build the portable .nk using Nuke -t src/build_toolset.py."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

import nuke


def make_panel(group):
    group.addKnob(nuke.Tab_Knob("match_tab", "区域匹色"))
    group.addKnob(nuke.Text_Knob("picker_hint", "", "在 Viewer A 按 Ctrl+Shift 拖选，再点对应的记录按钮。"))
    for role, label, button_label in (
        ("ref", "参考 RGB", "记录参考色"),
        ("plate", "素材 RGB", "记录素材色并匹配"),
    ):
        command = ("node = nuke.thisNode()\n"
                   "scope = {}\n"
                   "exec(node['sampling_code'].command(), scope)\n"
                   "scope['capture'](node, %r)" % role)
        button = nuke.PyScript_Knob("capture_" + role, button_label, command)
        if role == "ref":
            button.setFlag(nuke.STARTLINE)
        else:
            button.clearFlag(nuke.STARTLINE)
        group.addKnob(button)
        rgb = nuke.Color_Knob(role + "_rgb", label)
        rgb.setFlag(nuke.INVISIBLE | nuke.NO_ANIMATION)
        rgb.setEnabled(False)
        rgb.setSingleValue(False)
        group.addKnob(rgb)
        saved = nuke.Boolean_Knob(role + "_saved")
        saved.setFlag(nuke.INVISIBLE | nuke.NO_ANIMATION)
        group.addKnob(saved)
    history = nuke.Text_Knob("sample_history", "", "<nobr>参考&nbsp;—</nobr><br><nobr>素材&nbsp;—</nobr>")
    history.setTooltip("参考色、素材色各占一行。重新取样只更新对应一行。")
    group.addKnob(history)
    group.addKnob(nuke.Text_Knob("divider", ""))
    group.addKnob(nuke.Enumeration_Knob("region_mode", "作用范围",
                  ["素材取样框", "整幅画面", "Mask 输入 (alpha)"]))
    group.addKnob(nuke.Enumeration_Knob("method", "匹配方式",
                  ["偏移 Offset", "增益 Gain"]))
    mix = nuke.Double_Knob("amount", "混合强度")
    mix.setRange(0, 1)
    mix.setValue(1)
    group.addKnob(mix)
    group.addKnob(nuke.PyScript_Knob("open_trim", "打开微调 Grade",
                  "nuke.thisNode().node('FineGrade').showControlPanel()"))
    box = nuke.BBox_Knob("plate_box")
    box.setFlag(nuke.INVISIBLE | nuke.NO_ANIMATION)
    group.addKnob(box)
    code = Path(__file__).with_name("sampler.py").read_text(encoding="utf-8")
    sampler = nuke.PyScript_Knob("sampling_code", "", code)
    sampler.setFlag(nuke.INVISIBLE)
    group.addKnob(sampler)


def make_graph(group):
    with group:
        plate = nuke.nodes.Input(name="Plate", number=0, xpos=0, ypos=0)
        mask = nuke.nodes.Input(name="Mask", number=1, xpos=390, ypos=0)
        auto = nuke.nodes.Grade(name="AutoGrade", inputs=[plate], black_clamp=False,
                                xpos=0, ypos=75)
        auto["disable"].setExpression("!parent.ref_saved || !parent.plate_saved")
        auto["multiply"].setSingleValue(False)
        auto["add"].setSingleValue(False)
        for i, ch in enumerate("rgb"):
            src, ref = "parent.plate_rgb." + ch, "parent.ref_rgb." + ch
            use_gain = "parent.method == 1 && abs({0}) > 1e-6 && {0}*{1} >= 0".format(src, ref)
            auto["multiply"].setExpression("({}) ? {}/{} : 1".format(use_gain, ref, src), i)
            auto["add"].setExpression("({}) ? 0 : {}-{}".format(use_gain, ref, src), i)
        trim = nuke.nodes.Grade(name="FineGrade", inputs=[auto], black_clamp=False,
                                xpos=0, ypos=135)
        area = nuke.nodes.Expression(name="SampleArea", inputs=[plate], xpos=210, ypos=75)
        area["expr3"].setValue("parent.region_mode == 1 || "
            "(x >= parent.plate_box.x && x < parent.plate_box.r && "
            "y >= parent.plate_box.y && y < parent.plate_box.t)")
        matte = nuke.nodes.Switch(name="ChooseMatte", inputs=[area, mask], xpos=210, ypos=135)
        matte["which"].setExpression("parent.region_mode == 2")
        blend = nuke.nodes.Keymix(name="ApplyMatch", inputs=[plate, trim, matte], channels="rgb",
                                  xpos=0, ypos=210)
        blend["mix"].setExpression("parent.amount")
        nuke.nodes.Output(inputs=[blend], xpos=0, ypos=275)


def build():
    name = "wantie_RegionColorMatch"
    group = nuke.nodes.Group(name=name)
    group["tile_color"].setValue(0x39746CFF)
    group["help"].setValue("从 Viewer 的 A 输入保存区域均值。匹配取自 Plate 原始输入。"
                           "两次采样可以使用不同的画面、位置和帧。")
    make_panel(group)
    make_graph(group)
    for node in nuke.selectedNodes():
        node.setSelected(False)
    group.setSelected(True)
    project = Path(__file__).resolve().parents[1]
    package = project / name
    toolset = package / "ToolSets" / "wantie" / (name + ".nk")
    toolset.parent.mkdir(parents=True, exist_ok=True)
    # Some Windows builds of nodeCopy cannot open non-ASCII directory names.
    with TemporaryDirectory() as tmp:
        exported = Path(tmp) / toolset.name
        nuke.nodeCopy(exported.as_posix())
        toolset.write_bytes(exported.read_bytes())
    _, marker, body = toolset.read_text(encoding="utf-8").partition("\nGroup {\n")
    if not marker or not body.rstrip().endswith("end_group"):
        raise ValueError("Unexpected Nuke Group export")
    gizmo = package / (name + ".gizmo")
    head, children = body.split("\n}\n", 1)
    header = [line for line in head.splitlines()
              if line.strip() != "selected true" and not line.startswith(" name ")]
    # External Gizmos save instance knobs. Publish the editable Grade values
    # as hidden links so the existing FineGrade panel also survives a reload.
    grade = group.node("FineGrade")
    for knob in ("channels", "blackpoint", "whitepoint", "black", "white", "multiply",
                 "add", "gamma", "reverse", "black_clamp", "white_clamp",
                 "maskChannelMask", "maskChannelInput", "inject", "invert_mask",
                 "fringe", "process_mask", "unpremult", "invert_unpremult",
                 "enable_mix_luminance", "mix_luminance", "mix", "disable"):
        if grade.knob(knob):
            header.append(" addUserKnob {41 trim_%s +INVISIBLE T FineGrade.%s}" % (knob, knob))
    header.extend([
        " addUserKnob {1 saved_history +INVISIBLE}",
        " onCreate {n = nuke.thisNode(); scope = {}; exec(n['sampling_code'].command(), scope); scope['restore_readouts'](n)}",
    ])
    gizmo.write_text("Gizmo {\n inputs 2\n" + "\n".join(header) + "\n}\n" + children,
                     encoding="utf-8")
    with ZipFile(project / (name + "_分享包.zip"), "w", ZIP_DEFLATED) as archive:
        for path in (toolset, gizmo, package / "安装说明.txt"):
            archive.write(path, path.relative_to(package).as_posix())
        archive.write(project / "LICENSE", "LICENSE")


if __name__ == "__main__":
    build()
