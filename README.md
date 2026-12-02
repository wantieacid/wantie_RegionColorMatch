# wantie_RegionColorMatch

一个给 Nuke 合成师用的区域匹色节点。在 Viewer 里框选参考色，再框选素材上的一块区域，就能把两者的平均 RGB 对齐。每次取样都在节点面板追加一行 **RGBA · 色块 · H · S · V · L**，跟随工程保存。

**[下载安装包](https://github.com/wantieacid/wantie_RegionColorMatch/releases/latest) · [中文使用说明](使用说明.md)**

已验证环境：Windows · Nuke 16.0v5。其他版本及平台尚未验证。

## 安装与使用

1. 在 Releases 下载带版本号的插件 ZIP，解压后把 `ToolSets` 文件夹和 `wantie_RegionColorMatch.gizmo` 复制到用户的 `.nuke` 目录。Windows 可在资源管理器中输入 `%USERPROFILE%\.nuke`。
2. 重启 Nuke，选中素材，在 **ToolSets → wantie → wantie_RegionColorMatch** 创建节点。保持全分辨率，在 Viewer A 按 **Ctrl + Shift** 框选参考画面，点 **记录参考色**。
3. 将 Viewer A 切到节点输出，框选素材并点 **记录素材色并匹配**。默认只调整取样框。要给整扇门换色，把门板 Roto 接到 **Mask**，将作用范围切到 **Mask 输入 (alpha)**。

**Offset** 给每个通道加上参考与素材的均值差，保留纹理内部的明暗差值。**Gain** 按每个通道的均值比例缩放，适合希望保住黑位的镜头。两种方式都可以调混合强度，并用内置 Grade 微调。

从 ToolSets 创建的 Group 可随工程传递。直接使用外部 Gizmo 类时，打开工程的工作站和渲染机也需要安装同名 `.gizmo`。

## 修改与署名

作者 **wantie（完铁）**。欢迎使用、修改、商用和分享。分发插件或其重要部分时，请保留 wantie 的版权声明和 MIT 许可全文。如果在作品或教程中介绍这个工具，欢迎署名 **「区域匹色工具：wantie」**。[MIT 许可证](LICENSE)

取样与读数逻辑在 [sampler.py](src/sampler.py)，面板、节点图与打包逻辑在 [build_toolset.py](src/build_toolset.py)。修改后，在仓库根目录用 Nuke 的 Python 运行 `Nuke -t src/build_toolset.py` 即可重新生成 ToolSet、Gizmo 和分享包。

## 自愿赞助

如果这个工具帮你省下了记色值、调镜头的时间，欢迎请我喝杯咖啡。工具免费使用，赞助金额随意。谢谢支持！

| 支付宝 | 微信支付 |
| :---: | :---: |
| <img src="docs/sponsor/alipay.jpg" width="240" alt="wantie 的支付宝收款码"> | <img src="docs/sponsor/wechat-pay.jpg" width="240" alt="wantie 的微信收款码"> |
