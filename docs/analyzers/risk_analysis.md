# 風險分析技術文檔

## 概述

風險分析模組分析馬拉松賽事中的 DNF (Did Not Finish) 風險因素，包含配速穩定度分析、完賽時間預測、存活率分析等。

## Task 1: 風險階梯分析 (Risk Staircase)

### 目的
分析前半程配速執行力與崩盤 (DNF) 風險的關係。

### 方法

1. **穩定度計算 (RMSE)**
   - 取前 4 段配速 (5k, 10k, 15k, 20k)
   - 擬合線性回歸 `y = mx + c`
   - 計算殘差的 RMSE: `RMSE = √(Σ(yᵢ - ŷᵢ)² / n)`

2. **分組**
   - 依 RMSE 分位數分成 5 個等級
   - Level 1: 執行最精準 (最低 RMSE)
   - Level 5: 執行最混亂 (最高 RMSE)

3. **統計**
   - 計算各等級的 DNF 率
   - 計算平均配速衰退比率

### 輸出
- 雙軸組合圖
- 左軸: DNF 機率 (%)
- 右軸: 平均掉速幅度

### 解讀
- 高 RMSE (Level 5) 與高 DNF 風險呈正相關
- 配速紀律是完賽的重要因素

---

## Task 3: Monte Carlo 模擬

### 目的
預測穩健型 vs 暴衝型跑者的完賽時間分佈。

### 方法

1. **種子資料計算**
   - 穩健型: 前 20% (最低 RMSE)
   - 暴衝型: 後 20% (最高 RMSE)
   - 計算各組的 `Second Half Ratio` 平均值和標準差

2. **模擬**
   ```python
   second_half = np.random.normal(
       ratio_mean * half_time,
       ratio_std * half_time,
       n_simulations
   )
   finish_time = half_time + second_half
   ```

3. **視覺化**
   - Fan Chart: 百分位數扇形圖
   - Probability Density: KDE 曲線

### 參數
- `n_simulations`: 模擬次數 (預設 5000)
- `half_marathon_time`: 假設半馬時間 (預設 2:00:00)

### 解讀
- 穩健型跑者的完賽時間分佈較集中
- 暴衝型跑者的不確定性較高

---

## Task 4: 存活漏斗分析 (Survival Funnel)

### 目的
追蹤各檢查點的跑者存活率，找出 DNF 熱區。

### 方法

1. **檢查點定義**
   - 5k, 10k, 15k, 20k, 21k (半馬)
   - 25k, 30k, 35k, 40k, 終點

2. **存活率計算**
   ```python
   survival_rate = active_runners / total_runners * 100
   ```

3. **區段流失**
   ```python
   dnf_at_segment = prev_active - current_active
   ```

### 輸出
- 上圖: 存活曲線 (面積圖)
- 下圖: 各區段 DNF 人數 (長條圖)

### 解讀
- 識別 DNF 熱區 (通常在 30-35km)
- 評估賽道難度

---

## Task 5: 僵屍超車分析 (Zombie Passing)

### 目的
分析後半程「淨超車人數」與「掉速程度」的關係。

### 方法

1. **排名計算**
   - 計算 30k 和終點的排名
   - 淨超車 = 30k 排名 - 終點排名

2. **掉速分組**
   - 後 12km 配速 / 前 30km 配速
   - 分成: 加速、維持、輕微掉速、中度掉速、嚴重掉速

3. **統計**
   - 各組的平均淨超車人數

### 輸出
- 長條圖: 各掉速組別的平均淨超車

### 解讀
- 正值: 超越他人
- 負值: 被超越
- 嚴重掉速者通常被大量超越

---

## 程式碼位置

- **處理器**: `marathon_statistics/processors/charts/risk/`
- **模型**: `marathon_statistics/models/risk_analysis.py`
- **工具**: `marathon_statistics/utils/simulation_utils.py`

## 使用範例

### CLI 方式

```bash
# 執行風險分析
python -m marathon_statistics run-analysis configs/analysis_groups/2025_taipei_marathon.yaml -a risk_analysis
```

### Python API

```python
from marathon_statistics import AnalysisGroupRunner

# 建立執行器
runner = AnalysisGroupRunner()

# 執行風險分析
context = runner.run_single_analysis(
    config_path="configs/analysis_groups/2025_taipei_marathon.yaml",
    analysis_id="risk_analysis"
)

# 取得統計結果
risk_staircase = context.get_statistic('risk_staircase')
survival_data = context.get_statistic('survival_funnel')
```

### YAML 配置範例

```yaml
analyses:
  - id: "risk_analysis"
    name: "風險與波動性分析"
    type: "single_race"
    processors:
      - CheckpointParserProcessor
      - StabilityCalculatorProcessor
      - RiskStaircaseProcessor
      - MonteCarloProcessor
      - SurvivalFunnelProcessor
      - ZombiePassingProcessor
    data_sources:
      - source_id: "marathon_data"
    output_subdir: "risk"
```
