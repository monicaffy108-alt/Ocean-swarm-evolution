"""SORT 目标跟踪算法单元测试"""

import math
import numpy as np
import pytest

from ose.vision.tracker import (
    KalmanBoxTracker,
    SORTTracker,
    Detection,
    bbox_iou,
    greedy_match,
    linear_sum_assignment,
)


class TestBboxIoU:
    """交并比 (IoU) 计算测试"""

    def test_identical_boxes(self):
        """完全相同的两个框 IoU 应为 1.0"""
        assert abs(bbox_iou((0, 0, 10, 10), (0, 0, 10, 10)) - 1.0) < 1e-6

    def test_no_overlap(self):
        """完全不重叠的两个框 IoU 应为 0"""
        assert bbox_iou((0, 0, 5, 5), (20, 20, 5, 5)) == 0.0

    def test_partial_overlap(self):
        """部分重叠的 IoU 计算"""
        expected = 25 / 175
        result = bbox_iou((0, 0, 10, 10), (5, 5, 10, 10))
        assert abs(result - expected) < 1e-6

    def test_one_inside_another(self):
        """一个框完全在另一个内部"""
        result = bbox_iou((0, 0, 10, 10), (0, 0, 4, 4))
        expected = 16 / 100
        assert abs(result - expected) < 1e-6

    def test_touching_edges(self):
        """边缘相切的 IoU 为 0"""
        assert bbox_iou((0, 0, 10, 10), (10, 0, 10, 10)) == 0.0

    def test_zero_size_box(self):
        """零尺寸框"""
        assert bbox_iou((0, 0, 0, 0), (0, 0, 10, 10)) == 0.0


class TestGreedyMatch:
    """贪心匹配算法测试"""

    def test_empty_matrix(self):
        """空矩阵返回空结果"""
        cost = np.array([]).reshape(0, 0)
        row_inds, col_inds = greedy_match(cost)
        assert len(row_inds) == 0
        assert len(col_inds) == 0

    def test_perfect_match(self):
        """完美匹配"""
        cost = np.array([
            [0.1, 0.9],
            [0.9, 0.1],
        ])
        row_inds, col_inds = greedy_match(cost)
        assert len(row_inds) == 2
        matched_pairs = set(zip(row_inds.tolist(), col_inds.tolist()))
        assert (0, 0) in matched_pairs
        assert (1, 1) in matched_pairs

    def test_one_row_one_col(self):
        """单行单列"""
        cost = np.array([[0.5]])
        row_inds, col_inds = greedy_match(cost)
        assert len(row_inds) == 1
        assert row_inds[0] == 0
        assert col_inds[0] == 0

    def test_more_rows_than_cols(self):
        """行多于列"""
        cost = np.array([
            [0.1],
            [0.2],
            [0.3],
        ])
        row_inds, col_inds = greedy_match(cost)
        assert len(row_inds) == 1
        assert row_inds[0] == 0

    def test_more_cols_than_rows(self):
        """列多于行"""
        cost = np.array([[0.3, 0.1, 0.2]])
        row_inds, col_inds = greedy_match(cost)
        assert len(col_inds) == 1
        assert col_inds[0] == 1


class TestLinearSumAssignment:
    """分配函数测试（含 scipy 回退）"""

    def test_returns_valid_result(self):
        """返回有效的分配结果"""
        cost = np.array([
            [0.1, 0.8],
            [0.7, 0.2],
        ])
        row_inds, col_inds = linear_sum_assignment(cost)
        assert len(row_inds) == 2
        assert len(col_inds) == 2
        assert len(set(row_inds.tolist())) == 2
        assert len(set(col_inds.tolist())) == 2


