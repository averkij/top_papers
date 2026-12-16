import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from scripts.check_schedule import check_schedule, latest_slot


class ScheduleTest(unittest.TestCase):
    def test_one_week_of_checks(self):
        monday = datetime(2026, 12, 14, tzinfo=timezone.utc)
        for day in range(7):
            midnight = monday + timedelta(days=day)
            hours = [1, 7, 13, 19] if day < 5 else [7, 19]
            expected = [midnight.replace(hour=h, minute=37) for h in hours]
            slots = []
            for minute in range(17, 24 * 60, 20):
                now = midnight + timedelta(minutes=minute)
                slot = latest_slot(now)
                if slot and slot not in slots:
                    self.assertEqual(slot, now)
                    slots.append(slot)
            self.assertEqual(slots, expected)

    @patch("scripts.check_schedule.subprocess.run")
    @patch("scripts.check_schedule.gh_json")
    def test_missed_and_failed_runs_trigger_only_one_catchup(self, gh, dispatch):
        gh.side_effect = [[{"status": "completed"}], {"time_utc": "2026-12-14 16:23"}]
        check_schedule(datetime(2026, 12, 15, 9, 31, tzinfo=timezone.utc))
        dispatch.assert_called_once_with(
            ["gh", "workflow", "run", "make_page.yml", "--ref", "main"], check=True
        )

    @patch("scripts.check_schedule.subprocess.run")
    @patch("scripts.check_schedule.gh_json")
    @patch("scripts.check_schedule.live_timestamp")
    def test_already_refreshed_including_manual_runs(self, live, gh, dispatch):
        for stamp in ("2026-12-15 07:37", "2026-12-15 09:34"):
            live.return_value = stamp
            gh.side_effect = [[], {"time_utc": stamp}]
            check_schedule(datetime(2026, 12, 15, 12, 57, tzinfo=timezone.utc))
        dispatch.assert_not_called()

    @patch("scripts.check_schedule.subprocess.run")
    @patch("scripts.check_schedule.gh_json")
    @patch("scripts.check_schedule.live_timestamp")
    def test_unpublished_review_retries_only_pages(self, live, gh, dispatch):
        for stale in (None, "2026-12-15 09:34"):
            live.return_value = stale
            gh.side_effect = [[], {"time_utc": "2026-12-16 04:36"}, []]
            check_schedule(datetime(2026, 12, 16, 5, tzinfo=timezone.utc))
            dispatch.assert_called_once_with(
                ["gh", "workflow", "run", "publish_pages.yml", "--ref", "main"], check=True
            )
            dispatch.reset_mock()

    @patch("scripts.check_schedule.subprocess.run")
    @patch("scripts.check_schedule.gh_json")
    @patch("scripts.check_schedule.live_timestamp", return_value="2026-12-15 09:34")
    def test_pending_publication_is_not_dispatched_again(self, live, gh, dispatch):
        gh.side_effect = [[], {"time_utc": "2026-12-16 04:36"}, [{"status": "queued"}]]
        check_schedule(datetime(2026, 12, 16, 5, tzinfo=timezone.utc))
        dispatch.assert_not_called()

    @patch("scripts.check_schedule.subprocess.run")
    @patch("scripts.check_schedule.gh_json")
    def test_skip_busy_generator(self, gh, dispatch):
        for status in ("queued", "in_progress", "pending"):
            gh.return_value = [{"status": "completed"}, {"status": status}]
            check_schedule(datetime(2026, 12, 15, 7, 37, tzinfo=timezone.utc))
        dispatch.assert_not_called()

    @patch("scripts.check_schedule.gh_json")
    def test_no_replay_after_midnight(self, gh):
        check_schedule(datetime(2027, 1, 1, 1, 36, tzinfo=timezone.utc))
        gh.assert_not_called()
