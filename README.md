# Crypto Strategy Backtest Framework

这是一个用 Python 纯原生开发的轻量级加密货币量化策略回测系统。支持双本位（U本位/B本位）资产核算，内置 Black-Scholes 期权定价模块，并提供基于 Streamlit 的 Web 交互式可视化看板。

## 包含的策略

1. **策略 1（现货动态再平衡）**：利用 Alternative.me 的恐慌贪婪指数 (Fear & Greed Index)，在市场极端情绪下自动高抛低吸大饼现货，保持资产的动态平衡。
2. **策略 2（期权卖方策略）**：利用 Deribit 的 DVOL（隐含波动率指数）、IVP 以及 SKEW 数据，在 IVP 较高时自动卖出短期 Put（U本位，赚取权利金）或 Call（B本位，备兑卖出提取期权费缓冲下跌）。支持全流程的自动到期与交割结算模拟。

## 环境依赖准备

本项目推荐使用 Python 3.11 或更高版本，依赖的第三方库详见 `requirements.txt`。

```bash
# 1. 推荐创建虚拟环境（可选）
python3 -m venv .venv
source .venv/bin/activate  # Mac/Linux

# 2. 安装所有强制依赖组件
pip install -r requirements.txt
```

*(特别注意：不要使用 `python -m pip3`，请直接使用 `pip install`)*

## 如何启动与运行

项目提供了两种运行方式：**命令行(CLI)** 和 **Web 可视化看板**。

### 方式一：Web 可视化交互看板 (推荐)
提供图形化的资产曲线展示以及随时可以拖拽调整的策略阈值控件。启动后自动打开浏览器或访问给定的 Local URL。

```bash
streamlit run app.py
```
- **访问地址**：通常为 `http://localhost:8501`
- **功能特色**：支持中英双语言一键切换，支持历史时间区间截取与滑动拉条。

### 方式二：命令行极客模式 (CLI)
如果您只是想在终端下迅速跑一遍策略并保存为静态图片，可以直接执行对应的执行脚本：

```bash
# 运行策略 1 并输出控制台报告 + 本地 png 截图
python3 run_strategy_1.py

# 运行策略 2 并输出控制台报告 + 本地 png 截图
python3 run_strategy_2.py
```

## 工程目录结构

- `app.py`: Web Streamlit 看板的启动入口。
- `framework/`: 回测框架基建逻辑的核心引擎。
  - `engine.py`: 主体回测流控引擎（含双本位资产结算与期权 BS 理论日结映射）。
  - `loader.py`: 网络/本地 DataFrame 数据对齐拼接器。
  - `metrics.py`: 指标分析模块 (Max Drawdown, Sharpe, Annualized Return)。
- `strategies/`: 自定义的策略沙盒。
  - `strategy_1.py`: 恐慌贪婪再平衡算法实现。
  - `strategy_2.py`: Deribit IVP + SKEW 期权发车信号算法实现。
- `data/`: 存放回测依赖的各类 CSV 快照缓存（如币安大盘价格、DVOL 以及替代用的宏观情绪指数）。

## 未来数据扩展说明 (关于期权 SKEW 等长线回测)
架构已经预留了 `data/dvol_daily.csv` 中的接口列。当您获取或购买到了真正海量的 Deribit 诸如长线快照期权等收费历史数据后，将其拼接塞入 data 文件夹并补充相应维度的指标列数据，整个 `app.py` 看板**无需修改任何引擎代码**即可无缝载入进行超大跨度的期权组合仿真。
