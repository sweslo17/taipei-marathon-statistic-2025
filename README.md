# 馬拉松統計分析工具

馬拉松成績統計分析工具，支援多賽事分析與跨賽事比較。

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

### 多賽事分析架構
- **分析組 (Analysis Group)** - 組織多個相關分析
- **個別分析 (Analysis)** - 可獨立執行的分析單元
- **跨賽事比較** - 比較不同賽事的統計數據
- **重複參賽者追蹤** - 追蹤同一跑者在不同賽事的表現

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

### 使用配置檔執行分析

```bash
# 執行整個分析組
python -m marathon_statistics run-group configs/analysis_groups/2025_taipei_marathon.yaml

# 執行分析組中的特定分析
python -m marathon_statistics run-group configs/example.yaml --analyses basic_statistics pacing_analysis

# 執行單一分析
python -m marathon_statistics run-analysis configs/example.yaml -a basic_statistics

# 不加時間戳記
python -m marathon_statistics run-group configs/example.yaml --no-timestamp
```

### 查看可用資源

```bash
# 列出所有可用的分析組
python -m marathon_statistics list-groups

# 列出配置檔中的所有分析
python -m marathon_statistics list-analyses configs/analysis_groups/2025_taipei_marathon.yaml

# 列出所有可用的 Processors
python -m marathon_statistics list-processors
```

## 配置檔格式

使用 YAML 格式定義三層分析架構：

```yaml
# configs/analysis_groups/example.yaml
analysis_group:
  id: "example_analysis"
  name: "範例分析組"
  description: "說明文字"
  output_dir: "outputs/example"

  analyses:
    # 單一賽事分析
    - id: "basic_statistics"
      name: "基礎統計分析"
      type: "single_race"
      processors:
        - OverallDistributionProcessor
        - GenderComparisonProcessor
        - AgeGroupProcessor
      data_sources:
        - source_id: "race_2025"
      output_subdir: "basic"

    # 跨賽事比較
    - id: "cross_comparison"
      name: "跨賽事比較"
      type: "cross_race"
      processors:
        - CrossRaceComparisonProcessor
      data_sources:
        - source_id: "race_2025"
          role: "primary"
        - source_id: "race_2024"
          role: "comparison"
      output_subdir: "comparison"

data_sources:
  - id: "race_2025"
    name: "2025 馬拉松"
    file: "data/2025_marathon.jsonl"
    race_config:
      name: "2025馬拉松"
      name_en: "2025 Marathon"
      distance_km: 42.195
      time_min_minutes: 120
      time_max_minutes: 330
      bin_size_minutes: 5
```

### 分析類型

| 類型 | 說明 |
|------|------|
| `single_race` | 單一賽事分析 |
| `cross_race` | 跨賽事比較分析 |

### 資料來源角色

| 角色 | 說明 |
|------|------|
| `primary` | 主要分析對象 |
| `comparison` | 比較基準 |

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
      "2": {"chip_time": 3000}
    }
  }
}
```

## 輸出目錄結構

```
outputs/
└── {analysis_group_id}/
    └── {timestamp}/
        ├── execution_summary.json
        ├── {analysis_subdir}/
        │   ├── charts/
        │   │   ├── overall_distribution.png
        │   │   ├── gender_comparison.png
        │   │   └── ...
        │   └── reports/
        │       └── statistics_report.md
        └── ...
```

## 可用的 Processors

### 資料處理
- `DataLoaderProcessor` - 載入 JSONL 資料

### 基礎圖表
- `OverallDistributionProcessor` - 全體完賽時間分布
- `GenderComparisonProcessor` - 性別比較
- `AgeGroupProcessor` - 年齡組分析
- `NationalityDistributionProcessor` - 國籍分布
- `TaiwanVsForeignProcessor` - 台灣 vs 外國跑者
- `CountryRankingProcessor` - 國家排名
- `GenderAgeDistributionProcessor` - 性別年齡分布
- `PacingEffectProcessor` - 配速影響分析
- `CoursePainProcessor` - 賽道痛苦指數
- `PacingStrategyProcessor` - 配速策略分析

### 風險分析
- `CheckpointParserProcessor` - 檢查點解析
- `StabilityCalculatorProcessor` - 穩定度計算
- `RiskStaircaseProcessor` - 風險階梯圖
- `MonteCarloProcessor` - Monte Carlo 模擬
- `SurvivalFunnelProcessor` - 存活漏斗圖
- `ZombiePassingProcessor` - 僵屍超車分析

### 報告
- `StatisticsReportProcessor` - 統計報告
- `AIReportProcessor` - AI 生成報告

### 跨賽事比較
- `CrossRaceComparisonProcessor` - 跨賽事比較
- `RepeatRunnerTrackerProcessor` - 重複參賽者追蹤

## 專案架構

```
marathon_statistics/
├── config/                     # 配置模組
│   ├── models.py               # 配置資料模型
│   ├── loader.py               # YAML 載入器
│   └── registry.py             # Processor 註冊表
├── core/                       # 核心模組
│   ├── base_processor.py       # 處理器基類
│   ├── context.py              # 分析上下文
│   ├── multi_race_context.py   # 多賽事上下文
│   └── pipeline.py             # 處理管線
├── models/                     # 資料模型
│   ├── race_config.py          # 比賽設定
│   ├── statistics.py           # 統計結果
│   ├── pacing_strategy.py      # 配速策略
│   └── risk_analysis.py        # 風險分析
├── orchestrator/               # 執行協調
│   ├── analysis_runner.py      # 分析執行器
│   ├── analysis_group_runner.py # 分析組執行器
│   └── output_manager.py       # 輸出管理
├── processors/                 # 處理器
│   ├── data/                   # 資料處理
│   ├── charts/                 # 圖表生成
│   │   └── risk/               # 風險分析圖表
│   ├── analysis/               # 分析處理
│   ├── comparison/             # 跨賽事比較
│   └── reports/                # 報告生成
├── utils/                      # 工具函數
└── main.py                     # CLI 入口
```

## 技術棧

- **資料處理**: pandas, numpy, scipy
- **視覺化**: matplotlib, seaborn, folium
- **機器學習**: scikit-learn
- **資料模型**: Pydantic V2
- **配置管理**: PyYAML
- **日誌**: loguru
- **套件管理**: Poetry

## 授權條款

MIT License
