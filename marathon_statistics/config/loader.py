"""
YAML Config 載入器
"""

from pathlib import Path

import yaml
from loguru import logger

from .models import FullConfig


class ConfigLoader:
    """YAML 配置檔載入器"""

    def __init__(self, config_dir: Path | str | None = None):
        """
        初始化載入器

        Args:
            config_dir: 配置檔目錄，預設為 configs/
        """
        self.config_dir = Path(config_dir) if config_dir else Path("configs")

    def load(self, config_path: Path | str) -> FullConfig:
        """
        載入配置檔

        Args:
            config_path: 配置檔路徑（相對或絕對）

        Returns:
            驗證過的 FullConfig 物件

        Raises:
            FileNotFoundError: 配置檔不存在
            ValueError: 配置檔格式錯誤或驗證失敗
        """
        path = Path(config_path)

        # 如果是絕對路徑或檔案存在，直接使用
        if path.is_absolute() or path.exists():
            pass
        else:
            # 否則嘗試在 config_dir 下尋找
            path = self.config_dir / path

        if not path.exists():
            raise FileNotFoundError(f"Config file not found: {path}")

        logger.info(f"載入配置檔: {path}")

        with open(path, "r", encoding="utf-8") as f:
            raw_config = yaml.safe_load(f)

        # 驗證並建立 config 物件
        config = FullConfig.model_validate(raw_config)

        # 驗證資料來源參照
        errors = config.validate_references()
        if errors:
            for error in errors:
                logger.error(error)
            raise ValueError(f"Config validation failed: {len(errors)} error(s)")

        logger.info(
            f"配置載入成功: {config.analysis_group.name} "
            f"({len(config.analysis_group.analyses)} 個分析)"
        )

        return config

    def load_analysis_group(self, group_id: str) -> FullConfig:
        """
        根據 ID 載入分析組

        搜尋 configs/analysis_groups/ 目錄

        Args:
            group_id: 分析組 ID

        Returns:
            FullConfig 物件
        """
        group_path = self.config_dir / "analysis_groups" / f"{group_id}.yaml"
        return self.load(group_path)

    def list_analysis_groups(self) -> list[str]:
        """
        列出所有可用的分析組 ID

        Returns:
            分析組 ID 列表
        """
        group_dir = self.config_dir / "analysis_groups"
        if not group_dir.exists():
            return []
        return sorted([p.stem for p in group_dir.glob("*.yaml")])

    def list_analysis_group_summaries(self) -> list[dict]:
        """
        列出所有分析組的摘要資訊

        Returns:
            包含 id, name, description 的字典列表
        """
        summaries = []
        for group_id in self.list_analysis_groups():
            try:
                config = self.load_analysis_group(group_id)
                summaries.append(
                    {
                        "id": group_id,
                        "name": config.analysis_group.name,
                        "description": config.analysis_group.description,
                        "analyses_count": len(config.analysis_group.analyses),
                    }
                )
            except Exception as e:
                logger.warning(f"無法載入分析組 {group_id}: {e}")
        return summaries
