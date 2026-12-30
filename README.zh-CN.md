<div align="center">

<img src="assets/banner.zh-CN.svg" alt="LayerOriginMap · 本地超时配置覆盖基础值，违反来源约束" width="100%">

**追溯合并配置各叶子值的来源层，识别类型不变但来源错误的覆盖。**

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/LayerOriginMap/actions/workflows/ci.yml)

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

超时值仍是整数，它由哪一层修改？[选择一条路径](demo/index.html)，查看生效值、来源约束以及该路径上的覆盖记录。

[查看英文桌面截图](assets/browser.png)

## 一分钟上手 · 超时值类型正确，来源却不对

本地层将超时从 5 改为 10。数值类型不变，但 `"expected_origins":{"/model/timeout":"base"}` 要求该字段最终来自基础层。打开[演示](demo/index.html) 点击 **Origin policy** 即可查看。

在仓库根目录使用 Python 3.11+，无需安装。

```bash
python layeroriginmap.py examples/origin_policy.json --json
```

[完整输入](examples/origin_policy.json) · [完整报告](examples/origin_policy.report.json) · 退出码 `1` · `details.origin_errors`

```json
[{"path": "/model/timeout", "expected": "base", "actual": "local", "reason": "wrong_origin"}]
```

提供非空映射，键为准确的叶子指针，值为声明过的层 ID。字段名中的 `/` 写成 `~1`，`~` 写成 `~0`。数组和空对象均按单个叶子处理。叶子缺失和来源错误会分开报告。即使值相同，替换后也归最后写入者。允许类型变化不会关闭来源检查。

<img src="assets/demo.zh-CN.svg" alt="origin_policy.json 的终端结果及退出码 1" width="100%">

## 为什么用 LayerOriginMap

- 本地覆盖改变类型。
- 数组被整体替换。
- 空值在合并后仍然存在。

<img src="assets/concept.zh-CN.svg" alt="本地超时配置覆盖基础值，违反来源约束" width="100%">

`/flags` 与 `/model/timeout` 都发生覆盖。只有超时配置必须仍来自 **base**，因此报告包含一处来源违规、零处类型冲突。

## 快速开始

下载仓库后，在浏览器中打开 [demo/index.html](demo/index.html)，可选择内置样例或直接修改输入。

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python layeroriginmap.py examples/clean.json
python -m pip install .
layeroriginmap examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
layeroriginmap examples/flagged.json
```

## 工作原理

从低优先级到高优先级依次读取各层。两侧都是对象时递归合并，其他情况由高优先级层整值替换，包括数组和 `null`。写入 `null` 后键仍存在。报告列出覆盖路径和最终各叶值的来源。

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from layeroriginmap import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["layers"][1]["config"]["model"]["timeout"] = "10"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "layers": 2,
  "effective_leaves": 3,
  "overrides": 2,
  "type_conflicts": 1
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
layeroriginmap examples/clean.json --json > report.json
```

## 输入与输出

非空列表 `layers` 中每项用唯一非空字符串 `id` 对应一个 `config` 对象。从根节点向下，对象路径最多 60 层。`1` 变为 `1.0` 等类型变化默认导致失败。将 `allow_type_changes` 设为 `true` 后，仍会记录这些变化，但此项检查不再因此失败。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `layers` | 数组 (2) | 数组 (2) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `layers` | `2` | `2` |
| `effective_leaves` | `3` | `2` |
| `overrides` | `2` | `1` |
| `type_conflicts` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
layeroriginmap [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

`details.merged` 包含原始值，请先将输入脱敏。若用于 YAML、Helm 或 Hydra 配置，请先核对实际应用的合并规则是否一致。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，零运行依赖，版本 0.1.0，Ruff 0.17.8，0BSD" height="22">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
