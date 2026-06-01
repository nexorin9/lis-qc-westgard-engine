# LIS-QC-Westgard-Engine

LIS 检验科 Westgard 规则无人值守判读引擎 — 将 Westgard 规则建模为确定性规则引擎，自动判定质控批次的有效性/失控状态，生成判读记录供审核。失控项触发分级告警，可选 LLM 辅助生成失控分析说明文（默认关闭）。

## 项目背景

在检验科日常质量控制中，Westgard 规则是判断测量结果是否在控的核心标准。传统方式依赖人工逐条核对，易漏判、误判。本项目将 Westgard 规则实现为确定性规则引擎，支持：

- 多规则联合判读（12s、13s、22s、R4s、41s、10x）
- 失控分级告警（INFO / WARNING / CRITICAL）
- Levey-Jennings 控制图与 EWMA 控制图可视化
- CLI 与 FastAPI 双接口
- 可选 LLM 失控分析说明文（默认关闭，无外部依赖时仍可正常工作）

## 核心模块

- `src/data/` — 质控数据模型、CSV/Excel 解析器、模拟数据生成器
- `src/rules/` — Westgard 规则定义与各规则判读实现（12s/13s/22s/R4s/41s/10x）
- `src/rules/engine.py` — 规则引擎聚合器，多规则联合判读
- `src/charts/` — Levey-Jennings 控制图、EWMA 控制图、多规则可视化面板
- `src/alerts/` — 分级告警路由（CLI 彩色输出 / Webhook）
- `src/llm/` — 可选 LLM 失控分析说明文（需 API key，默认关闭）
- `src/main.py` — CLI 入口
- `api/main.py` — FastAPI 服务

## 安装依赖

```bash
pip install -r requirements.txt
```

## 使用方法

### CLI 批量判读

```bash
# 读取 CSV 格式质控数据，输出判读结果
python src/main.py --input data/正常在控示例.csv --format csv

# 读取 Excel 格式质控数据，输出 JSON 报告
python src/main.py --input data/失控案例集.xlsx --format xlsx --output-json result.json

# 指定判读规则子集
python src/main.py --input data/样本.csv --format csv --rules 12s,13s,R4s
```

### FastAPI 服务

```bash
# 启动服务
uvicorn api.main:app --host 0.0.0.0 --port 8000

# 批量判读
curl -X POST http://localhost:8000/qc/evaluate-batch \
  -H "Content-Type: application/json" \
  -d '{"batches":[{"batch_id":"B001","level":"L1","measurements":[100,102,98,101,99]}]}'
```

## 目录结构

```
lis-qc-westgard-engine/
├── buymeacoffee.png        # 打赏码
├── .gitignore
├── requirements.txt
├── README.md
├── src/
│   ├── __init__.py
│   ├── main.py             # CLI 入口
│   ├── data/
│   │   ├── __init__.py
│   │   ├── models.py       # 质控数据模型
│   │   ├── parser.py       # CSV/Excel 解析器
│   │   └── simulator.py    # 模拟数据生成器
│   ├── rules/
│   │   ├── __init__.py
│   │   ├── definitions.py  # Westgard 规则元数据
│   │   ├── engine.py       # 规则引擎聚合器
│   │   ├── rule_12s.py
│   │   ├── rule_13s.py
│   │   ├── rule_22s.py
│   │   ├── rule_r4s.py
│   │   ├── rule_41s.py
│   │   └── rule_10x.py
│   ├── charts/
│   │   ├── __init__.py
│   │   ├── ewma.py         # EWMA 控制图
│   │   ├── lj.py           # Levey-Jennings 控制图
│   │   └── multi_rule.py   # 多规则可视化面板
│   ├── alerts/
│   │   ├── __init__.py
│   │   └── router.py       # 分级告警路由
│   └── llm/
│       ├── __init__.py
│       └── explainer.py    # 可选 LLM 失控分析
└── api/
    ├── __init__.py
    ├── main.py             # FastAPI 服务
    └── schemas.py          # API 数据模型
```

## Westgard 规则说明

| 规则 | 描述 | 失控类型 |
|------|------|----------|
| 12s | 单次测量超过均值 ±2SD | 警告 |
| 13s | 连续 3 次测量超过均值 ±3SD | 失控 |
| 22s | 连续 2 次 >+2SD 且另 2 次 <-2SD | 失控 |
| R4s | 连续 2 次测量相差 >4SD | 失控 |
| 41s | 连续 4 次 >+1SD 或连续 4 次 <-1SD | 失控 |
| 10x | 连续 10 次测量落在均值同一侧 | 失控 |

## 配置说明

LLM 说明文功能需设置环境变量：

```bash
# .env 文件（可选，不影响核心判读功能）
OPENAI_API_KEY=sk-xxxxx
```

若未设置 API key，系统将输出结构化的 fallback 说明文，包含失控规则、测量值、建议操作。

## 输出示例

判读结果 JSON 结构：

```json
{
  "batch_id": "B001",
  "overall_status": "OUT_OF_CONTROL",
  "violations": [
    {
      "rule": "12s",
      "severity": "WARNING",
      "positions": [3],
      "values": [2.3],
      "explanation": "第3次测量值偏离均值+2.3SD，触发12s警告规则"
    }
  ],
  "ewma_chart": "base64...",
  "lj_chart": "base64..."
}
```

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |