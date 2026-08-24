# T8star-Aix dots.tts v0.6.0 安全审计

## 已落实

- dots.tts Edit、Qwen3-ASR 与 ForcedAligner 均使用固定 revision 和文件清单。
- ComfyUI ASR 不再接受任意远程仓库或任意本地模型路径作为默认工作流输入。
- ASR sidecar 仅绑定 loopback，使用 256-bit 随机令牌、常量时间比较、无 CORS、
  无重定向客户端、200 MiB 请求上限和临时文件清理。
- sidecar 只接收 WAV 字节和语言，不接受用户文件路径或 dots.tts 模型路径；CAM++
  说话人分离仍在 ComfyUI 进程内读取已验证模型句柄。
- 诊断包采用字段白名单，不读取环境变量，不包含音频、输出、工作流或模型权重；
  日志限制为末尾 2 MiB，并脱敏用户目录和常见令牌字段。
- 完整包分卷逐卷验证 SHA-256，合并后再次验证原始归档大小与 SHA-256。
- `BUILDINFO.json` 和 `FILEMANIFEST.json` 提供构建来源及便携文件完整性依据。
- T8 源码 CI 不包含 PyPI 发布权限；ComfyUI V3 schema 在固定上游提交上执行。

## 保留边界

- v0.6.0 EXE 未签名，Windows SmartScreen 可能警告；签名流水线未删除。
- `in_process_legacy` 为兼容模式，会使用 ComfyUI 主环境中的 ASR 依赖；推荐优先使用
  桌面 sidecar。
- 发现文件位于当前用户临时目录，包含短期本机访问令牌；sidecar 退出时会删除，
  令牌不会写入工作流或日志。
- 模型与归档哈希保证下载内容一致性，不替代用户对参考音频授权和合成用途的责任。