class TestKalmanBoxTracker:
    """卡尔曼滤波跟踪器测试"""

    def test_initial_state(self):
        """跟踪器初始状态"""
        tracker = KalmanBoxTracker(track_id=1, x=10, y=20, w=4, h=6)
        assert tracker.track_id == 1
        assert tracker.time_since_update == 0
        assert tracker.hits == 1
        assert tracker.age == 0

    def test_bbox_property(self):
        """bbox 属性返回 (x, y, w, h)"""
        tracker = KalmanBoxTracker(track_id=1, x=10, y=20, w=4, h=6)
        x, y, w, h = tracker.bbox
        assert abs(x - 10) < 0.01
        assert abs(y - 20) < 0.01
        assert abs(w - 4) < 0.01
        assert abs(h - 6) < 0.01

    def test_predict(self):
        """预测步骤"""
        tracker = KalmanBoxTracker(track_id=1, x=10, y=20, w=4, h=6)
        x_before, y_before, _, _ = tracker.bbox
        tracker.predict()
        x_after, y_after, _, _ = tracker.bbox
        # 初始速度为 0，预测后位置基本不变
        assert abs(x_after - x_before) < 0.1
        assert abs(y_after - y_before) < 0.1
        assert tracker.time_since_update == 1
        assert tracker.age == 1

    def test_update_with_detection(self):
        """使用 Detection 更新"""
        tracker = KalmanBoxTracker(track_id=1, x=10, y=20, w=4, h=6)
        tracker.predict()
        tracker.update(Detection(x=11, y=21, w=4, h=6))
        assert tracker.time_since_update == 0
        assert tracker.hits == 2

    def test_velocity(self):
        """速度估计"""
        tracker = KalmanBoxTracker(track_id=1, x=0, y=0, w=2, h=2)
        # 连续向右移动
        for i in range(1, 10):
            tracker.predict()
            tracker.update(Detection(x=i * 0.5, y=0, w=2, h=2))
        vx, vy = tracker.velocity
        # 每步移动 0.5，速度应该接近 0.5
        assert vx > 0.3
        assert abs(vy) < 0.1

    def test_time_since_update_increments_on_predict(self):
        """predict 后 time_since_update 递增"""
        tracker = KalmanBoxTracker(track_id=1, x=0, y=0, w=2, h=2)
        assert tracker.time_since_update == 0
        tracker.predict()
        assert tracker.time_since_update == 1
        tracker.predict()
        assert tracker.time_since_update == 2

    def test_time_since_update_resets_on_update(self):
        """update 后 time_since_update 重置为 0"""
        tracker = KalmanBoxTracker(track_id=1, x=0, y=0, w=2, h=2)
        tracker.predict()
        tracker.predict()
        assert tracker.time_since_update == 2
        tracker.update(Detection(x=0, y=0, w=2, h=2))
        assert tracker.time_since_update == 0


