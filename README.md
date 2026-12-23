# 视频收藏 → 可搜索的笔记

把能拿到的字幕、原稿和授权音视频整理成 Markdown。忘记标题时，搜一句台词，点「回到视频」就能打开原页面。无需看板、云数据库或 Obsidian。适合在电脑上运行。

**第一次建议先试前三节。** 离线导入和搜索不用登录，也不需要模型。手机照常收藏、电脑自动跟进，取决于平台能否读到列表和正文，以及你有没有配置模型和定时。仓库不会接入作者的账号或运行环境。

| 想做的事 | v0.1.0 做到了哪一步 |
| --- | --- |
| 自己有文字或字幕 | 支持 UTF-8 的 TXT、SRT、VTT，按来源去重、保留时间、搜正文和解读 |
| 先看实际效果 | [离线笔记样子](example/expected.md)用原创练习稿和占位链接。`nasa` 从 NASA 官网取真实字幕，可打开来源 |
| 抖音指定收藏夹 | 实验性。用自己登录的专用 Chrome 读取网页、核对数量。可尝试获取页面 AI 总结和媒体转写。只做了模拟页面回放，未验真实账号。尚无独立的抖音字幕接口 |
| B 站 | 公开收藏夹，尝试第一分 P 的字幕。实测一个公开夹读到 6 条，首条未取到字幕。私密夹不支持 |
| YouTube | 公开播放列表，尝试中英文字幕含自动字幕。实测 MIT 公开列表读到 74 条，首条遇到登录验证，未验证远程取稿成功。私密列表和稍后观看不支持 |
| 没有字幕 | 本地音视频 + faster-whisper 已实测。三站自动取媒体受权限和站点变化影响，未验全程 |
| AI | 有文件操作能力的 AI 可读全稿、写回带引用解读。另有可选模型接口，自动调用只做了协议模拟。没有配置就保留待解读 |
| 定时 | 按需用系统计划任务运行同一命令。仓库不会自动安装排程。未验四次自然触发 |

## 1. 下载和离线试跑

