# 配置檔說明

此目錄存放分析組配置檔。

## 目錄結構

```
configs/
├── README.md                    # 本說明檔
└── analysis_groups/             # 分析組配置
    ├── 2025_taipei_marathon.yaml
    └── cross_race_example.yaml
```

## 配置檔結構

每個配置檔包含三個主要部分：

### 1. analysis_group - 分析組定義

```yaml
analysis_group:
  id: "unique_id"              # 唯一識別碼
  name: "分析組名稱"            # 顯示名稱
  description: "說明文字"       # 描述
  output_dir: "outputs/xxx"    # 輸出目錄
  analyses: [...]              # 分析列表
```

### 2. analyses - 個別分析定義

```yaml
analyses:
  - id: "analysis_id"          # 分析識別碼
    name: "分析名稱"            # 顯示名稱
    type: "single_race"        # 類型: single_race 或 cross_race
    processors:                # 使用的處理器列表
      - ProcessorName1
      - ProcessorName2
    data_sources:              # 資料來源
      - source_id: "data_id"
        role: "primary"        # 角色: primary 或 comparison
    output_subdir: "subdir"    # 子目錄名稱
    enabled: true              # 是否啟用（預設 true）
```

### 3. data_sources - 資料來源定義

```yaml
data_sources:
  - id: "data_id"              # 資料來源識別碼
    name: "資料名稱"            # 顯示名稱
    file: "data/race.jsonl"    # 資料檔案路徑
    gpx_file: "data/race.gpx"  # GPX 路線檔案（可選，用於地圖視覺化）
    race_config:               # 賽事設定
      name: "賽事名稱"
      name_en: "Race Name"
      distance_km: 42.195
      time_min_minutes: 120
      time_max_minutes: 330
      bin_size_minutes: 5
```

## 分析類型

| 類型 | 說明 | 最少資料來源 |
|------|------|-------------|
| `single_race` | 單一賽事分析 | 1 |
| `cross_race` | 跨賽事比較 | 2 |

## 資料來源角色

| 角色 | 說明 |
|------|------|
| `primary` | 主要分析對象（預設） |
| `comparison` | 比較基準 |

## 可用的 Processors

執行以下命令查看所有可用的 Processors：

```bash
python -m marathon_statistics list-processors
```

### 常用組合

**基礎統計分析：**
```yaml
processors:
  - OverallDistributionProcessor
  - GenderComparisonProcessor
  - AgeGroupProcessor
  - NationalityDistributionProcessor
  - TaiwanVsForeignProcessor
  - CountryRankingProcessor
  - GenderAgeDistributionProcessor
  - StatisticsReportProcessor
```

**配速分析：**
```yaml
processors:
  - CoursePainProcessor
  - PacingStrategyProcessor
```

**風險分析：**
```yaml
processors:
  - CheckpointParserProcessor
  - StabilityCalculatorProcessor
  - RiskStaircaseProcessor
  - MonteCarloProcessor
  - SurvivalFunnelProcessor
  - ZombiePassingProcessor
```

## 使用範例

### 執行整個分析組

```bash
python -m marathon_statistics run-group configs/analysis_groups/2025_taipei_marathon.yaml
```

### 執行特定分析

```bash
python -m marathon_statistics run-group configs/analysis_groups/2025_taipei_marathon.yaml --analyses basic_statistics
```

### 列出分析

```bash
python -m marathon_statistics list-analyses configs/analysis_groups/2025_taipei_marathon.yaml
```
