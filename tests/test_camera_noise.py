"""Mock 相机检测噪声模拟单元测试"""

import pytest
from ose.config import CameraConfig
from ose.vision.field_detector import TrashItem


class TestCameraNoiseConfig:
    """检测噪声配置测试"""

    def test_detection_noise_disabled_by_default(self):
        """默认检测噪声关闭"""
        config = CameraConfig()
        assert config.detection_noise is False

    def test_noise_config_fields_exist(self):
        """噪声配置项存在"""
        config = CameraConfig()
        assert hasattr(config, "detection_noise")
        assert hasattr(config, "detection_confidence_min")
        assert hasattr(config, "detection_confidence_max")
        assert hasattr(config, "miss_detection_rate")
        assert hasattr(config, "false_positive_rate")
        assert hasattr(config, "position_jitter_px")
        assert hasattr(config, "size_jitter_pct")

    def test_confidence_min_max_defaults(self):
        """默认置信度范围在合理区间"""
        config = CameraConfig()
        assert 0 < config.detection_confidence_min < config.detection_confidence_max <= 1.0

    def test_miss_detection_rate_default(self):
        """默认漏检率在合理范围"""
        config = CameraConfig()
        assert 0 <= config.miss_detection_rate <= 1.0

    def test_false_positive_rate_default(self):
        """默认误检率在合理范围"""
        config = CameraConfig()
        assert 0 <= config.false_positive_rate <= 1.0

    def test_jitter_defaults(self):
        """默认抖动配置"""
        config = CameraConfig()
        assert config.position_jitter_px >= 0
        assert config.size_jitter_pct >= 0


class TestTrashItemConfidence:
    """TrashItem 置信度字段测试"""

    def test_trash_item_has_confidence(self):
        """TrashItem 包含置信度字段"""
        item = TrashItem(trash_type="foam", x=0.5, y=0.5, area_px=100, confidence=0.85)
        assert item.confidence == 0.85

    def test_trash_item_default_confidence(self):
        """TrashItem 默认置信度为 1.0"""
        item = TrashItem(trash_type="foam", x=0.5, y=0.5, area_px=100)
        assert item.confidence == 1.0

    def test_trash_item_confidence_field(self):
        """TrashItem 置信度字段可直接访问"""
        from dataclasses import asdict
        item = TrashItem(trash_type="foam", x=0.5, y=0.5, area_px=100, confidence=0.92)
        d = asdict(item)
        assert "confidence" in d
        assert d["confidence"] == 0.92

    def test_trash_item_types(self):
        """不同类型的垃圾都支持置信度"""
        for ttype in ["foam", "bottle_cap", "fishing_net"]:
            item = TrashItem(trash_type=ttype, x=0.5, y=0.5, area_px=100, confidence=0.8)
            assert item.trash_type == ttype
            assert item.confidence == 0.8


class TestMockArenaBackendNoise:
    """Mock 相机后端噪声模拟测试"""

    def test_noise_accessible_via_config(self):
        """可以通过配置启用噪声"""
        config = CameraConfig(
            backend="mock",
            detection_noise=True,
            detection_confidence_min=0.7,
            detection_confidence_max=0.95,
            miss_detection_rate=0.1,
            false_positive_rate=0.05,
            mock_trash_count=5,
            mock_car_count=2,
        )
        assert config.detection_noise is True
        assert config.detection_confidence_min == 0.7
        assert config.detection_confidence_max == 0.95
        assert config.miss_detection_rate == 0.1
        assert config.false_positive_rate == 0.05

    def test_mock_backend_instantiates(self):
        """MockArenaBackend 可以实例化（带噪声配置）"""
        from ose.vision.camera import MockArenaBackend
        config = CameraConfig(
            backend="mock",
            detection_noise=True,
            mock_trash_count=3,
            mock_car_count=1,
        )
        backend = MockArenaBackend(config)
        assert backend is not None

    def test_mock_backend_noise_off(self):
        """噪声关闭时也可以实例化"""
        from ose.vision.camera import MockArenaBackend
        config = CameraConfig(
            backend="mock",
            detection_noise=False,
            mock_trash_count=3,
            mock_car_count=1,
        )
        backend = MockArenaBackend(config)
        assert backend is not None
