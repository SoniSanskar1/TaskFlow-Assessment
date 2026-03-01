from app.domain.workflow import Status, can_transition, is_rollback_transition


def test_allowed_transitions():
    assert can_transition(Status.TODO, Status.IN_PROGRESS) is True
    assert can_transition(Status.IN_PROGRESS, Status.DONE) is True
    assert can_transition(Status.IN_PROGRESS, Status.TODO) is True
    assert can_transition(Status.DONE, Status.IN_PROGRESS) is True


def test_disallowed_transitions():
    assert can_transition(Status.TODO, Status.DONE) is False
    assert can_transition(Status.DONE, Status.TODO) is False
    assert can_transition(Status.TODO, Status.TODO) is False


def test_rollback_transition_detection():
    assert is_rollback_transition(Status.IN_PROGRESS, Status.TODO) is True
    assert is_rollback_transition(Status.DONE, Status.IN_PROGRESS) is True
    assert is_rollback_transition(Status.TODO, Status.IN_PROGRESS) is False
    assert is_rollback_transition(Status.IN_PROGRESS, Status.DONE) is False
