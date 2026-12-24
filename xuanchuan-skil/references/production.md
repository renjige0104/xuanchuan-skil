# 豆包工作执行手册

D 表示 scripts/director.py 的实际路径，P 表示本次片子的绝对目录。D 的父目录是 scripts，P 要在技能包外。使用桌面工作任务的生图、文件、终端能力，生图由当前助手逐次调用。Python 不调用远程模型，不需要 API Key。图片须落在本地，不能只把对话里可见的缩略图或链接写进文件。

## 环境与启动

```text
py -B "D" check
py -B "D" init "P" --place "地名短称" --en "英文大写" --scope city
```

选用 python3 或 py，Python 3.9+，ffmpeg 含 libx264，ffprobe，NumPy、Pillow、OpenCV，中文字体。优先复用已安装环境。缺包且允许安装时在项目旁单建虚拟环境，用其解释器执行 -m pip install numpy pillow opencv-python-headless。脚本找 PATH 及用户目录下 ffmpeg/bin。可用 ARC_CN_FONT 与 ARC_EN_FONT 指定字体绝对路径。修改环境后重跑 check。用户要纯画面版本则 check、preview 和 render 都带 --silent。

init 只接受空目录。scope 为 province、city 或 county。检查生成的 target.json，补全空白 story.txt。命令中的地点、英文、文件名一律按当前任务替换。不将用户整句原话拼成终端命令。尽量不重跑已完成的生图任务。

## 生成循环

```text
py -B "D" plan "P"
py -B "D" next "P"
```

每次根据 next 的 id 和 prompt 生成一张原图，不把整份 JSON 发去生图。若可设置尺寸，优先横屏 16:9、2K 或以上。四格顺序固定左上、右上、左下、右下。01、02、35、36 是全幅照片，g01 到 g08 是四宫格，每组连续四镜，从第3镜排到第34镜。P/prompts 同时包含各镜单独指令用于修复，不要一次把目录中44份指令全部生成。把实际结果交给脚本，例如下一项是 g02 时使用下列格式。

```text
py -B "D" add "P" --id g02 --file "生图工具返回的本地原图路径"
py -B "D" next "P"
```

**生图工具返回后必须调用 add，再次调用 next。** 读取 remaining 判断剩余工作，直到 action 为 preview。若四格中一格错误，先登记整图，按下节用单幅替代错格。若整张比例错、缝隙过大、格子混乱或连续两次分格不佳，用 next --single 生成剩余单幅，可全部36镜独立出图。已合格的四格不受影响。脚本拒绝近纯色、尺寸不足、重复图像或无效编号。禁止手工改 index.json，禁止拷贝其他项目的 frames。

## 检查和修复

```text
py -B "D" preview "P"
```

按从左到右、从上到下打开分镜图。每行4镜。output/alignment.json 的 apex 是原图中弧顶的估算高度，confidence 是轮廓得分，不能代表史实准确度。检查画面上沿有无拉伸、标题有无重叠、弧顶是否在画面高度约43%、英文有无缺字、四格是否切到相邻图。每张图至少检查一次，不把检查交给用户。

位置偏差时，在 P/adjust.json 写入按镜号索引的 UTF-8 JSON 对象，例如 `{"4":{"apex":0.32,"cy":0.20,"dark":true},"11":{"cx":0.48,"zoom":1.07}}`。键不用前导零。apex 是实际原图单格内的弧顶高度比例，范围 0.15–0.70，数字越小画面越向下移。cx 是主体横向中心比例，默认0.5。zoom 为额外放大倍数，1–1.5。cy 是标题中心高度比例，建议0.18–0.26。dark 为 true 用深字，为 false 用浅字，省略时自动判断。

例如第8镜出现多余文字时，用下面第一行获取单图指令，补充“上方干净，禁止招牌和印刷文字”，调用生图工具。用第二行登记新的单幅图，它会覆盖 g02 右上格，其余三格继续使用。已有同编号单图时加 --replace，旧文件留在 history。

```text
py -B "D" next "P" --id 08
py -B "D" add "P" --id 08 --file "新原图路径"
py -B "D" preview "P"
py -B "D" render "P"
```

改标题或描述后重新运行 plan。受影响的生图任务会重新列出，不受影响的图继续使用。仅调位置、字体颜色时不需要重新生图。每次修改后重新查看 preview 再 render。若工具返回明确安全限制，遵守限制；若工具暂时失败，保留项目供续作。不要未经同意开通收费服务。

## 验收

output 下有 MP4、封面 JPG、36 镜预览 JPG 和时间表 CSV。render 对总帧数、尺寸、帧率、完整解码和参考音轨数据作校验；重复渲染会另存带编号的新片。只链接本次成品。音轨来自用户本地提供的参考片。若客户端过滤了 assets/original.m4a，请先尝试用户提供的完整私用 ZIP 解压副本。若只有原始参考视频，用 ffmpeg -i "原片路径" -map 0:a:0 -c copy -map_metadata -1 "技能副本/assets/original.m4a" 恢复缺失文件，check 通过再使用。不要替换音乐、混入旁白或自行找歌。