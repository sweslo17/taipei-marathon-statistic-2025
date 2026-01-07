# 台北馬拉松統計分析工具

2025 台北馬拉松成績統計分析工具，提供完整的賽事數據分析功能。

## 功能特色

### 基礎統計分析
- **完賽時間分布** - 全體跑者完賽時間直方圖與統計指標
- **性別比較分析** - 男女跑者成績分布對比
- **年齡組分析** - 各年齡組成績統計與分布
- **國籍分析** - 台灣 vs 國際跑者表現比較
- **配速策略分析** - K-Means 聚類與線性回歸分析

### 風險與波動性分析
- **風險階梯圖** - 配速穩定度與 DNF 率的關係
- **Monte Carlo 模擬** - 完賽時間機率分佈預測
- **存活漏斗圖** - 各檢查點 DNF 分析
- **僵屍超車分析** - 後段超車/被超車分析

## 安裝方式

### 環境需求
- Python 3.11+
- Poetry

### 安裝步驟

```bash
# 複製專案
git clone https://github.com/your-username/taipei-marathon-statistic.git
cd taipei-marathon-statistic

# 安裝依賴
poetry install
```

## 使用方式

### 基礎分析

```bash
# 執行全馬分析
python -m marathon_statistics

# 執行半馬分析
python -m marathon_statistics --half

# 使用自訂資料檔
python -m marathon_statistics --data data/sample_data.jsonl
```

### 風險分析

```bash
# 執行風險分析
python -m marathon_statistics --risk

# 使用樣本資料測試
python -m marathon_statistics --risk --data data/sample_data.jsonl
```

### 指定輸出目錄

```bash
python -m marathon_statistics --output ./output
```

## 資料格式

資料檔案為 JSONL 格式，每行一筆 JSON 記錄：

```json
{
  "bib": "12345",
  "name": "跑者姓名",
  "gender": "男",
  "category": "男30-39歲",
  "country": "TPE",
  "chip_time_seconds": 14400,
  "is_dnf": false,
  "raw_record": {
    "cp": {
      "1": {"chip_time": 1500},
      "2": {"chip_time": 3000},
      ...
    }
  }
}
```

## 輸出圖表

分析完成後，圖表將儲存至 `chart/` 目錄：

| 圖表 | 說明 |
|------|------|
| `overall_distribution.png` | 全體完賽時間分布 |
| `gender_comparison.png` | 性別比較 |
| `age_group_*.png` | 年齡組分析 |
| `nationality_distribution.png` | 國籍分布 |
| `pacing_strategy_*.png` | 配速策略分析 |
| `task1_risk_staircase.png` | 風險階梯圖 |
| `task3a_fan_chart.png` | Monte Carlo 扇形圖 |
| `task4_survival_funnel.png` | 存活漏斗圖 |
| `task5_zombie_passing.png` | 僵屍超車分析 |

## 專案架構

```
marathon_statistics/
├── core/                    # 核心模組
│   ├── base_processor.py    # 處理器基類
│   ├── context.py           # 分析上下文
│   └── pipeline.py          # 處理管線
├── models/                  # 資料模型
│   ├── race_config.py       # 比賽設定
│   ├── statistics.py        # 統計結果
│   ├── pacing_strategy.py   # 配速策略
│   └── risk_analysis.py     # 風險分析
├── processors/              # 處理器
│   ├── data/                # 資料處理
│   ├── charts/              # 圖表生成
│   │   ├── risk/            # 風險分析圖表
│   │   └── ...
│   ├── analysis/            # 分析處理
│   └── reports/             # 報告生成
├── utils/                   # 工具函數
├── analyzer.py              # 基礎分析器
├── risk_analyzer.py         # 風險分析器
└── main.py                  # 主入口
```

## 技術棧

- **資料處理**: pandas, numpy, scipy
- **視覺化**: matplotlib, seaborn, folium
- **機器學習**: scikit-learn
- **資料模型**: Pydantic V2
- **日誌**: loguru
- **套件管理**: Poetry

## 授權條款

MIT License
