import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import os
import sys

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("run_paper",ROOT/"paper/run_paper.py")
launcher=importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)

class GuardTest(unittest.TestCase):
    def config(self):
        return json.loads(launcher.CONFIG.read_text())

    def test_rejects_live_wallet_fee_and_extra_config(self):
        for k,v in [("dry_run",False),("dry_run_wallet",150),("fee",0.0),
                    ("add_config_files",["other.json"]),("trading_mode","futures"),
                    ("position_adjustment_enable",True)]:
            c=self.config(); c[k]=v
            with self.subTest(k=k), self.assertRaises(SystemExit):
                launcher.validate_config(c)

    def test_rejects_credentials_and_remote_controls(self):
        c=self.config(); c["exchange"]["key"]="dummy"
        with self.assertRaises(SystemExit): launcher.validate_config(c)
        for key in ("api_server", "telegram", "discord", "webhook", "external_message_consumer"):
            for enabled in (False, True):
                c=self.config(); c[key]={"enabled":enabled}
                with self.subTest(key=key,enabled=enabled), self.assertRaises(SystemExit):
                    launcher.validate_config(c)

    def test_baseline_config_admitted(self):
        launcher.validate_config(self.config())

    def test_environment_overrides_removed(self):
        with patch.dict(os.environ,{"FREQTRADE__DRY_RUN":"false","PYTHONPATH":"/bad","NORMAL":"ok"}):
            env=launcher.clean_env()
            self.assertNotIn("FREQTRADE__DRY_RUN",env)
            self.assertNotIn("PYTHONPATH",env)
            self.assertEqual(env["NORMAL"],"ok")

    def approved(self,runtime):
        report=runtime/"audit.md"; report.write_text("test-only audit fixture")
        hashes={"config_sha256":launcher.sha(launcher.CONFIG.read_bytes()),
                "strategy_sha256":launcher.sha(launcher.STRATEGY.read_bytes())}
        review={"decision":"PAPER_ONLY","engine_version":launcher.ENGINE,**hashes,
                "experiment_id":"test-v1","evidence":"audit.md",
                "evidence_sha256":launcher.sha(report.read_bytes())}
        (runtime/"paper_review.json").write_text(json.dumps(review))
        return hashes

    def test_missing_and_stale_review_never_starts(self):
        with tempfile.TemporaryDirectory() as d:
            runtime=Path(d)
            with self.assertRaises(SystemExit): launcher.review_for(runtime,{})
            hashes=self.approved(runtime)
            self.assertEqual(launcher.review_for(runtime,hashes),"test-v1")
            (runtime/"audit.md").write_text("changed")
            with self.assertRaises(SystemExit): launcher.review_for(runtime,hashes)
            self.approved(runtime)
            with self.assertRaises(SystemExit): launcher.review_for(runtime,{**hashes,"config_sha256":"stale"})

    def test_snapshot_rejects_changed_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"snapshot"
            launcher.snapshot(p,b"one"); launcher.snapshot(p,b"one")
            with self.assertRaises(SystemExit): launcher.snapshot(p,b"two")

    @unittest.skipUnless(sys.platform.startswith("linux"),"Linux advisory locking")
    def test_guard_launch_and_duplicate_lock(self):
        import fcntl
        with tempfile.TemporaryDirectory() as d:
            runtime=Path(d); self.approved(runtime)
            with patch.object(launcher,"version",return_value=launcher.ENGINE), \
                 patch.object(sys,"argv",["run_paper.py","start",d]), \
                 patch.object(launcher.subprocess,"run") as run:
                with (runtime/"paper.lock").open("a") as lock:
                    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    with self.assertRaises(SystemExit): launcher.main()
                    run.assert_not_called()
                launcher.main()
                self.assertEqual(run.call_count,2)
                cmd=run.call_args.args[0]
                self.assertIn("--dry-run",cmd)
                self.assertIn("sqlite:///"+str(runtime/"experiments/test-v1/trades.sqlite"),cmd)
                self.assertTrue(run.call_args.kwargs["pass_fds"])
                self.assertTrue((runtime/"experiments/test-v1/manifest.json").is_file())

if __name__=="__main__":
    unittest.main()
