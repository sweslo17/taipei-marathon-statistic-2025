"""
重複參賽者配對器
Repeat Runner Matcher Processor

識別同時參加 2025 台北馬拉松與 2026 渣打馬拉松的跑者
匹配條件：同姓名 + 同性別 + 同分齡組
"""

from loguru import logger

from ....constants import EXCLUDED_COMMON_NAMES
from ....core.multi_race_context import MultiRaceContext, RaceData
from ....models.repeat_runner import MatchedRunner, MatcherStatistics
from ..base_comparison import BaseComparisonProcessor


class RepeatRunnerMatcherProcessor(BaseComparisonProcessor):
    """
    重複參賽者配對器

    負責識別並配對兩場賽事的相同跑者，計算耐力係數等指標
    配對結果儲存至 context.comparison_results['matched_runners']
    """

    name = "RepeatRunnerMatcher"
    description = "重複參賽者配對"

    def process_multi(self, context: MultiRaceContext) -> MultiRaceContext:
        """執行跑者配對"""
        if not self.should_run_multi(context):
            logger.warning("需要至少 2 個賽事資料才能進行配對")
            return context

        context.ensure_output_dirs()

        logger.info("開始配對重複參賽者")

        # 取得兩場賽事資料
        races = list(context.races.values())
        taipei_race = None
        scm_race = None

        for race in races:
            if 'taipei' in race.source_id.lower():
                taipei_race = race
            elif 'standard' in race.source_id.lower():
                scm_race = race

        if not taipei_race or not scm_race:
            # fallback: 使用前兩個賽事
            taipei_race, scm_race = races[0], races[1]
            logger.warning(
                f"無法識別賽事類型，使用順序: {taipei_race.source_id} vs {scm_race.source_id}"
            )

        # 確保有 chip_time_seconds 欄位
        self.ensure_chip_time_seconds(taipei_race)
        self.ensure_chip_time_seconds(scm_race)

        # 執行配對
        matched_runners, stats = self._match_runners(taipei_race, scm_race)

        # 儲存結果
        context.set_comparison_result('matched_runners', matched_runners)
        context.set_comparison_result('matcher_statistics', stats)

        logger.info(f"配對完成: {stats.matched_count} 位跑者")
        logger.info(f"  - 進步: {stats.improved_count} 人")
        logger.info(f"  - 退步: {stats.declined_count} 人")
        logger.info(f"  - 持平: {stats.unchanged_count} 人")

        return context

    def _match_runners(
        self, taipei_race: RaceData, scm_race: RaceData
    ) -> tuple[list[MatchedRunner], MatcherStatistics]:
        """
        配對兩場賽事的跑者

        Args:
            taipei_race: 台北馬資料
            scm_race: 渣打馬資料

        Returns:
            配對成功的跑者列表與統計資料
        """
        taipei_df = taipei_race.df
        scm_df = scm_race.df

        # 建立台北馬索引: (name, gender, age_group) -> row
        taipei_index: dict[tuple, dict] = {}
        for _, row in taipei_df.iterrows():
            name = row.get('name', '')
            gender = row.get('gender', '')
            category = row.get('category', '')
            age_group = self._extract_age_group(category)

            if not all([name, gender, age_group]):
                continue

            key = (name, gender, age_group)
            # 只保留第一筆（避免重複）
            if key not in taipei_index:
                taipei_index[key] = row.to_dict()

        # 遍歷渣打馬跑者進行配對
        matched_runners: list[MatchedRunner] = []
        excluded_count = 0

        for _, scm_row in scm_df.iterrows():
            name = scm_row.get('name', '')
            gender = scm_row.get('gender', '')
            category = scm_row.get('category', '')
            age_group = self._extract_age_group(category)

            if not all([name, gender, age_group]):
                continue

            # 檢查是否為排除的常見名字
            if self._is_excluded_name(name, gender):
                excluded_count += 1
                continue

            key = (name, gender, age_group)
            if key not in taipei_index:
                continue

            taipei_row = taipei_index[key]

            # 提取時間資料並計算指標
            matched = self._create_matched_runner(
                name, gender, age_group, taipei_row, scm_row.to_dict()
            )
            if matched:
                matched_runners.append(matched)

        # 計算統計
        improved = sum(1 for r in matched_runners if r.improved)
        declined = sum(1 for r in matched_runners if r.declined)
        unchanged = sum(1 for r in matched_runners if r.unchanged)

        avg_diff = (
            sum(r.time_diff_seconds for r in matched_runners) / len(matched_runners)
            if matched_runners
            else 0
        )

        stats = MatcherStatistics(
            total_taipei_runners=len(taipei_df),
            total_scm_runners=len(scm_df),
            matched_count=len(matched_runners),
            excluded_count=excluded_count,
            improved_count=improved,
            declined_count=declined,
            unchanged_count=unchanged,
            avg_time_diff_seconds=avg_diff,
        )

        return matched_runners, stats

    def _extract_age_group(self, category) -> str | None:
        """
        從 category 欄位提取分齡組

        台北馬格式: "男40-49歲", "女20-29歲"
        渣打馬格式: "男40-49歲", "女20-29歲"

        Returns:
            分齡組字串，如 "40-49歲"
        """
        if category is None:
            return None

        # 確保是字串
        if not isinstance(category, str):
            return None

        if not category.strip():
            return None

        # 移除性別前綴
        age_part = category.strip()
        for prefix in ['男', '女']:
            if age_part.startswith(prefix):
                age_part = age_part[len(prefix):]
                break

        # 排除非分齡組類別
        excluded_keywords = ['國際選手', '視障選手', '國內菁英', '推輪椅']
        for keyword in excluded_keywords:
            if keyword in age_part:
                return None

        return age_part if age_part else None

    def _is_excluded_name(self, name: str, gender: str) -> bool:
        """檢查是否為排除的常見名字"""
        excluded_list = EXCLUDED_COMMON_NAMES.get(gender, [])
        # 只檢查名字部分（姓名最後兩個字）
        if len(name) >= 2:
            given_name = name[-2:]  # 取最後兩個字作為名
            return given_name in excluded_list
        return False

    def _is_valid_runner_data(self, row: dict, race_name: str) -> bool:
        """
        檢查跑者資料是否有效

        排除條件：
        - DNF (未完賽)
        - 資料有計時異常標記
        - 完賽時間為負數或不合理 (< 2小時 或 > 8小時)
        """
        # 檢查 DNF
        if row.get('is_dnf', False):
            logger.debug(f"排除 DNF 跑者: {row.get('name', '')} ({race_name})")
            return False

        # 檢查計時異常標記
        if row.get('has_timing_anomaly', False):
            logger.debug(f"排除計時異常跑者: {row.get('name', '')} ({race_name})")
            return False

        # 檢查完賽狀態
        finish_status = row.get('finish_status', '')
        if finish_status and finish_status.upper() in ['DNF', 'DNS', 'DSQ']:
            logger.debug(f"排除非正常完賽跑者: {row.get('name', '')} ({race_name})")
            return False

        # 檢查完賽時間是否合理
        chip_time = self._get_chip_time_seconds(row)
        if chip_time is not None:
            # 馬拉松合理完賽時間: 2小時 ~ 8小時
            min_time = 2 * 3600  # 2 小時
            max_time = 8 * 3600  # 8 小時

            if chip_time <= 0:
                logger.debug(f"排除負數完賽時間: {row.get('name', '')} ({race_name}), 時間={chip_time}")
                return False

            if chip_time < min_time or chip_time > max_time:
                logger.debug(
                    f"排除不合理完賽時間: {row.get('name', '')} ({race_name}), "
                    f"時間={chip_time/3600:.2f}小時"
                )
                return False

        return True

    def _create_matched_runner(
        self,
        name: str,
        gender: str,
        age_group: str,
        taipei_row: dict,
        scm_row: dict,
    ) -> MatchedRunner | None:
        """
        建立配對跑者資料

        Args:
            name: 跑者姓名
            gender: 性別
            age_group: 分齡組
            taipei_row: 台北馬原始資料
            scm_row: 渣打馬原始資料

        Returns:
            MatchedRunner 物件，若資料不完整或無效則回傳 None
        """
        try:
            # 檢查兩場資料是否都有效 (排除 DNF、計時異常、不合理時間)
            if not self._is_valid_runner_data(taipei_row, '台北馬'):
                return None
            if not self._is_valid_runner_data(scm_row, '渣打馬'):
                return None

            # 提取台北馬完賽時間
            taipei_finish = self._get_chip_time_seconds(taipei_row)
            if taipei_finish is None:
                return None

            # 提取渣打馬完賽時間
            scm_finish = self._get_chip_time_seconds(scm_row)
            if scm_finish is None:
                return None

            # 提取台北馬半程時間 (CP5 = 21.097km)
            taipei_half = self._get_checkpoint_time(taipei_row, '5')  # CP5
            if taipei_half is None:
                return None

            # 提取渣打馬半程時間 (CP2 = 20km)
            scm_half = self._get_checkpoint_time(scm_row, '2')  # CP2
            if scm_half is None:
                return None

            # 計算耐力係數
            # 台北馬: 後半 (CP5 到 finish) / 前半 (start 到 CP5)
            taipei_second_half = taipei_finish - taipei_half
            taipei_endurance = taipei_second_half / taipei_half if taipei_half > 0 else 1.0

            # 渣打馬: 後半 (CP2 到 finish) / 前半 (start 到 CP2)
            scm_second_half = scm_finish - scm_half
            scm_endurance = scm_second_half / scm_half if scm_half > 0 else 1.0

            # 時間差
            time_diff = scm_finish - taipei_finish

            # 提取分段資料（可選）
            taipei_segments = self._extract_segments_taipei(taipei_row)
            scm_segments = self._extract_segments_scm(scm_row)

            return MatchedRunner(
                name=name,
                gender=gender,
                age_group=age_group,
                taipei_finish_seconds=taipei_finish,
                taipei_half_seconds=taipei_half,
                taipei_endurance_index=taipei_endurance,
                scm_finish_seconds=scm_finish,
                scm_half_seconds=scm_half,
                scm_endurance_index=scm_endurance,
                time_diff_seconds=time_diff,
                taipei_segments=taipei_segments,
                scm_segments=scm_segments,
            )

        except (KeyError, TypeError, ValueError) as e:
            logger.debug(f"建立配對跑者失敗 ({name}): {e}")
            return None

    def _get_chip_time_seconds(self, row: dict) -> float | None:
        """從資料列取得晶片完賽時間（秒）"""
        # 優先使用已計算的欄位
        if 'chip_time_seconds' in row and row['chip_time_seconds'] is not None:
            return float(row['chip_time_seconds'])

        # 從 raw_record 提取
        raw_record = row.get('raw_record')
        if not raw_record or 'cp' not in raw_record:
            return None

        cp = raw_record['cp']

        # 尋找 FINISH 檢查點
        for key in ['11', '4', '99', 'finish', 'FINISH']:
            if key in cp:
                checkpoint = cp[key]
                if 'chip_time' in checkpoint:
                    return float(checkpoint['chip_time'])

        return None

    def _get_checkpoint_time(self, row: dict, cp_id: str) -> float | None:
        """從資料列取得指定檢查點的晶片時間（秒）"""
        raw_record = row.get('raw_record')
        if not raw_record or 'cp' not in raw_record:
            return None

        cp = raw_record['cp']
        if cp_id not in cp:
            return None

        checkpoint = cp[cp_id]
        if 'chip_time' in checkpoint:
            return float(checkpoint['chip_time'])

        return None

    def _extract_segments_taipei(self, row: dict) -> dict[str, float] | None:
        """
        提取台北馬分段配速資料

        分段定義:
        - 巡航期: 0-21K (CP1-5)
        - 過渡期: 21-30K (CP5-8)
        - 決勝期: 30-42K (CP8-11)
        """
        try:
            raw_record = row.get('raw_record')
            if not raw_record or 'cp' not in raw_record:
                return None

            cp = raw_record['cp']

            # 取得檢查點時間
            cp5_time = self._get_cp_chip_time(cp, '5')  # 21K
            cp8_time = self._get_cp_chip_time(cp, '8')  # 30K
            cp11_time = self._get_cp_chip_time(cp, '11')  # Finish

            if None in [cp5_time, cp8_time, cp11_time]:
                return None

            # 計算分段配速 (秒/公里)
            cruise_pace = cp5_time / 21.097  # 0-21K
            transition_pace = (cp8_time - cp5_time) / (30 - 21.097)  # 21-30K
            final_pace = (cp11_time - cp8_time) / (42.195 - 30)  # 30-42K

            return {
                'cruise': cruise_pace,
                'transition': transition_pace,
                'final': final_pace,
            }
        except (KeyError, TypeError, ValueError, ZeroDivisionError):
            return None

    def _extract_segments_scm(self, row: dict) -> dict[str, float] | None:
        """
        提取渣打馬分段配速資料

        分段定義:
        - 巡航期: 0-20K (CP1-2)
        - 過渡期: 20-30.8K (CP2-3)
        - 決勝期: 30.8-42K (CP3-4)
        """
        try:
            raw_record = row.get('raw_record')
            if not raw_record or 'cp' not in raw_record:
                return None

            cp = raw_record['cp']

            # 取得檢查點時間
            cp2_time = self._get_cp_chip_time(cp, '2')  # 20K
            cp3_time = self._get_cp_chip_time(cp, '3')  # 30.8K
            cp4_time = self._get_cp_chip_time(cp, '4')  # Finish

            if None in [cp2_time, cp3_time, cp4_time]:
                return None

            # 計算分段配速 (秒/公里)
            cruise_pace = cp2_time / 20  # 0-20K
            transition_pace = (cp3_time - cp2_time) / (30.8 - 20)  # 20-30.8K
            final_pace = (cp4_time - cp3_time) / (42.195 - 30.8)  # 30.8-42K

            return {
                'cruise': cruise_pace,
                'transition': transition_pace,
                'final': final_pace,
            }
        except (KeyError, TypeError, ValueError, ZeroDivisionError):
            return None

    def _get_cp_chip_time(self, cp: dict, cp_id: str) -> float | None:
        """從檢查點資料取得晶片時間"""
        if cp_id not in cp:
            return None
        checkpoint = cp[cp_id]
        if 'chip_time' in checkpoint:
            return float(checkpoint['chip_time'])
        return None
