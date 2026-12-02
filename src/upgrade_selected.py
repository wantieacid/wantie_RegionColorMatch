"""Run inside Nuke to update an existing RegionColorMatch panel in place."""
from pathlib import Path

import nuke


def upgrade_selected():
    nodes = nuke.selectedNodes()
    if len(nodes) != 1:
        raise ValueError("请在节点图选中一个旧版 RegionColorMatch。")
    node = nodes[0]
    if node.knob("sample_history"):
        return
    required = ("sampling_code", "ref_details", "plate_details", "ref_rgb", "plate_rgb",
                "ref_saved", "plate_saved", "capture_ref", "capture_plate", "plate_box")
    if node.Class() != "Group" or not all(node.knob(k) for k in required):
        raise ValueError("所选节点不是旧版 RegionColorMatch。")
    code = Path(__file__).with_name("sampler.py").read_text(encoding="utf-8")
    scope = {}
    exec(code, scope)
    rows = []
    for role in ("ref", "plate"):
        if node[role + "_saved"].value():
            rgb = node[role + "_rgb"].value()[:3]
            rgba, hsvl, chip = scope["calculated_readout"]((*rgb, 0))
            rgba[3] = "—"  # The previous version only stored RGB.
            rows.append(scope["history_row"](role, (rgba, hsvl, chip)))
    with nuke.Undo("更新区域匹色记录区"):
        history = nuke.Text_Knob("sample_history", "", "<br>".join(rows))
        node.addKnob(history)
        for role in ("ref", "plate"):
            node[role + "_rgb"].setVisible(False)
            node[role + "_details"].setVisible(False)
        node["sampling_code"].setCommand(code)
        node["capture_plate"].clearFlag(nuke.STARTLINE)


if __name__ == "__main__":
    upgrade_selected()
