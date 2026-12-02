# 贡献指南 / Contributing

欢迎贡献新的流程、功能修复、使用文档和可公开展示的 AI 示例。感谢你帮助改进这个项目。

## 提交问题

在 [GitHub Issues](https://github.com/kedoupi/dianping-skills/issues) 提问。维护者跟进问题时遵循维护者 `issue-flow` 技能（发现 → 调研 → 认同 → 解决）；公开 issue 正文须包含：

- 使用的 AI 客户端及版本。
- 最小复现指令、涉及的 Skill。
- 预期行为、实际行为及脱敏证据。

不要提交私人照片、配置、密钥或第三方图库。涉及敏感信息的问题请参见 [安全说明](SECURITY.md)。

## 提交改动

1. 从 main 创建独立分支或 Fork。
2. 阅读 [架构](docs/architecture.md)、[工作流](workflows/overview.md) 和受影响的 Skill 源码。
3. 保持真实体验规则、素材来源、AI 图标识、可移植性和有限重试机制；不自动发布点评。
4. 修改行为时补充测试；宿主与视觉测试单独说明。
5. 功能改变时同步中英文首页、用户手册、相关示例和 CHANGELOG。技术细节写入开发文档，避免堆在首页。
6. 提交 Pull Request，说明变更、真实执行的测试及未验证项。仓库维护者在授权环境中的完整提交流程见 [AGENTS.md](AGENTS.md)（更严的验收、审查与凭据扫描要求以该文件为准；通用步骤以维护者 `pr-flow` 技能为准，不在此重复）。

```sh
python3 -m unittest discover -s tests -v
python3 scripts/doctor.py
git diff --check
```

公开示例图必须有再分发授权，并在文档中注明来源和 AI 性质。CI 检查软件和安装行为，不能保证所有客户端的视觉表现。

维护者须遵循 [单一源码部署规范](docs/maintenance.md)。
