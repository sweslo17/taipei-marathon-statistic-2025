# 系統架構

## 概述

本專案採用 **Pipeline 模式** 設計，將資料分析流程拆分為多個獨立的處理器 (Processor)，透過管線 (Pipeline) 串接執行。

## 核心元件

### 1. BaseProcessor (處理器基類)

所有處理器都繼承自 `BaseProcessor`，需實作 `process()` 方法：

```python
class BaseProcessor(ABC):
    name: str = "BaseProcessor"
    description: str = "Base processor class"

    @abstractmethod
    def process(self, context: AnalysisContext) -> AnalysisContext:
        pass

    def should_run(self, context: AnalysisContext) -> bool:
        return True
```

### 2. AnalysisContext (分析上下文)

所有處理器共享的狀態容器：

```python
class AnalysisContext(BaseModel):
    race_config: RaceConfig      # 比賽設定
    base_dir: Path               # 基礎目錄
    df: pd.DataFrame | None      # 分析資料
    _statistics: dict            # 統計結果
    charts: list[Path]           # 生成的圖表
    reports: list[str]           # 生成的報告
```

### 3. AnalysisPipeline (處理管線)

管理處理器的執行順序：

```python
class AnalysisPipeline:
    def register(self, processor: BaseProcessor) -> 'AnalysisPipeline'
    def insert_before(self, target_name: str, processor: BaseProcessor)
    def insert_after(self, target_name: str, processor: BaseProcessor)
    def remove(self, name: str) -> 'AnalysisPipeline'
    def run(self, context: AnalysisContext) -> AnalysisContext
```

## 資料流

```
┌─────────────────────────────────────────────────────────────┐
│               AnalysisGroupRunner.run_group()               │
│                     (YAML 配置驅動)                          │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│              AnalysisPipeline.run(context)                  │
│                                                             │
│  for processor in self._processors:                        │
│      context = processor.process(context)                  │
└──────────────────────────────┬──────────────────────────────┘
                               │
          ┌────────────────────┼────────────────────┐
          ▼                    ▼                    ▼
    ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
    │ DataLoader   │  │ Chart Procs  │  │ Report Procs │
    │              │  │              │  │              │
    │ • 載入資料   │  │ • 計算統計   │  │ • 格式化報告 │
    │ • 清理資料   │  │ • 繪製圖表   │  │ • 生成報告   │
    │ • 提取特徵   │  │ • 儲存圖表   │  │              │
    └──────────────┘  └──────────────┘  └──────────────┘
          │                   │                    │
          └───────────────────┼────────────────────┘
                              │
                              ▼
                      ┌───────────────────┐
                      │ AnalysisContext   │
                      │                   │
                      │ • df (DataFrame)  │
                      │ • _statistics{}   │
                      │ • charts[]        │
                      │ • reports[]       │
                      └───────────────────┘
```

## 處理器分類

### 資料處理器 (`processors/data/`)
- `DataLoaderProcessor` - 載入並清理資料

### 分析處理器 (`processors/analysis/`)
- `CheckpointParserProcessor` - 解析檢查點時間
- `StabilityCalculatorProcessor` - 計算配速穩定度

### 圖表處理器 (`processors/charts/`)
- `OverallDistributionProcessor` - 整體分布圖
- `GenderComparisonProcessor` - 性別比較圖
- `AgeGroupProcessor` - 年齡組分析圖
- `PacingStrategyProcessor` - 配速策略分析

### 風險圖表處理器 (`processors/charts/risk/`)
- `RiskStaircaseProcessor` - 風險階梯圖
- `MonteCarloProcessor` - Monte Carlo 模擬
- `SurvivalFunnelProcessor` - 存活漏斗圖
- `ZombiePassingProcessor` - 僵屍超車分析

### 報告處理器 (`processors/reports/`)
- `StatisticsReportProcessor` - 統計報告
- `AIReportProcessor` - AI 生成報告

## 如何新增處理器

1. 繼承 `BaseProcessor` 或 `BaseChartProcessor`
2. 實作 `process()` 或 `generate_chart()` 方法
3. 在 `processors/__init__.py` 匯出
4. 在 `config/registry.py` 中註冊
5. 在 YAML 配置檔中使用

```python
class MyNewProcessor(BaseChartProcessor):
    name = "MyNewChart"
    description = "我的新圖表"
    filename = "my_chart.png"

    def generate_chart(self, context: AnalysisContext) -> Path | None:
        # 實作圖表生成邏輯
        fig, ax = plt.subplots()
        # ...
        return self.save_chart(fig, context)
```

在 YAML 配置檔中使用：

```yaml
analyses:
  - id: "my_analysis"
    processors:
      - MyNewProcessor
```

## 設計原則

1. **單一職責** - 每個處理器只做一件事
2. **開放封閉** - 新增處理器不需修改現有程式碼
3. **依賴注入** - 透過 Context 傳遞共享狀態
4. **可組合性** - Pipeline 支援動態修改處理器順序
