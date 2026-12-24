# xuanchuan skil

豆包工作用的圆弧家乡宣传片技能。输入省、市或区县名后，豆包现场选景并生成画面，本地脚本对齐圆弧、添加双语字幕和动效，按参考原声导出 36 镜、约 20 秒的 1080p 横版短片。

## 使用

1. 打开 [xuanchuan-skil.zip](./xuanchuan-skil.zip)，选择 Download raw file 下载技能包。请使用这个文件，GitHub 的整仓下载包多一层目录。
2. 在豆包工作导入并启用 **xuanchuan skil**。也可在本地项目中让豆包读取 [SKILL.md](./xuanchuan-skil/SKILL.md)。
3. 选择具备生图、文件读写和本地脚本执行能力的工作任务，发送“做一个广东的”或“做一个泉州的”。

新片从空项目开始。图片由豆包生成，仓库不含城市图库。中断时请在原任务中说“继续上次的项目，补齐缺图，预览并导出成片”。

## 环境

本地合成使用 Python 3.9+、NumPy、Pillow、OpenCV、FFmpeg、ffprobe 和中文字体。可在仓库根目录执行以下检查。

~~~powershell
py -B xuanchuan-skil/scripts/director.py check
~~~

[选景与镜头设计](./xuanchuan-skil/references/directing.md) · [运行步骤与排错](./xuanchuan-skil/references/production.md)

私用包内含参考片原声音轨。公开分享或商业推广前请核实使用权限。需要无声版时可直接说明。