在 GitHub 点绿色 **Code → Download ZIP**，解压到自己可写、不同步到网盘的文件夹。在能看见 `notes.py` 的那层打开终端。Windows 可在资源管理器地址栏输入 `powershell` 回车。先运行 `python --version`，推荐 Python 3.13（实测 Windows 64 位、CPython 3.13.0）。没有就从 [Python 官网](https://www.python.org/downloads/)安装。Windows 若仅有 `py`，下文的 `python` 换成 `py -3.13`，macOS/Linux 可试 `python3`，这两套系统未实测。

```powershell
python -X utf8 notes.py --out demo import example/input.json
python -X utf8 notes.py --out demo search 海浪声
python -X utf8 notes.py --out demo import example/input.json
python -X utf8 notes.py --out demo browse
```

第一次应有 `新增=1 待解读=1`，搜索应有 `命中 1`，第二次应有 `新增=0 跳过=1`。双击 `demo/index.html`，搜「海浪声」，原稿会展开。`example.org` 是占位地址。**每次更新后再运行 browse 并刷新网页**。直接看同目录的 .md 也可以。`--out` 要放在子命令前，省略时写到当前工作目录的 `library`。

## 2. 用真实公开字幕试一次

```powershell
python -X utf8 notes.py --out moon nasa
python -X utf8 notes.py --out moon search "lunar soil"
python -X utf8 notes.py --out moon nasa
python -X utf8 notes.py --out moon browse
```

命中一篇，回到 [NASA 视频页](https://images.nasa.gov/details/Is%20There%20Weather%20on%20the%20Moon)。实测[官方 SRT](https://images-assets.nasa.gov/video/Is%20There%20Weather%20on%20the%20Moon/Is%20There%20Weather%20on%20the%20Moon.srt)有 23 段，编号 13 提到 lunar soil，重跑跳过。网站变更或网络不通可能失败。这里只从固定公开地址取文字，未读取个人收藏。仓库不分发该字幕或视频。

## 3. 换成自己的原稿

在项目中新建 `mine` 文件夹，把有权处理的字幕放进去。再在里面建 `input.json`。可复制 [示例](example/input.json)，每条换成自己的完整视频链接、标题和相对文件名。下面的域名仅演示格式。

```json
[
  {"url":"https://example.org/my-video","title":"剪辑课","file":"课件.srt","summary":"可选，平台提供的总结原文"}
]
```

```powershell
python -X utf8 notes.py import mine/input.json
python -X utf8 notes.py search 剪辑
python -X utf8 notes.py browse
```

- 文件须在清单目录或其子目录，路径用正斜杠。保存为 UTF-8，注意 Windows 隐藏的 .txt 后缀。长链接用双引号包住，JSON 最后一行不要多逗号。
- 支持抖音 `www.douyin.com/video/作品号`、B 站 `www.bilibili.com/video/BV号`、YouTube `www.youtube.com/watch?v=片号` 和 youtu.be 等，均用 https。抖音短链先自行展开。三站按平台和作品 ID 去重，其他来源只接受没有查询参数的 HTTPS 路径，按地址区分。
- 可以只写 `summary`，会显示待补稿。同一链接再导入字幕即可补齐。平台总结不会送去冒充逐字稿。已存在的不同原稿会被拒绝，请用另一个 `--out` 核对。没有视频画面理解，滚动字幕可能重复，所获字幕也可能缺段。
- `notes.db` 是检索和去重依据。Markdown 和网页供阅读，网页含完整内容。请备份整个输出目录，另存自己的批注。手改 .md 后程序拒绝覆盖，网页和搜索仍以数据库为准。勿在同一目录并发运行。移出收藏夹不会删除笔记。

## 4. 让 AI 读稿

把仓库链接和下面这句发给**能联网、读写文件并运行 Python** 的 AI。普通聊天窗口缺少这些能力时，可在本地运行命令后把允许分享的原稿交给 AI。

> 请按仓库 AGENTS.md 在独立目录实际跑通离线样例、真实 NASA 字幕、搜索和去重，读完整原稿写回中文解读，给我能打开的笔记和回执。不要替我登录、开启收费服务或定时。仓库链接放在这句话后面。

手动配合时，用 search 或新增提示里的 ID 读稿。示例对应第 2 节。

```powershell
python -X utf8 notes.py --out moon read web-b7ff80b1fbfcf534a573
```

把读稿指令及完整编号正文交给 AI，要求每个关键判断附 `〔稿13〕` 这样的依据。把回答单独保存为 UTF-8 的 `answer.txt`。把下方 VERSION 换成刚才 revision 下一行的值。

```powershell
python -X utf8 notes.py --out moon apply web-b7ff80b1fbfcf534a573 VERSION answer.txt
python -X utf8 notes.py --out moon browse
```

程序核对原稿版本、引用编号存在和未写过解读，无法判断事实真伪。解读按纯文本展示。没有原稿就无法 apply。

### 可选自动解读

已有兼容 Chat Completions 的服务时，在本次终端设置完整接口地址和模型名。下面以**已经运行**的本机服务为例。仓库没有安装或启动模型服务。远程地址必须是 HTTPS，需要密钥时通过你自己的安全方式设置环境变量 `VN_KEY`，不在代码、聊天、截图或公开文件里写密钥。

```powershell
$env:VN_ENDPOINT = "http://127.0.0.1:8000/v1/chat/completions"
$env:VN_MODEL = "改成服务中实际可用的模型名"
python -X utf8 notes.py --out demo import example/input.json --ai --limit 1
```

仅加 `--ai` 时把**完整编号原稿**发给指定服务。先确认有权发送、服务的数据政策及价格。订阅和接口计费可能不同。`--limit 1` 限调用次数，不能限制单次费用。服务需返回 `choices[0].finish_reason=stop` 和带引用的 message.content。长稿超上下文、超时、引用无效会留待解读，不自动截稿。已记录失败的条目需要显式 `--retry` 才重试，异常断电时请先查服务账单。移除 `--ai` 即停用。

## 5. 从手机收藏跟进到电脑

先用一个小夹试，首次会处理夹里已有的作品。每次重读服务端可见列表，比对本地记录。只处理有权访问和保存的内容，遵守平台规则。需要验证、权限不足或触发限制时停下来，用第 3 节补稿。不要把登录态发给别人。

建议单建虚拟环境。在 PowerShell 运行以下命令，后面的 `$py` 指向这个环境。B 站列表和字幕只用标准库。其他功能按需装，或一次性 `& $py -m pip install -r requirements-optional.txt`。安装需要联网和磁盘空间。版本见[依赖清单](requirements-optional.txt)。

```powershell
python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
```

复制 [feeds.example.json](feeds.example.json) 为 `feeds.json`，**只保留要用的平台**，每个平台的值都是字符串数组。建议各站分开建配置文件，某个列表失败会中止后面的列表，已写的笔记保留。下面三种配置任选一种。

### 抖音 · 实验性

1. 安装桌面版 Google Chrome。`& $py -m pip install playwright==1.66.1`。程序选择系统 Chrome，无需另下 Chromium。
2. 在手机上建一个名称唯一的收藏夹，放一条你有权处理的视频。将 `feeds.json` 写成 `{"douyin":["我的练习夹"]}`，换成完全一致的夹名。
3. `& $py -X utf8 notes.py login` 会打开独立 Chrome，由本人在官方页面登录，确认能看到收藏后回终端按回车。登录资料存在当前目录 `private-chrome`，请勿上传、分享或同步。不会读取你的日常浏览器。后续保持相同工作目录。
4. `& $py -X utf8 notes.py sync feeds.json --list-only` 只读列表，核对夹名和作品。程序核对选中夹、卡片、响应、数量和分页。空夹也可能因无法确认而报错。网页更新、页面验证或登录失效时可能失败。
5. `& $py -X utf8 notes.py sync feeds.json --native --limit 1` 尝试打开该片 AI 面板，保留稳定显示的结果。点击入口可能触发平台生成，先确认平台权益。不会代发提问。没有原稿时仍为待补稿。若要转写有权使用的音视频，按第 6 节配置 `--asr`，首次已尝试的条目加 `--retry`。

### B 站

打开**公开**收藏夹，从收藏夹网页地址的 `fid=` 后复制数字，到下一个 & 为止。配置如 `{"bilibili":["替换成数字"]}`。只处理视频条目和第一分 P。未登录可能拿不到字幕。非公开收藏夹请直接用第 3 节。

### YouTube

`& $py -m pip install yt-dlp==2026.12.12`。从公开播放列表网址 `list=` 后复制 ID。可测试 `{"youtube":["PL221E2BBF13BECF6C"]}`，对应 [MIT 线性代数公开课](https://www.youtube.com/playlist?list=PL221E2BBF13BECF6C)。列表不等于视频可访问。部分资源需要站点支持的 JavaScript 运行环境或登录，当前不自动安装、不读取 Cookie。遇到验证可改用有权取得的本地字幕。

### 检查和写入

```powershell
& $py -X utf8 notes.py sync feeds.json --list-only
& $py -X utf8 notes.py sync feeds.json --limit 1
& $py -X utf8 notes.py browse
```

打开 `library/index.html`。`--list-only` 不写笔记。正常 sync 会为所有可见作品建记录。`--limit` 默认 3，分别限制本次取稿、原生总结、模型调用次数，不限制列表长度。未轮到的下次继续，失败项保留，确认问题解决后加 `--retry`。加了 `--retry` 可能再次产生外部调用。对同一作品只建一篇，未保留跨夹分类历史。

## 6. 没字幕时转写

只处理你有权下载、转写的媒体。先试本地小文件。模型在电脑 CPU 上运行，下载模型需要联网。实测英文 tiny.en，中文请改用多语种 tiny 或其他合适的模型，体积、耗时和准确率不同。以下命令下载多语种模型到当前目录，用于中文。

```powershell
& $py -m pip install faster-whisper==1.2.1 av==16.0.1
& $py -c "from huggingface_hub import snapshot_download; snapshot_download('Systran/faster-whisper-tiny', local_dir='model', allow_patterns=['config.json','model.bin','tokenizer.json','vocabulary.txt'])"
```

把第 3 节清单的 `"file":"课件.srt"` 换成 `"media":"课件.mp4"`，文件放在清单旁。也支持 mp3、wav、m4a、webm。先运行 `& $py -X utf8 notes.py import mine/input.json --asr model`。有同 ID 原稿就跳过。只在本机运行，除非另加 `--ai`。

自动采集时可组合 `& $py -X utf8 notes.py sync feeds.json --asr model --ai --limit 1`。按需删掉 `--ai`。只在正常返回无字幕、媒体可用时尝试转写，遇到接口或登录错误会停在待补稿。单条远程媒体上限约 128 MB，临时文件通常在结束时清理。平台可能不提供媒体。抖音图文、版权限制、已下架作品等可能没有可用声音。模型会听错，实测英文 tiny.en 曾将 varying 听成 burning，重要细节请回听。

## 7. 定时和停用（可选）

先在同一账号、同一工作目录手跑成功。Windows 打开「任务计划程序 → 创建任务」，使用自己的普通账户，选择仅在用户登录时运行，不要勾选最高权限。创建每天触发器，需要四次可各建一个，如 11、15、19、22 点。操作选启动程序。

- 程序填 `(Resolve-Path $py).Path` 在 PowerShell 打印出的完整路径。
- 参数填 `-X utf8 notes.py sync feeds.json --limit 3`，根据已验证的配置加选项。起始于填项目文件夹的完整路径，可用 `(Get-Location).Path` 获取。
- 设置已有实例运行时不启动新实例。临时终端环境变量不会自动传给定时任务，未配置独立安全的模型环境时不要加 `--ai`。电脑休眠、关机、登录失效都会影响运行。
- 手动触发一次，核对任务结果、笔记时间和正文。再用手机新增一条可辨认的收藏，下一轮检查新笔记，再运行确认跳过。网页是快照，需要重新 browse。只看到任务启动不能证明采集成功。
- 停用时在任务计划程序里禁用该任务。退出平台登录可重新执行 login 在官网手动退出。脚本没有常驻服务，不创建系统排程。备份自己的笔记后再决定是否清理专用浏览器目录和环境。

## 排障和验收

| 现象 | 下一步 |
| --- | --- |
| 找不到文件或模块 | 核对当前文件夹和 `python --version`。检查 `& $py -m pip list`，重新开终端要先重新设置 `$py` |
| 输出 0 篇或 ID 不对 | 用 --list-only，与网页登录的夹和作品逐一比。夹名应唯一。不要把空响应当成没有新增 |
| 显示待补稿 | 正文未取到或超过本轮额度。看上方取稿失败提示，核权限后重试，或用相同链接导入本地字幕 |
| 显示待解读 | 已有文字，尚无有效解读。用 read/apply，或核对服务地址、模型名、额度、引用和上下文长度 |
| HTTP 403、429、登录验证或 TimeoutError | 停止高频重试，检查网页是否可用。抖音用 login 重新登录；其他站可以手动导入 |
| 转写报 TypeError 或模型加载失败 | PyAV 19.1.0 与本次 faster-whisper 组合实测不兼容。按第 6 节固定版本，核对四个模型文件完整、本机有可用内存 |
| 同一来源不同原稿、手改保护 | 保留原目录，在另一 --out 对照。不要直接删数据库。损坏时从完整备份恢复 |
| 页面没更新 | 重新运行对应 --out 的 browse，刷新网页。命令行 search 直接查数据库 |
| 想报告问题 | 只发平台、版本、退出码、去掉隐私的错误类型。不要上传私有链接、账户、笔记、数据库、浏览器资料、密钥或整目录 |

退出码 0 表示本次请求的步骤完成（没有要求模型时允许待解读），2 表示仍有缺稿、要求的解读未完成或某项失败，1 表示运行受阻。命令参数格式错误也可能返回 2，请先看帮助。运行 `python -X utf8 -m unittest -v` 做离线测试。默认跳过两项浏览器测试，安装可选依赖和 Chrome 后可在 PowerShell 设 `$env:TEST_CHROME="1"` 再跑，测试用隔离无头 Chrome 和虚构页面，不登录。

[MIT 许可](LICENSE)覆盖本仓库源码和原创样例。平台、依赖、模型及使用者自行取得的资料分别依其条款使用。请仅在可信、私有的本地目录运行，勿将整个工作目录再上传。
