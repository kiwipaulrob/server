"""Skip classification: what counts as a skip versus a play, a bounce or a partial hear."""

from __future__ import annotations

from typing import cast
from unittest.mock import MagicMock

import pytest
from music_assistant_models.enums import MediaType, PlaybackState

from music_assistant.controllers.player_queues.helpers import CompareState
from music_assistant.controllers.player_queues.playback_tracker import PlaybackTrackerMixin


@pytest.fixture(name="tracker")
def tracker_fixture() -> PlaybackTrackerMixin:
    """Return a tracker with no mass wired up: classification needs none."""
    tracker = PlaybackTrackerMixin.__new__(PlaybackTrackerMixin)
    tracker._queue_data = {}
    return tracker


def _judge(
    tracker: PlaybackTrackerMixin,
    *,
    seconds: int,
    media_type: MediaType = MediaType.TRACK,
    current: bool = False,
) -> tuple[float, bool, bool, int, bool]:
    queue_data = MagicMock()
    queue_data.served_item_ids = {"qi1": 1}
    queue_data.started_session_id = 1
    queue_data.halted_by_command = False
    item = MagicMock()
    item.streamdetails.duration = 200
    item.duration = 200
    item.media_type = media_type
    # _apply_probed_duration is a no-op for classification here
    tracker._apply_probed_duration = MagicMock(return_value=None)  # type: ignore[method-assign]
    prev = cast(CompareState, {"state": PlaybackState.PLAYING})
    new = cast(CompareState, {"state": PlaybackState.PLAYING})
    return tracker._judge_play(queue_data, item, current, seconds, prev, new, True)


def test_abandoned_before_halfway_is_a_skip(tracker: PlaybackTrackerMixin) -> None:
    """Heard in earnest, then left early: a skip, not a play."""
    _, _, fully_played, _, skipped = _judge(tracker, seconds=30)
    assert skipped is True
    assert fully_played is False


def test_bounce_under_the_floor_is_not_a_skip(tracker: PlaybackTrackerMixin) -> None:
    """A sub-5-second departure is a player artefact, never a skip."""
    _, record_play, _, _, skipped = _judge(tracker, seconds=2)
    assert skipped is False
    assert record_play is False


def test_heard_past_halfway_is_neither_play_nor_skip(tracker: PlaybackTrackerMixin) -> None:
    """Mostly heard but not finished: no play credit, and no skip either."""
    _, _, fully_played, _, skipped = _judge(tracker, seconds=150)
    assert fully_played is False
    assert skipped is False


def test_completion_is_a_play_not_a_skip(tracker: PlaybackTrackerMixin) -> None:
    """Ninety percent heard counts as played, never as skipped."""
    _, _, fully_played, _, skipped = _judge(tracker, seconds=190)
    assert fully_played is True
    assert skipped is False


def test_spoken_word_and_radio_never_skip(tracker: PlaybackTrackerMixin) -> None:
    """Podcasts, audiobooks and radio have no skip semantics."""
    for media_type in (MediaType.PODCAST_EPISODE, MediaType.AUDIOBOOK, MediaType.RADIO):
        _, _, _, _, skipped = _judge(tracker, seconds=30, media_type=media_type)
        assert skipped is False


def test_still_current_item_is_not_a_skip(tracker: PlaybackTrackerMixin) -> None:
    """A mid-play progress report on the current item never counts as a skip."""
    _, _, _, _, skipped = _judge(tracker, seconds=30, current=True)
    assert skipped is False
