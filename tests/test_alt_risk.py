from ma_pmo.benchmark import alt_risk as R


def test_roc_auc():
    assert R.roc_auc([1, 0, 1, 0], [0.9, 0.1, 0.8, 0.2]) == 1.0
    assert R.roc_auc([1, 0, 1, 0], [0.5] * 4) == 0.5
    assert R.roc_auc([0, 0], [0.1, 0.2]) is None


def test_a_moved_deadline_changes_only_days_left():
    f = {"days_left": 14.0, "started": 1.0, "age_days": 30.0}
    assert R._moved(f, 7) == {"days_left": 21.0, "started": 1.0, "age_days": 30.0}
    assert f["days_left"] == 14.0
    assert all(R.K + d <= max(R.OFFSETS) for d in R.MOVES)  # inside the fitted range
