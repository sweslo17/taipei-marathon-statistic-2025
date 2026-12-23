# 馬拉松統計分析

分析 BraveLog 的馬拉松成績。這個 repo 在多台電腦上使用，而且是公開的。

## 指令

```bash
poetry install                       # 每台電腦第一次使用，或 poetry.lock 改變後
shasum -a 256 -c data.sha256         # 確認本機資料和另一台電腦相同
poetry run pytest
poetry run python -m marathon_statistics list-groups
poetry run python -m marathon_statistics run-group configs/analysis_groups/2026_taipei_marathon.yaml
```

## 分層

- `bravelog_crawler/`：抓資料，寫入 `data/`。不依賴 `marathon_statistics/`。
- `marathon_statistics/`：讀 `data/`，寫入 `outputs/`。不連網路。
- `configs/analysis_groups/`：每場賽事一個 YAML。新增賽事時加設定檔，不要在程式裡寫死年份或賽事名稱。

## 規則

- `data/` 和 `outputs/` 不進 git。資料含跑者個資，不要用 `git add -f` 加入。
- 資料檔由人手動同步。檔案不存在時，請使用者從另一台電腦複製，不要重新執行爬蟲。
- 資料檔改變後，更新並 commit `data.sha256`。
- 路徑一律相對於 repo 根目錄，不要寫入使用者家目錄的絕對路徑。

## 資料注意事項

- 2026 台北馬的部分 `chip_time` 是文字。`DataLoaderProcessor` 在讀取時轉成數字。
- 2026 台北馬的姓名有遮蔽（`王*明`），所以不能用姓名和其他賽事配對。
- 台北馬半馬的資料只有性別，沒有年齡分組。
- 配速和風險分析的檢查點定義只支援台北馬全馬。
- 賽道分析的地圖需要 repo 根目錄的 `2025_GPX.gpx`。沒有這個檔案時，程式略過地圖。