class TestSORTTracker:
    """SORT 多目标跟踪器测试"""

    def test_empty_init(self):
        """初始化时没有跟踪器"""
        tracker = SORTTracker()
        assert tracker.track_count == 0
        assert tracker._frame_count == 0

    def test_first_frame_creates_trackers(self):
        """第一帧检测应创建新跟踪器"""
        tracker = SORTTracker(max_age=5, min_hits=3, iou_threshold=0.3)
        detections = [
            Detection(x=10, y=10, w=2, h=2),
            Detection(x=30, y=30, w=2, h=2),
        ]
        tracks = tracker.update(detections)
        assert tracker.track_count == 2
        assert tracker._frame_count == 1
        # min_hits=3，第一帧还不会输出确认的跟踪结果
        assert len(tracks) == 0

    def test_track_confirmed_after_min_hits(self):
        """连续命中 min_hits 次后确认为正式跟踪"""
        tracker = SORTTracker(max_age=5, min_hits=3, iou_threshold=0.3)
        det = Detection(x=10, y=10, w=2, h=2)

        tracks1 = tracker.update([det])
        assert len(tracks1) == 0
        assert tracker.track_count == 1

        tracks2 = tracker.update([det])
        assert len(tracks2) == 0

        tracks3 = tracker.update([det])
        assert len(tracks3) == 1

    def test_track_disappears_after_max_age(self):
        """跟踪丢失 max_age+1 帧后删除"""
        # 注意: time_since_update <= max_age 时保留
        # 所以 max_age=2 意味着丢失 3 帧后删除
        tracker = SORTTracker(max_age=2, min_hits=1, iou_threshold=0.3)
        det = Detection(x=10, y=10, w=2, h=2)

        tracker.update([det])
        assert tracker.track_count == 1

        # 丢失1帧 (time_since_update=1, <=2 → 保留)
        tracker.update([])
        assert tracker.track_count == 1

        # 丢失2帧 (time_since_update=2, <=2 → 保留)
        tracker.update([])
        assert tracker.track_count == 1

        # 丢失3帧 (time_since_update=3, >2 → 删除)
        tracker.update([])
        assert tracker.track_count == 0

    def test_track_id_consistency(self):
        """跟踪ID应保持一致"""
        tracker = SORTTracker(max_age=10, min_hits=1, iou_threshold=0.3)

        tracks1 = tracker.update([Detection(x=10, y=10, w=2, h=2)])
        id1 = tracks1[0].track_id

        tracks2 = tracker.update([Detection(x=11, y=10, w=2, h=2)])
        id2 = tracks2[0].track_id

        assert id1 == id2

    def test_multiple_tracks(self):
        """多目标跟踪"""
        tracker = SORTTracker(max_age=10, min_hits=1, iou_threshold=0.3)

        dets1 = [
            Detection(x=10, y=10, w=4, h=4),
            Detection(x=50, y=50, w=4, h=4),
        ]
        tracks1 = tracker.update(dets1)
        assert len(tracks1) == 2
        ids1 = {t.track_id for t in tracks1}
        assert len(ids1) == 2

        # 小距离移动，确保 IoU 关联成功
        dets2 = [
            Detection(x=11, y=10, w=4, h=4),
            Detection(x=51, y=50, w=4, h=4),
        ]
        tracks2 = tracker.update(dets2)
        assert len(tracks2) == 2
        ids2 = {t.track_id for t in tracks2}
        assert ids1 == ids2

    def test_new_target_appears(self):
        """新目标出现"""
        tracker = SORTTracker(max_age=10, min_hits=1, iou_threshold=0.3)

        tracks1 = tracker.update([Detection(x=10, y=10, w=2, h=2)])
        assert len(tracks1) == 1

        tracks2 = tracker.update([
            Detection(x=10, y=10, w=2, h=2),
            Detection(x=50, y=50, w=2, h=2),
        ])
        # 新目标 min_hits=1 所以会立即确认
        assert len(tracks2) == 2
        assert tracker.track_count == 2

    def test_get_tracks_confirmed_only(self):
        """get_tracks confirmed_only 选项"""
        tracker = SORTTracker(max_age=10, min_hits=3, iou_threshold=0.3)

        det = Detection(x=10, y=10, w=2, h=2)
        tracker.update([det])

        all_tracks = tracker.get_tracks(confirmed_only=False)
        confirmed_tracks = tracker.get_tracks(confirmed_only=True)

        assert len(all_tracks) == 1
        assert len(confirmed_tracks) == 0

    def test_occlusion_recovery(self):
        """遮挡后重新出现，ID 保持（在 max_age 内）"""
        tracker = SORTTracker(max_age=5, min_hits=1, iou_threshold=0.3)

        tracks = tracker.update([Detection(x=10, y=10, w=2, h=2)])
        track_id = tracks[0].track_id

        # 遮挡 3 帧 (还在 max_age=5 内)
        for _ in range(3):
            tracker.update([])

        # 目标重新出现在附近
        tracks = tracker.update([Detection(x=11, y=11, w=2, h=2)])
        assert len(tracks) >= 1
        recovered_ids = [t.track_id for t in tracks]
        assert track_id in recovered_ids

    def test_frame_count(self):
        """帧计数正确"""
        tracker = SORTTracker()
        assert tracker._frame_count == 0
        tracker.update([])
        assert tracker._frame_count == 1
        tracker.update([Detection(x=0, y=0, w=1, h=1)])
        assert tracker._frame_count == 2

    def test_detection_with_label(self):
        """带标签的检测"""
        det = Detection(x=10, y=20, w=4, h=6, label="car", confidence=0.95)
        assert det.label == "car"
        assert det.confidence == 0.95

    def test_detection_extra_field(self):
        """Detection 额外字段"""
        det = Detection(x=10, y=20, w=4, h=6, extra={"car_id": "w1"})
        assert det.extra["car_id"] == "w1"

    def test_max_age_config(self):
        """max_age 配置正确"""
        tracker = SORTTracker(max_age=10)
        assert tracker.max_age == 10

    def test_min_hits_config(self):
        """min_hits 配置正确"""
        tracker = SORTTracker(min_hits=5)
        assert tracker.min_hits == 5

    def test_iou_threshold_config(self):
        """iou_threshold 配置正确"""
        tracker = SORTTracker(iou_threshold=0.5)
        assert tracker.iou_threshold == 0.5
