"""Offline regression tests for the swarm-it launcher. Never use real accounts."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

SCRIPT = Path(__file__).resolve().parents[1] / "skills/swarm-it/scripts/swarm.py"
spec = importlib.util.spec_from_file_location("swarm_it", SCRIPT)
swarm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(swarm)


class SwarmTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.plan = self.root / "ctl/plan.json"
        self.plan.parent.mkdir()
        self.out = self.plan.parent / "run"
        self.exe = self.binary("cursor-agent")
        self.jobs = []
        for name in ("ui", "api"):
            work = self.root / name
            work.mkdir()
            self.jobs.append(dict(id=name, cwd=str(work), agent="cursor", model="sim", kind="functional",
                                  baseline="base-v4", acceptance=[dict(
                                      id="A1", given="empty db", when="submit twice",
                                      expect={"rows": 1}, evidence="query count after retry")],
                                  brief="check spaces & $(echo nope) 中文"))
        self.data = dict(approved={"cursor": str(self.exe)}, jobs=self.jobs, confirmed=True)

    def binary(self, name):
        path = self.root / (name + (".exe" if os.name == "nt" else ""))
        path.touch()
        path.chmod(0o700)
        return path

    def write(self):
        self.plan.write_text(json.dumps(self.data), encoding="utf-8")

    def test_missing_or_ambiguous_criteria_block_the_entire_batch(self):
        valid = self.jobs[0]["acceptance"][0]
        for bad in [[], [valid, valid], [dict(valid, expect={})],
                    [dict(valid, when="")], [dict(valid, evidence=" ")], [dict(valid, given=None)]]:
            self.jobs[1]["acceptance"] = bad
            self.write()
            with patch.object(swarm.subprocess, "Popen") as start, self.assertRaises(ValueError):
                swarm.run(self.plan)
            start.assert_not_called()
            self.assertFalse(self.out.exists())

    def report(self):
        job = self.jobs[0]
        return dict(task=job["id"], spec=swarm.fingerprint(job), baseline=job["baseline"],
                    delivery="release@def123 /tmp/output", scope="orders + tests",
                    environment="test database", issues=[], results=[
                        dict(id="A1", status="PASS", method="pytest test_retry", skipped=0,
                             actual={"rows": 1}, evidence="SQL count=1; 1 passed, exit 0")])

    def test_report_only_and_ui_remains_pending(self):
        job = self.jobs[0]
        self.write()
        launched = swarm.prepare(self.data, self.out)
        prompt = launched[0][1][-1]
        self.assertIn(swarm.fingerprint(job), prompt)
        self.assertIn("SWARM_REPORT", prompt)
        self.assertIn(job["acceptance"][0]["evidence"], prompt)
        self.out.mkdir()
        states = [dict(launched[0][0], status="exited", code=0)]
        swarm.save(self.out, states)
        log = self.out / "ui.log"
        log.write_text("worker progress\nSWARM_REPORT " + json.dumps(self.report()) + "\n")
        # A completed worktree can be offline. Reviewing the report must still work.
        Path(job["cwd"]).rmdir()
        with patch.object(swarm.subprocess, "Popen") as popen:
            result = swarm.check(self.plan, "ui")
            self.assertEqual(result["status"], "REPORT_READY")
            self.assertFalse(result["ui_review_required"])
            popen.assert_not_called()
        job["kind"] = "ui"
        self.write()
        with self.assertRaises(ValueError):
            swarm.check(self.plan, "ui")
        self.assertTrue(swarm.review(job, self.report())["ui_review_required"])

    def test_reject_stale_incomplete_and_contradictory_reports(self):
        job = self.jobs[0]
        report = self.report()
        row = report["results"][0]
        for changes in [dict(task="other"), dict(spec="old"), dict(baseline="old"),
                        dict(scope=""), dict(delivery=""), dict(environment=""),
                        dict(issues=["uses mock DB"]), dict(results=[]), dict(results=[row, row]),
                        dict(results=[dict(row, id="A2")])]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                swarm.review(job, dict(report, **changes))
        for changes in [dict(status="FAIL"), dict(status="BLOCKED"), dict(status="NOT_RUN"),
                        dict(skipped=1), dict(skipped=False), dict(evidence=""), dict(method=" "),
                        dict(actual={"rows": 2}), dict(actual={"rows": True}), dict(actual={})]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                swarm.review(job, dict(report, results=[dict(row, **changes)]))

    def test_no_report_from_live_or_failed_tasks_or_ambiguous_stdout(self):
        self.write()
        self.out.mkdir()
        original = self.root / "original.json"
        original.write_text(json.dumps(self.report()))
        task = dict(id="ui", spec=self.report()["spec"])
        for status, code in [("running", 0), ("exited", 1), ("launch_failed", None)]:
            swarm.save(self.out, [dict(task, status=status, code=code)])
            with self.assertRaises(ValueError):
                swarm.check(self.plan, "ui", original)
        swarm.save(self.out, [dict(task, status="exited", code=0)])
        log = self.out / "ui.log"
        for data in ["ok", "SWARM_REPORT {}\nSWARM_REPORT {}\n",
                     'SWARM_REPORT {"task":"old","task":"ui"}\n']:
            log.write_text(data)
            with self.assertRaises(ValueError):
                swarm.check(self.plan, "ui")
        self.assertEqual(swarm.check(self.plan, "ui", original)["report"], self.report())

    @unittest.skipIf(os.name == "nt", "uses a temporary POSIX executable")
    def test_isolated_process_dispatch_and_recovery(self):
        # A local fixture exercises actual argv, subprocess, log and file handling.
        self.data["jobs"] = [self.jobs[0]]
        self.write()
        expected = self.report()
        line = "SWARM_REPORT " + json.dumps(expected)
        self.exe.write_text(
            "#!/bin/sh\n"
            "test \"$1\" = --model && test \"$2\" = sim && test \"$3\" = --print || exit 2\n"
            f"case \"$4\" in *{expected['spec']}*) ;; *) exit 3 ;; esac\n"
            f"printf '%s\\n' '{line}'\n", encoding="utf-8")
        with patch.object(swarm, "INTERVAL", 0.02):
            self.assertEqual(swarm.run(self.plan), {"ui": 0})
        self.assertEqual(swarm.check(self.plan, "ui")["report"], expected)
        with self.assertRaises(FileExistsError):
            swarm.run(self.plan)

    def test_trailing_output_is_not_a_final_report(self):
        self.write()
        self.out.mkdir()
        task = dict(id="ui", spec=self.report()["spec"], status="exited", code=0)
        swarm.save(self.out, [task])
        log = self.out / "ui.log"
        line = "SWARM_REPORT " + json.dumps(self.report()) + "\n"
        log.write_text(line + "Final answer: blocked\n")
        with self.assertRaisesRegex(ValueError, "final"):
            swarm.check(self.plan, "ui")
        log.write_text(line + "\n")
        self.assertEqual(swarm.check(self.plan, "ui")["status"], "REPORT_READY")

    def test_invalid_exit_state_cannot_authorize_report(self):
        self.write()
        self.out.mkdir()
        original = self.root / "original.json"
        original.write_text(json.dumps(self.report()))
        for code in [False, 0.0, "0", None]:
            with self.subTest(code=code):
                task = dict(id="ui", spec=self.report()["spec"], status="exited", code=code)
                swarm.save(self.out, [task])
                with self.assertRaises(ValueError):
                    swarm.check(self.plan, "ui", original)

    def test_interruption_mid_launch_keeps_recovery_information(self):
        self.write()
        with patch.object(swarm.subprocess, "Popen", side_effect=[Mock(pid=17), KeyboardInterrupt]):
            with self.assertRaises(KeyboardInterrupt):
                swarm.run(self.plan)
        first, other = json.loads((self.out / "state.json").read_text())["jobs"]
        self.assertEqual((first["status"], first["pid"]), ("running", 17))
        self.assertEqual(other["status"], "launching")
        with self.assertRaises(FileExistsError):
            swarm.run(self.plan)

    def test_documented_job_matches_dispatcher(self):
        guide = (SCRIPT.parents[1] / "references/dispatch.md").read_text(encoding="utf-8")
        fence = chr(96) * 3
        plan = json.loads(guide.split(fence + "json\n")[1].split(fence)[0])
        plan["approved"]["cursor"] = str(self.exe)
        plan["jobs"][0]["cwd"] = self.jobs[0]["cwd"]
        prompt = swarm.prepare(plan, self.out)[0][1][-1]
        for item in plan["jobs"][0]["acceptance"]:
            self.assertIn(item["when"], prompt)
            self.assertIn(item["evidence"], prompt)

    def test_scan_does_not_launch_candidates(self):
        with patch.object(swarm.subprocess, "Popen") as popen, \
                patch.object(swarm.shutil, "which", return_value=str(self.exe)):
            result = swarm.scan()
            self.assertIn(str(self.exe), [p["path"] for p in result["candidates"]])
            popen.assert_not_called()

    def test_confirmed_pool_and_atomic_preflight(self):
        with patch.object(swarm.subprocess, "Popen") as start:
            for value in (False, None, 1, "true"):
                self.data["confirmed"] = value
                self.write()
                with self.assertRaises(ValueError):
                    swarm.run(self.plan)
            self.data["confirmed"] = True
            self.jobs[1]["agent"] = "devin"
            self.write()
            with self.assertRaisesRegex(ValueError, "unapproved"):
                swarm.run(self.plan)
            start.assert_not_called()
            self.assertFalse(self.out.exists())

    def test_path_scope_duplicate_and_invalid_inputs(self):
        for field, value in [("id", "../escape"), ("id", "UI"), ("model", "--other"),
                             ("brief", " "), ("brief", "bad\0"), ("cwd", str(self.root)),
                             ("cwd", self.jobs[0]["cwd"]), ("cwd", str(self.plan.parent))]:
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                jobs = [self.jobs[0], dict(self.jobs[1], **{field: value})]
                swarm.prepare(dict(self.data, jobs=jobs), self.out)
        self.data["approved"]["cursor"] = str(self.binary("devin"))
        with self.assertRaisesRegex(ValueError, "mismatch"):
            swarm.prepare(self.data, self.out)

    def test_ui_requires_sample_before_any_launch(self):
        job = self.jobs[1]
        job["kind"] = "ui"
        sample = self.root / "design v1.html"
        with patch.object(swarm.subprocess, "Popen") as start:
            for path in ("", str(sample), str(self.root)):
                job["sample"] = path
                with self.assertRaisesRegex(ValueError, "UI sample"):
                    swarm.prepare(self.data, self.out)
            sample.touch()
            job["sample"] = str(sample)
            self.write()
            with self.assertRaisesRegex(ValueError, "UI sample"):
                swarm.run(self.plan)
            start.assert_not_called()
            self.assertFalse(self.out.exists())
        sample.write_text("<button>Retry</button>", encoding="utf-8")
        batch = swarm.prepare(self.data, self.out)
        self.assertIn(str(sample), batch[1][1][-1])
        self.assertNotIn(str(sample), batch[0][1][-1])

    def test_ambiguous_alias_is_not_assumed_to_be_cursor(self):
        with tempfile.TemporaryDirectory(prefix="grok-") as folder:
            alias = Path(folder) / ("agent.exe" if os.name == "nt" else "agent")
            alias.touch()
            alias.chmod(0o700)
            self.data["approved"]["cursor"] = str(alias)
            with self.assertRaisesRegex(ValueError, "ambiguous"):
                swarm.prepare(self.data, self.out)

    def test_cli_selection_and_default_model(self):
        for agent, exe, options in [
            ("opencode", "opencode-cli", ["run", "--model", "sim"]),
            ("devin", "devin", ["--model", "sim", "--permission-mode", "accept-edits", "-p"]),
            ("codex", "codex", ["exec", "--model", "sim", "--sandbox", "workspace-write"]),
            ("qoder", "qoderclicn", ["--model", "sim", "--permission-mode", "default", "-p"]),
            ("zcode", "zcode", ["--mode", "guarded", "--prompt"]),
        ]:
            with self.subTest(agent=agent):
                entry = dict(self.jobs[0], agent=agent)
                data = dict(self.data, approved={agent: str(self.binary(exe))}, jobs=[entry])
                if agent == "zcode":
                    with self.assertRaises(ValueError):
                        swarm.prepare(data, self.out)
                    entry["model"] = "@default"
                argv = swarm.prepare(data, self.out)[0][1]
                self.assertEqual(argv[1:-1], options)
                self.assertTrue(argv[-1].endswith(entry["brief"]))

    def test_poll_only_running_workers_and_never_replay(self):
        self.write()
        first, second = Mock(pid=10), Mock(pid=20)
        first.poll.side_effect = [None, 0]
        second.poll.side_effect = [3]
        events = []

        def tick(delay):
            self.assertEqual(delay, 300)
            states = json.loads((self.out / "state.json").read_text())["jobs"]
            events.append([s["status"] for s in states])

        with patch.object(swarm.subprocess, "Popen", side_effect=[first, second]) as launch, \
                patch.object(swarm.time, "sleep", side_effect=tick):
            self.assertEqual(swarm.run(self.plan), {"ui": 0, "api": 3})
            with self.assertRaises(FileExistsError):
                swarm.run(self.plan)
            self.assertEqual(launch.call_count, 2)
            for call in launch.call_args_list:
                self.assertFalse(call.kwargs["shell"])
                self.assertIs(call.kwargs["stdin"], swarm.subprocess.DEVNULL)
            self.assertEqual(events, [["running", "running"], ["running", "exited"]])
            self.assertEqual([m[0] for m in first.method_calls], ["poll", "poll"])
            self.assertEqual([m[0] for m in second.method_calls], ["poll"])

    def test_launch_error_does_not_drop_another_worker(self):
        self.write()
        worker = Mock(pid=11)
        worker.poll.return_value = 0
        with patch.object(swarm.subprocess, "Popen", side_effect=[worker, OSError(13, "denied")]), \
                patch.object(swarm.time, "sleep") as sleep:
            self.assertEqual(swarm.run(self.plan), {"ui": 0, "api": "launch_failed"})
            sleep.assert_called_once_with(300)


if __name__ == "__main__":
    unittest.main()
