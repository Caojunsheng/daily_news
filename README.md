# 晨间 · Morning Brief

[早报网站](https://caojunsheng.github.io/daily_news/) · [音频](https://github.com/Caojunsheng/daily_news/releases) · [发布记录](https://github.com/Caojunsheng/daily_news/actions)

北京时间 07:30 截稿，生成后发布。2026-12-29 和 30 为原 08:00 版的历史精编。手机可通过 Safari 添加到主屏幕。收藏和进度仅在当前浏览器保存。完整稿另合成新闻男声速览，短精编不重复生成速览。点击底部封面展开播放器，快速版朗读各条摘要，时长随内容和设备语速变化。

## 编辑
新增 news/YYYY/MM/YYYY-MM-DD.md。一级标题为日期，二级标题为中国或国际，三级标题为新闻标题。下方写一句摘要、正文段落、独立一行的 Markdown 来源链接。纯文本，不嵌 HTML。公开内容不含私人信息。

## 发布
Settings → Pages → Source 选择 GitHub Actions。若首次启用后尚未发布，在 Actions → Morning → Run workflow 手动重跑。每天北京时间 00:08 另有清理构建，运行时间受 GitHub 排队影响。只删除 voice-日期 格式且早于北京当天减六天的 Release 和对应标签。不要用这个前缀命名其他发布。手动下载、离线副本与历史构建产物不受这个清理保证。

构建将公开正文送至 Microsoft Edge 在线语音服务（非官方 edge-tts 客户端），失败时使用浏览器语音，无需密钥。各条合成为一个 MP3 并保留时间表。无音频时不支持秒级定位。已缓存的本地语音在下次联网加载新目录后清理。

## 本地
Python 3.11+ 运行 python build.py，再运行 python -m http.server 8000 -d dist。不要在本地设置 GH_TOKEN，带此变量会对仓库 Release 执行同步与清理。无框架依赖，网页使用原生 JS、Web Audio 媒体元素和 Service Worker。
