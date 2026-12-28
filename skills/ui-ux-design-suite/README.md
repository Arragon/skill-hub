# UI/UX 设计与验收

在 Skill Hub 中按[统一入口](../../ENTRY.md)显式调用 `$ui-ux-design-suite`。调用名称、版本和外部引用以仓库登记为准。

- [套件正文](SKILL.md)区分新设计、改版、局部修改与专项工作，按请求交付审计、样稿或实现。
- [专项索引](references/capability-routing.md)把具体问题映射到 23 份内置资料。它们随主包维护，不需要独立安装或逐项调用。
- [操作与布局手册](references/UI-Design-manual.md)覆盖复杂选择、弹层、数据工作区和动态布局。已有明确目标时可直接实施，方向未定时先用样稿验证。
- [外部分工](references/external-skill-adapters.md)仅用于本次明确指定的组合，不扫描或自动加载其他来源。

在仓库根目录运行 `python3 skills/ui-ux-design-suite/scripts/validate_suite.py` 核对入口、索引与文件。真实页面的交互、布局和无障碍需要在目标产品另行验证。
