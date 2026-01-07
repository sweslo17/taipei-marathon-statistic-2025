# 基礎統計分析技術文檔

## 概述

基礎統計分析提供馬拉松成績的全面統計檢視，包含完賽時間分布、性別比較、年齡組分析、國籍分析等。

## 統計指標

每個分析都會計算以下統計指標：

| 指標 | 說明 |
|------|------|
| `count` | 人數 |
| `mean` | 平均值 |
| `median` | 中位數 |
| `std` | 標準差 |
| `cv` | 變異係數 (標準差/平均值 %) |
| `Q1` | 第一四分位數 (25%) |
| `Q3` | 第三四分位數 (75%) |

## 分析類型

### 1. 整體分布分析 (OverallDistributionProcessor)

**目的**: 顯示全體跑者的完賽時間分布

**輸出**:
- 直方圖 (histogram)
- 統計參考線 (mean, median, Q1, Q3)

**程式碼位置**: `processors/charts/distribution.py`

---

### 2. 性別比較分析 (GenderComparisonProcessor)

**目的**: 比較男女跑者的成績分布

**方法**:
1. 依性別分組 (男/女)
2. 分別計算統計指標
3. 繪製並排直方圖

**輸出**:
- 上下兩行直方圖
- 共用 X 軸便於比較

**程式碼位置**: `processors/charts/gender.py`

---

### 3. 年齡組分析 (AgeGroupProcessor)

**目的**: 分析各年齡組的成績分布

**年齡分組**:
- 20-29歲
- 30-39歲
- 40-49歲
- 50-59歲
- 60歲+

**輸出**:
- 男女分開的多面板圖 (`age_group_男.png`, `age_group_女.png`)
- 每個年齡組一個子圖

**程式碼位置**: `processors/charts/age_group.py`

---

### 4. 國籍分析 (NationalityDistributionProcessor)

**目的**: 分析台灣 vs 國際跑者分布

**輸出**:
- 雙餅圖: 台灣/國際比例 + 國際跑者國籍分布

**程式碼位置**: `processors/charts/nationality.py`

---

### 5. 配速策略分析 (PacingStrategyProcessor)

**目的**: 深入分析跑者的配速策略

**方法**:

1. **特徵提取**
   - 分段配速 (秒/km)
   - 標準化配速 (NP = segment_pace / mean_pace)

2. **線性回歸**
   - 擬合 `NP = m × distance + c`
   - 斜率 m < 0 → 負配速
   - 斜率 m > 0 → 正配速

3. **K-Means 聚類**
   - 分成 4 個群集
   - 識別不同配速策略類型

4. **多元回歸**
   - 分析斜率和 RMSE 對完賽時間的影響

**輸出**:
- `pacing_strategy_spectrum.png` - 配速光譜圖
- `pacing_strategy_heatmap.png` - 配速熱力圖
- `pacing_profiles_spaghetti.png` - 個人配速曲線
- 等多張分析圖表

**程式碼位置**: `processors/charts/pacing_strategy.py`

---

## 資料模型

### StatisticsResult

```python
class StatisticsResult(BaseModel):
    group: str           # 分組名稱
    count: int           # 人數
    mean_seconds: float  # 平均時間（秒）
    mean_time_str: str   # 平均時間字串
    mean_pace: str       # 平均配速
    median_seconds: float
    median_time_str: str
    median_pace: str
    std_seconds: float
    std_time_str: str
    cv: float            # 變異係數
    q1_seconds: float
    q1_time_str: str
    q1_pace: str
    q3_seconds: float
    q3_time_str: str
    q3_pace: str
```

## 使用範例

```python
from marathon_statistics.analyzer import MarathonAnalyzer
from marathon_statistics.models import RaceConfig

# 建立分析器
config = RaceConfig.full_marathon()
analyzer = MarathonAnalyzer(config)

# 執行分析
context = analyzer.run()

# 取得統計結果
overall = context.get_statistic('overall')
gender = context.get_statistic('gender')
pacing = context.get_statistic('pacing_strategy')
```

## 自訂分析

可透過修改 Pipeline 來自訂分析流程：

```python
analyzer = MarathonAnalyzer(config)

# 移除不需要的處理器
analyzer.pipeline.remove("PacingStrategy")

# 新增自訂處理器
analyzer.pipeline.register(MyCustomProcessor())

# 執行分析
analyzer.run()
```
