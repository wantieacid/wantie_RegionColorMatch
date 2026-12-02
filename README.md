# wantie_RegionColorMatch · Nuke 区域匹色

给门板对色时，我经常要把 Viewer 右下角的数值抄到 Sticky Note，再回来调 Grade。这个节点把取样和调色放在一起：**框一次参考色，再框一次门板，就能对齐两个选区的平均 RGB。** 参考色和素材色各占一行，显示 RGBA、色块和 HSVL。重新记录时原位更新对应一行，当前两行随工程保存。

**[下载 v1.0.1 安装包（ZIP）](https://github.com/wantieacid/wantie_RegionColorMatch/releases/download/v1.0.1/wantie_RegionColorMatch-v1.0.1.zip)** · [中文使用说明](使用说明.md) · [版本发布页](https://github.com/wantieacid/wantie_RegionColorMatch/releases/latest)

实测环境为 **Windows · Nuke 16.0v5**。其他版本及平台尚未验证。

![同一帧门板的匹色对照：左侧方框标出取样位置，右侧用门板遮罩把棕色匹配到青绿色；下方展示节点记录的参考色与素材色。](docs/demo/door-match.gif)

*用 v1.0.0 渲染的合成测试画面。左图白框决定从哪里取色，预先接好的门板遮罩决定哪里受调色；右图演示 Gain 的混合强度从 0 到 1。下方保留采样时的原始读数。*

## 安装

1. 解压安装包，将 `ToolSets` 文件夹和 `wantie_RegionColorMatch.gizmo` 复制到用户的 `.nuke` 目录。Windows 可在资源管理器地址栏输入 `%USERPROFILE%\.nuke`；已有的 `ToolSets` 文件夹可以合并。
2. 重启 Nuke，在节点图按 **Tab** 搜索 `wantie_RegionColorMatch`，也可以从 **ToolSets → wantie** 创建。

## 第一次匹色

1. **取参考色。** 素材接到 **Plate**，在 Viewer A 显示参考画面。全分辨率下按 **Ctrl + Shift** 拖出取样框，点 **记录参考色**。
2. **匹配素材。** 把 Viewer A 切到节点输出，在门板上框一块避开反光的底色，点 **记录素材色并匹配**。默认作用范围是素材取样框。调节 **混合强度** 可以对照前后效果。
3. **扩展到整扇门。** 把门板的 Roto 接到 **Mask**，将 **作用范围** 切为 **Mask 输入 (alpha)**。需要再调对比度或 Gamma 时，点 **打开微调 Grade**。

| 匹配方式 | 适用场景 |
| --- | --- |
| **Offset 偏移** | 给每个通道加上均值差。想移动底色、保留木纹原有的明暗差值时先试它。 |
| **Gain 增益** | 按每个通道的均值比例缩放。门缝需要保持深色时先试它，同时留意高光。 |

只想记色值时，把 **混合强度** 设为 0，两个记录按钮仍可使用。

<details>
<summary>把工程交给别人或送渲染农场时，应该选哪个版本？</summary>

从 **ToolSets → wantie** 创建的 Group 会把节点内容存进工程，可随镜头传递。直接使用外部 Gizmo 类时，打开工程的工作站和渲染机也需要安装同名 `.gizmo`。

</details>

## 修改与署名

作者 **wantie（完铁）**。欢迎使用、修改、商用和分享。分发插件或其重要部分时，请保留 wantie 的版权声明和 MIT 许可全文。如果在作品或教程中介绍这个工具，欢迎署名 **「区域匹色工具：wantie」**。[MIT 许可证](LICENSE)

取样与读数逻辑在 [sampler.py](src/sampler.py)，面板、节点图与打包逻辑在 [build_toolset.py](src/build_toolset.py)。修改后，在仓库根目录用 Nuke 的 Python 运行 `Nuke -t src/build_toolset.py` 即可重新生成 ToolSet、Gizmo 和分享包。

## 自愿赞助

如果这个工具帮你省下了记色值、调镜头的时间，欢迎请我喝杯咖啡。工具免费使用，赞助金额随意。谢谢支持！

| 支付宝 | 微信支付 |
| :---: | :---: |
| <img src="docs/sponsor/alipay.jpg" width="240" alt="wantie 的支付宝收款码"> | <img src="docs/sponsor/wechat-pay.jpg" width="240" alt="wantie 的微信收款码"> |
