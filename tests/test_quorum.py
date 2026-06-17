import pytest

from minutes.quorum import cluster, judge


def eq(a, b):
    return a == b


def test_import():
    # the M0 gate: one trivial test green.
    assert judge([1], eq).agreement == 1.0


def test_unanimous():
    v = judge(["a", "a", "a"], eq)
    assert v.agreement == 1.0
    assert v.majority == ["a", "a", "a"]
    assert not v.contested


def test_majority_and_dissent():
    v = judge(["a", "a", "b"], eq)
    assert v.majority == ["a", "a"]
    assert pytest.approx(v.agreement) == 2 / 3
    assert v.contested
    dissent = [c for i, c in enumerate(v.clusters) if i != v.majority_index]
    assert dissent == [["b"]]


def test_tie_goes_to_first_seen():
    v = judge(["b", "a"], eq)
    assert v.majority == ["b"]
    assert v.majority_index == 0


def test_clusters_keep_input_order():
    assert cluster(["a", "b", "a", "b"], eq) == [["a", "a"], ["b", "b"]]


def test_equivalence_need_not_be_transitive():
    # near(x, y) when |x - y| <= 1: near(1,2) and near(2,3) but not near(1,3).
    # greedy single-pass keeps 3 with the {1,2} cluster's representative (1)? no —
    # rep is 1, near(1,3) is False, so 3 opens its own cluster.
    near = lambda x, y: abs(x - y) <= 1
    assert cluster([1, 2, 3], near) == [[1, 2], [3]]


def test_empty_is_rejected():
    with pytest.raises(ValueError):
        judge([], eq)
