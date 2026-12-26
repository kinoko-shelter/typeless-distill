# Case 3: 从非默认备份目录搜库 + 本地敏感词脱敏迁移

> **适用人群**：换了新电脑、把旧电脑的 Typeless 数据备份在移动硬盘/云盘同步目录里，或者历史口述中夹杂了邮箱、手机号、服务器 IP、客户/项目代号，对隐私极度敏感的用户。  
> *(本案例所有路径与数据均为虚构示例)*

---

## 1. 一步跨目录找库（不依赖默认路径）

假如你把旧电脑的 `Typeless` 备份目录放在 `/Volumes/Archive/OldMacBackup/` 下，直接让 `typeless-distill` 递归探测并校验表结构：

```bash
typeless-distill locate --search-root "/Volumes/Archive/OldMacBackup" --scan
```

示例输出（自动过滤掉同目录下名字相似但非 Typeless 结构的假库）：

```text
Found 1 verified Typeless database(s):

  [1] /Volumes/Archive/OldMacBackup/AppSupport/Typeless/typeless.db
      source=scan | tables=history,history_v2 | valid_texts=194 | size=5.40 MB | recordings=194
```

---

## 2. 本地隐私脱敏 + 自定义敏感词擦除

在把统计包交给 AI Agent 蒸馏之前，默认自动脱敏邮箱、手机号、API Key、Bearer Token、IPv4、身份证号，同时可用 `--redact-word` 擦除公司名、人名或项目代号：

```bash
typeless-distill extract \
  --db "/Volumes/Archive/OldMacBackup/AppSupport/Typeless/typeless.db" \
  --redact-word "AcmeLab" \
  --redact-word "ProjectOrion" \
  -o local_output/distill_bundle.json
```

示例脱敏前 → 脱敏后（全程纯本地内存处理，原始 `typeless.db` 只读不改）：
- 原文：`把 ProjectOrion 的实验数据发到 alice@acmelab.org，测试节点是 10.20.30.40，联系 13800138000`
- 脱敏后：`把 [CUSTOM_REDACTED] 的实验数据发到 [EMAIL]，测试节点是 [IP_ADDR]，联系 [PHONE]`

---

## 3. 蒸馏出的「严谨书面风格」与直白风格的自动区分

不同于 Case 1 的直白无句号风格，对于习惯规范书面表达的科研/文档作者，`analyzer.py` 会客观测出完全不同的指纹（例如陈述句保留句号率 **92%**、使用全角标点、长段落论证），并自动引导 Agent 生成**保留完整句号、严格禁止编造文献或夸大结论**的专属风格包与 `report.html`。
