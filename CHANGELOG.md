# 更新日志

## 未发布

### 修复

- 兼容 B 站本地化语言路径（`/ja/video/BV...`、`/en/bangumi/play/ep...`、`/zh-Hans/...` 等）：b23.tv 短链跳转后会得到带语言段的地址，原规则要求 `bilibili.com/video/...` 导致提取为空、不产生回复；现视频、番剧、动态、专栏、音频、空间、直播间链接与评论链接均可识别。

## v0.0.4

### 新增

- 支持 `bili2233.cn` 及后续新增的 `biliXXXX.cn` 系列分享短链，此前仅识别 `b23.tv`、`bili22.cn`、`bili23.cn`、`bili33.cn`。
- 新增视频评论解析：识别携带 `comment_root_id` 的视频链接，输出指定评论与所属视频的信息，可单独开关、选择是否使用 Cookie 并自定义回复模板。
- 新增代理支持：`network.proxy_url` 可配置 HTTP/HTTPS/SOCKS（含 `socks5h`）代理，仅作用于插件自身请求，不影响其他组件。
- 新增网络调优参数：总超时、连接超时、重试次数与间隔，以及代理失败后的直连回退。
- 新增远程图片直传：封面等图片以 URL 直接投递，避免先下载文件再转 base64。
- 新增 Wbi 签名与设备指纹请求参数，提升动态（Opus）等接口的可用性。
- 视频链接与 JSON 卡片匹配支持 `m.bilibili.com` 移动端域名。

### 修复

- 修复含 `bili2233.cn` 分享短链的消息被整体忽略、完全不产生回复的问题。
- 修复短链未真正跳转或响应状态异常时仍被当作可解析链接的问题：现在校验最终地址、HTTP 状态与是否发生跳转，失败时输出告警并跳过该短链。
- 修复多条解析结果粘连：上一条结果末尾的链接与下一条结果的标题被拼在同一行。
- 修复同一短链编码在 `b23.tv` 与 `bili2233.cn` 等不同域名同时出现时被重复解析的问题。
- 修复同一视频的评论链接与普通链接共存时重复回复的问题，存在评论链接时优先解析评论。
- 修复图片链接协议与域名大小写规范化不一致，导致图片无法直传的问题。
- 修复 JSON 卡片中嵌套与字符串化 JSON 内的链接无法提取，以及超长文本剥离 HTML 标签时的性能问题。
- 修复网络异常、模板渲染异常与任务取消时插件抛出未捕获异常的问题，并区分网络错误给出面向用户的提示。

### 优化

- 重构链接解析器：文本与 JSON 卡片分别编译正则规则，卡片遍历改为栈式，避免深层嵌套递归溢出。
- 重构消息处理流程，拆分链接提取、数据抓取、模板渲染与消息构建等职责单一的方法。
- 单条消息中的多条链接改为并发抓取，保持原有顺序，单条失败不影响其它链接，缩短回复等待时间。
- 短链解析按消息中实际使用的域名发起请求，失败自动回退 `b23.tv`；域名走白名单、编码仅允许字母数字，不会用消息里的任意域名发起请求。
- 短链跳转请求转发 User-Agent / Referer 等请求头，且默认不携带 Cookie。
- 未注册的链接类型输出告警日志，便于定位链接类型与配置不匹配的问题。
- 补充链接提取、短链跳转、并发渲染与模板异常等场景的单元测试（共 49 项），测试改用临时 `ASTRBOT_ROOT` 运行，不再在插件仓库生成 `data` 运行时目录。

---

# Changelog (English)

## Unreleased

### Bug Fixes

- Support Bilibili's localized URL paths (`/ja/video/BV...`, `/en/bangumi/play/ep...`, `/zh-Hans/...`, etc.): short links now redirect to paths carrying a locale segment, which the previous rules did not match (`bilibili.com/video/...`), resulting in empty extraction and no reply. Video, bangumi, dynamic, article, audio, space, live room links and comment links are all recognized again.

## v0.0.4

### New Features

- Added support for `bili2233.cn` and future `biliXXXX.cn` share short-link domains; previously only `b23.tv`, `bili22.cn`, `bili23.cn` and `bili33.cn` were recognized.
- Added video comment parsing: links carrying `comment_root_id` now render the selected comment together with video info, with its own toggle, optional cookie usage and reply template.
- Added proxy support via `network.proxy_url` for HTTP/HTTPS/SOCKS (including `socks5h`), scoped to the plugin's own requests.
- Added network tuning options: total timeout, connect timeout, retry count and delay, plus direct-connection fallback when the proxy fails.
- Added remote image delivery: covers and other images are sent by URL instead of being downloaded and base64-encoded first.
- Added Wbi signing and device fingerprint parameters, improving reliability of endpoints such as dynamic (Opus) detail.
- Video and JSON card matching now accept the `m.bilibili.com` mobile domain.

### Bug Fixes

- Fixed messages containing `bili2233.cn` share short links being ignored entirely, producing no reply.
- Fixed short links being treated as parsable when no real redirect happened or the response status was abnormal; the final URL, HTTP status and redirect flag are now validated, and failures are logged and skipped.
- Fixed multiple results sticking together, where the trailing link of one result was joined onto the next result's title.
- Fixed the same short-link code being parsed twice when it appeared under both `b23.tv` and `bili2233.cn`.
- Fixed duplicate replies when a comment link and a plain link pointed to the same video; the comment link now takes precedence.
- Fixed inconsistent image URL protocol and host casing normalization that prevented images from being delivered by URL.
- Fixed links inside nested and stringified JSON cards not being extracted, and the performance issue when stripping HTML tags from very long text.
- Fixed uncaught exceptions on network failures, template rendering errors and task cancellation, with network errors now mapped to user-facing hints.

### Improvements

- Refactored the link parser: separate compiled patterns for plain text and JSON cards, and stack-based card traversal to avoid recursion overflow on deeply nested payloads.
- Refactored the message flow into single-purpose methods for link extraction, data fetching, template rendering and message building.
- Multiple links in one message are now fetched concurrently while preserving order; a single failure no longer blocks the others, reducing reply latency.
- Short links are resolved against the domain actually used in the message, falling back to `b23.tv`; hosts are allowlisted and codes are restricted to alphanumerics, so arbitrary message domains are never requested.
- Short-link redirect requests now forward User-Agent / Referer headers and omit cookies by default.
- Unregistered link types now emit a warning log to help diagnose type and configuration mismatches.
- Added unit tests for link extraction, short-link resolution, concurrent rendering and template failures (49 in total); tests now run with a temporary `ASTRBOT_ROOT` and no longer create a `data` runtime directory inside the plugin repository.
