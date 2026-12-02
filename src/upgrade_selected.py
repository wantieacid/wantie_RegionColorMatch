"""Run inside Nuke to update an existing RegionColorMatch panel in place."""
from pathlib import Path

import nuke


def upgrade_selected():
    nodes = nuke.selectedNodes()
    if len(nodes) != 1:
        raise ValueError("请在节点图选中一个旧版 RegionColorMatch。")
    node = nodes[0]
    required = ("sampling_code", "picker_hint", "ref_rgb", "plate_rgb",
                "ref_saved", "plate_saved", "capture_ref", "capture_plate", "plate_box")
    if node.Class() != "Group" or not all(node.knob(k) for k in required):
        raise ValueError("所选节点不是旧版 RegionColorMatch。")
    code = Path(__file__).with_name("sampler.py").read_text(encoding="utf-8")
    scope = {}
    exec(code, scope)
    history = node.knob("sample_history")
    previous = history.value() if history is not None else ""
    for role, label in (("ref", "参考"), ("plate", "素材")):
        if node[role + "_saved"].value() and ("<nobr>" + label + "&nbsp;") not in previous:
            rgb = node[role + "_rgb"].value()[:3]
            rgba, hsvl, chip = scope["calculated_readout"]((*rgb, 0))
            rgba[3] = "—"  # The previous version only stored RGB.
            previous += "<br>" + scope["history_row"](role, (rgba, hsvl, chip))
    with nuke.Undo("更新区域匹色记录区"):
        if history is None:
            history = nuke.Text_Knob("sample_history", "", "")
            node.addKnob(history)
        history.setValue(scope["current_rows"](previous))
        history.setTooltip("参考色、素材色各占一行。重新取样只更新对应一行。")
        for role in ("ref", "plate"):
            node[role + "_rgb"].setVisible(False)
            if node.knob(role + "_details"):
                node[role + "_details"].setVisible(False)
        node["sampling_code"].setCommand(code)
        node["capture_plate"].clearFlag(nuke.STARTLINE)


if __name__ == "__main__":
    upgrade_selected()
