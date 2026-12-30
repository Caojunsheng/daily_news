# 晨间 · Morning Brief

[打开单页早报](https://caojunsheng.github.io/daily_news/) · [音频](https://github.com/Caojunsheng/daily_news/releases) · [测试和部署](https://github.com/Caojunsheng/daily_news/actions)

北京时间 07:30 截稿。选日期即可阅读全文，默认完整版，另有速览。语音按正文自然时长生成。音频保留当天和前六天，过期仍可阅读全文。浏览器本地进度按日期和版本独立记录，离线保存仅对该设备有效。

## 编辑与发布

请以 news/2026/12/2026-12-30.md 为完整示例。目录 news/YYYY/MM/YYYY-MM-DD.md。使用一级标题“一、今日头条速览”“二、中国十大新闻”“三、国际十大新闻”“四、今日深度观察”。二、三各十个二级标题，格式为两位数字、全角分隔符和标题。每个新闻先写一句中文重要程度，再写完整多段报道，文末独立一行 Markdown 来源链接。四包含二级分析标题和结束语。数据写成口语，勿用表格、星号或私人信息。

提交 main 后自动运行。完整音轨含开场、全部新闻和分析。速览单独合成。仅公开稿件发送至 Edge 在线语音服务。每天北京时间 00:08 另有清理构建，删除过期的 voice-日期 Release 和标签。已下载文件不受影响。

本地不要设置 GH_TOKEN，否则会操作 Release。python build.py 构建文字版，python -m http.server 8000 -d dist 预览。线上构建使用 FFmpeg、edge-tts、GitHub CLI 和 Playwright。测试失败阻止部署。
