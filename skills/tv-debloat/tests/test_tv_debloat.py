#!/usr/bin/env python3
"""Unit and integration tests for tv_debloat.py using a realistic MockAdbTransport."""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest

SKILL_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

import tv_debloat as td  # noqa: E402
import tv_intel  # noqa: E402


class MockAdbTransport(td.AdbTransport):
    """Stateful in-memory Android TV simulator for deterministic end-to-end tests."""

    def __init__(self, target: str = "192.168.1.50:5555", fail_app_when_disabled: str = ""):
        super().__init__(target)
        self.fail_app_when_disabled = fail_app_when_disabled
        self.installed = [
            "android",
            "com.android.systemui",
            "com.android.location.fused",
            "com.google.android.gms",
            "com.google.android.apps.tv.launcherx",
            "com.google.android.tvrecommendations",
            "com.tcl.suspension",
            "com.tcl.ttvs",
            "com.tcl.bi",
            "com.tcl.guard",
            "com.xiaomi.mitv.analytics",
            "com.xiaomi.mitv.payment",
            "com.sambatv.acr",
            "com.netflix.ninja",
            "com.google.android.youtube.tv",
            "com.unknown.oem.secretinput",
            "com.unknown.oem.adtracker.daemon",
        ]
        self.disabled = {"com.tcl.guard"}  # pre-existing disabled package
        self.active_home = "com.google.android.apps.tv.launcherx"
        self.appops: dict[str, dict[str, str]] = {}
        self.standby_buckets: dict[str, str] = {}
        self.aot_compiled: dict[str, str] = {}
        self.settings = {
            "global": {
                "window_animation_scale": "1.0",
                "transition_animation_scale": "1.0",
                "animator_duration_scale": "1.0",
                "send_action_app_error": "1",
            },
            "secure": {
                "limit_ad_tracking": "0",
            },
            "system": {
                "screen_off_timeout": "600000",
            },
        }
        self.props = {
            "ro.product.manufacturer": "TCL",
            "ro.product.model": "55C735",
            "ro.build.version.release": "11",
            "ro.build.version.sdk": "30",
        }
        self.commands_run: list[str] = []

    def connect(self) -> td.CommandResult:
        return td.CommandResult(0, f"connected to {self.target}\n", "")

    def pair(self, pair_target: str, code: str) -> td.CommandResult:
        return td.CommandResult(0, f"Successfully paired to {pair_target} [guid=adb-test]\n", "")

    def tcpip(self, port: int = 5555) -> td.CommandResult:
        return td.CommandResult(0, f"restarting in TCP mode port: {port}\n", "")

    def shell(self, cmd: str, timeout=None) -> td.CommandResult:
        self._assert_safe(cmd)
        self.commands_run.append(cmd)

        if cmd == "echo ok":
            return td.CommandResult(0, "ok\n", "")
        if cmd == "pm list packages":
            out = "\n".join(f"package:{p}" for p in self.installed)
            return td.CommandResult(0, out + "\n", "")
        if cmd == "dumpsys activity activities":
            return td.CommandResult(0, f"  mFocusedApp=ActivityRecord{{abc u0 {self.active_home}/.MainActivity}}\n", "")
        if "query-activities" in cmd and "HOME" in cmd:
            return td.CommandResult(
                0,
                f"packageName={self.active_home}\npackageName=me.efesser.flauncher\n",
                "",
            )
        if cmd.startswith("input keyevent "):
            return td.CommandResult(0, "", "")
        if cmd == "pm list packages -f":
            out = "\n".join(f"package:/system/app/{p}.apk={p}" for p in self.installed)
            return td.CommandResult(0, out + "\n", "")
        if cmd == "pm list packages -d":
            out = "\n".join(f"package:{p}" for p in sorted(self.disabled))
            return td.CommandResult(0, out + "\n", "")
        if cmd.startswith("pm disable-user --user 0 "):
            pkg = cmd.split()[-1]
            self.disabled.add(pkg)
            return td.CommandResult(0, f"Package {pkg} new state: disabled-user\n", "")
        if cmd.startswith("pm enable "):
            pkg = cmd.split()[-1]
            self.disabled.discard(pkg)
            return td.CommandResult(0, f"Package {pkg} new state: enabled\n", "")
        if cmd.startswith("dumpsys package "):
            pkg = cmd.split()[-1]
            if pkg == "com.unknown.oem.secretinput":
                return td.CommandResult(
                    0,
                    "requested permissions:\n  android.permission.BIND_TV_INPUT\n  android.media.tv.TvInputService\n",
                    "",
                )
            if pkg == "com.unknown.oem.adtracker.daemon":
                return td.CommandResult(
                    0,
                    "requested permissions:\n  android.permission.RECEIVE_BOOT_COMPLETED\n  android.permission.INTERNET\n",
                    "",
                )
            return td.CommandResult(0, f"Package [{pkg}]\n", "")
        if cmd.startswith("cmd appops get "):
            pkg = cmd.split()[-1]
            ops = self.appops.get(pkg, {"RUN_IN_BACKGROUND": "allow", "RUN_ANY_IN_BACKGROUND": "allow"})
            return td.CommandResult(0, "\n".join(f"{k}: {v}" for k, v in ops.items()) + "\n", "")
        if cmd.startswith("cmd appops set "):
            _, _, _, pkg, op, mode = cmd.split()
            self.appops.setdefault(pkg, {})[op] = mode
            return td.CommandResult(0, "", "")
        if cmd.startswith("am get-standby-bucket "):
            pkg = cmd.split()[-1]
            return td.CommandResult(0, self.standby_buckets.get(pkg, "active") + "\n", "")
        if cmd.startswith("am set-standby-bucket "):
            _, _, pkg, bucket = cmd.split()
            self.standby_buckets[pkg] = bucket
            return td.CommandResult(0, "", "")
        if cmd.startswith("cmd package compile --reset "):
            pkg = cmd.split()[-1]
            self.aot_compiled.pop(pkg, None)
            return td.CommandResult(0, "Success\n", "")
        if cmd.startswith("cmd package compile -m "):
            parts = cmd.split()
            mode, pkg = parts[4], parts[-1]
            self.aot_compiled[pkg] = mode
            return td.CommandResult(0, "Success\n", "")
        if cmd.startswith("getprop "):
            key = cmd.split(" ", 1)[1].strip()
            return td.CommandResult(0, self.props.get(key, "") + "\n", "")
        if cmd == "getprop":
            return td.CommandResult(0, "\n".join(f"[{k}]: [{v}]" for k, v in self.props.items()) + "\n", "")
        if cmd.startswith("settings list "):
            ns = cmd.split()[-1]
            tbl = self.settings.get(ns, {})
            return td.CommandResult(0, "\n".join(f"{k}={v}" for k, v in tbl.items()) + "\n", "")
        if cmd.startswith("settings get "):
            _, _, ns, key = cmd.split()
            return td.CommandResult(0, self.settings.get(ns, {}).get(key, "null") + "\n", "")
        if cmd.startswith("settings put "):
            parts = cmd.split(" ", 4)
            ns, key, val = parts[2], parts[3], parts[4].strip("'\"")
            self.settings.setdefault(ns, {})[key] = val
            return td.CommandResult(0, "", "")
        if cmd.startswith("settings delete "):
            _, _, ns, key = cmd.split()
            self.settings.get(ns, {}).pop(key, None)
            return td.CommandResult(0, "Deleted 1 rows\n", "")
        if "resolve-activity" in cmd and "HOME" in cmd:
            return td.CommandResult(0, f"priority=0\n{self.active_home}/.MainActivity\n", "")
        if cmd.startswith("cmd package set-home-activity "):
            self.active_home = cmd.split()[-1]
            return td.CommandResult(0, "Success\n", "")
        if cmd.startswith("cmd package resolve-activity --brief "):
            pkg = cmd.split()[-1]
            return td.CommandResult(0, f"{pkg}/.MainActivity\n", "")
        if cmd.startswith("am start -W -n "):
            act = cmd.split()[-1]
            pkg = act.split("/")[0]
            if self.fail_app_when_disabled and self.fail_app_when_disabled in self.disabled and pkg == "com.netflix.ninja":
                return td.CommandResult(1, "Error: Activity crashed\n", "SecurityException")
            ms = 180 if len(self.disabled) > 2 else 1150
            return td.CommandResult(0, f"Status: ok\nTotalTime: {ms}\nWaitTime: {ms + 20}\n", "")
        if cmd == "dumpsys meminfo":
            used = 620000 if len(self.disabled) > 2 else 1480000
            free = 1400000 if len(self.disabled) > 2 else 540000
            return td.CommandResult(
                0,
                f"Total PSS by process:\n"
                f"    48,000K: com.unknown.oem.adtracker.daemon (pid 2201)\n"
                f"    32,000K: com.sambatv.acr (pid 2202)\n"
                f"    18,000K: com.tcl.bi (pid 2203)\n\n"
                f"Total RAM: 2,048,000K\nFree RAM: {free:,}K\nUsed RAM: {used:,}K\n",
                "",
            )
        if cmd == "ps -A":
            count = 42 if len(self.disabled) > 2 else 98
            rows = ["USER PID PPID NAME"] + [f"u0_a{i} {1000+i} 1 proc{i}" for i in range(count)]
            return td.CommandResult(0, "\n".join(rows) + "\n", "")
        if cmd.startswith("dumpsys gfxinfo "):
            p95 = 7.4 if len(self.disabled) > 2 else 41.2
            jank = 1.2 if len(self.disabled) > 2 else 28.5
            return td.CommandResult(0, f"Janky frames: 5 ({jank}%)\n95th percentile: {p95}ms\n", "")
        if cmd in ("dumpsys connectivity", "dumpsys usb", "pm trim-caches 999G", "sync"):
            return td.CommandResult(0, "Transports: WIFI\nhost_connected=false\n", "")
        return td.CommandResult(0, "", "")


class TvDebloatTests(unittest.TestCase):
    def setUp(self):
        self.db = td.load_json_ref("package-database.json")

    def test_detect_adb_vs_settings_only(self):
        mock = MockAdbTransport()
        res_android = td.detect_tv("TCL", "55C735", "Google TV", host="192.168.1.50", transport=mock)
        self.assertTrue(res_android["adb_supported"])
        self.assertTrue(res_android["adb_probe"]["connected"])
        self.assertEqual(res_android["adb_probe"]["sdk_int"], 30)

        for brand, os_name in [("Samsung", "Tizen"), ("LG", "webOS"), ("Roku", "Roku OS"), ("Apple", "tvOS")]:
            res = td.detect_tv(brand, "ModelX", os_name)
            self.assertFalse(res["adb_supported"])
            self.assertTrue(res["settings_only"])
            self.assertTrue(res["network_layer_supported"])
            self.assertTrue(len(res["honest_limits"]) > 20)

    def test_untouchable_and_forbidden_commands(self):
        for pkg in (
            "android",
            "com.android.location.fused",
            "com.tcl.suspension",
            "com.tcl.ttvs",
            "com.tcl.providers.config",
            "com.google.android.widevine.drm",
            "com.vendor.hdmicec.service",
            "com.google.android.inputmethod.latin",
            "com.bad;rm -rf /",
        ):
            untouch, _ = td.is_untouchable(pkg, self.db, active_home="com.google.android.apps.tv.launcherx")
            self.assertTrue(untouch, f"{pkg} must be untouchable")

        # Active home launcher is untouchable until replacement is verified
        untouch, _ = td.is_untouchable(
            "com.google.android.apps.tv.launcherx",
            self.db,
            active_home="com.google.android.apps.tv.launcherx",
            replacement_home_verified=False,
        )
        self.assertTrue(untouch)

        mock = MockAdbTransport()
        with self.assertRaises(RuntimeError):
            mock.shell("pm uninstall --user 0 com.tcl.bi")

    def test_approval_gate_and_exact_apply_undo_roundtrip(self):
        mock = MockAdbTransport()
        plan = td.build_plan(
            mock,
            self.db,
            keep_apps=["com.netflix.ninja", "com.google.android.youtube.tv"],
            launcher_choice="flauncher",
            animation_profile="animation_fast",
        )
        # Ensure untouchable TCL traps are NOT in packages_to_disable
        planned_pkgs = {p["package"] for p in plan["packages_to_disable"]}
        self.assertIn("com.tcl.bi", planned_pkgs)
        self.assertIn("com.sambatv.acr", planned_pkgs)
        self.assertNotIn("com.tcl.suspension", planned_pkgs)
        self.assertNotIn("com.tcl.ttvs", planned_pkgs)
        self.assertNotIn("com.netflix.ninja", planned_pkgs)

        with tempfile.TemporaryDirectory() as tmp:
            run_dir = pathlib.Path(tmp) / "run1"
            # Refuses without --approve
            with self.assertRaises(PermissionError):
                td.apply_plan(mock, plan, self.db, run_dir, approved=False, sync_wait_sec=0)

            before = td.measure_tv(mock, ["com.netflix.ninja"])
            apply_res = td.apply_plan(mock, plan, self.db, run_dir, approved=True, batch_size=2, sync_wait_sec=0)
            after = td.measure_tv(mock, ["com.netflix.ninja"])

            self.assertGreater(len(apply_res["disabled_packages"]), 0)
            self.assertEqual(len(apply_res["rolled_back_batches"]), 0)
            self.assertTrue((run_dir / "snapshot" / "undo.sh").exists())
            self.assertLess(after["ram_used_mb"], before["ram_used_mb"] * 0.5)
            self.assertLess(after["avg_app_launch_ms"], before["avg_app_launch_ms"] / 5.0)

            # Now run one-command undo and prove 100% exact snapshot parity!
            undo_res = td.undo_snapshot(mock, run_dir / "snapshot", sync_wait_sec=0)
            self.assertTrue(undo_res["verification"]["exact_match"], undo_res)
            self.assertEqual(mock.disabled, {"com.tcl.guard"})
            self.assertEqual(mock.settings["global"]["window_animation_scale"], "1.0")
            self.assertNotIn("upload_log_pref", mock.settings["global"])

            # Generate proof report
            tv_info = td.detect_tv("TCL", "55C735", "Google TV", host="192.168.1.50", transport=mock)
            report = td.build_proof_report(tv_info, before, after, apply_res, undo_res, duration_minutes=8.5)
            self.assertIn("PASS — 100% exact snapshot match", report)
            self.assertIn("Before / After Metrics", report)

    def test_automatic_batch_rollback_and_binary_search_bisection(self):
        # Simulate Netflix failing ONLY when com.xiaomi.mitv.payment is disabled in a batch of 4
        mock = MockAdbTransport(fail_app_when_disabled="com.xiaomi.mitv.payment")
        plan = td.build_plan(
            mock,
            self.db,
            keep_apps=["com.netflix.ninja"],
            animation_profile="animation_snappy",
        )
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = pathlib.Path(tmp) / "run_rb"
            res = td.apply_plan(
                mock,
                plan,
                self.db,
                run_dir,
                approved=True,
                batch_size=4,
                sync_wait_sec=0,
                bisect_on_failure=True,
            )
            self.assertEqual(len(res["rolled_back_batches"]), 1)
            # Bisection must isolate ONLY com.xiaomi.mitv.payment and keep the other bloat disabled!
            quarantined = [q["package"] for q in res["auto_quarantined_packages"]]
            self.assertEqual(quarantined, ["com.xiaomi.mitv.payment"])
            self.assertNotIn("com.xiaomi.mitv.payment", mock.disabled)
            self.assertIn("com.sambatv.acr", mock.disabled)
            self.assertIn("com.tcl.bi", mock.disabled)
            self.assertIn("com.unknown.oem.adtracker.daemon", mock.disabled)

    def test_deep_manifest_intel_turbo_runtime_and_exact_undo(self):
        mock = MockAdbTransport()
        plan = td.build_plan(
            mock,
            self.db,
            keep_apps=["com.netflix.ninja"],
            launcher_choice="flauncher",
            animation_profile="animation_snappy",
            deep_inspect=True,
            turbo_runtime=True,
        )
        # Static manifest auto-locked the unknown TV input package!
        self.assertIn("com.unknown.oem.secretinput", plan["auto_locked_by_manifest"])
        planned_pkgs = [p["package"] for p in plan["packages_to_disable"]]
        self.assertNotIn("com.unknown.oem.secretinput", planned_pkgs)
        # Unknown heavy background ad daemon was auto-detected and ranked #1 by live RAM (46.9 MB)!
        self.assertEqual(planned_pkgs[0], "com.unknown.oem.adtracker.daemon")
        self.assertGreater(plan["estimated_ram_reclaim_mb"], 80.0)

        with tempfile.TemporaryDirectory() as tmp:
            run_dir = pathlib.Path(tmp) / "run_turbo"
            res = td.apply_plan(mock, plan, self.db, run_dir, approved=True, batch_size=5, sync_wait_sec=0)
            # Runtime turbo applied
            self.assertEqual(mock.appops["com.netflix.ninja"]["RUN_IN_BACKGROUND"], "ignore")
            self.assertEqual(mock.standby_buckets["com.netflix.ninja"], "restricted")
            self.assertEqual(mock.aot_compiled["com.netflix.ninja"], "speed-profile")
            self.assertEqual(mock.aot_compiled["me.efesser.flauncher"], "speed")
            self.assertEqual(mock.settings["global"]["cached_apps_freezer"], "enabled")
            self.assertEqual(mock.settings["global"]["activity_manager_constants"], "max_cached_processes=4")
            self.assertEqual(len(res["aot_compiled_apps"]), 2)

            # Exact undo restores appops, standby-bucket, AOT profiles, settings, and packages!
            undo_res = td.undo_snapshot(mock, run_dir / "snapshot", sync_wait_sec=0)
            self.assertTrue(undo_res["verification"]["exact_match"], undo_res)
            self.assertEqual(mock.appops["com.netflix.ninja"]["RUN_IN_BACKGROUND"], "allow")
            self.assertEqual(mock.standby_buckets["com.netflix.ninja"], "active")
            self.assertEqual(mock.aot_compiled, {})
            self.assertNotIn("cached_apps_freezer", mock.settings["global"])
            self.assertNotIn("activity_manager_constants", mock.settings["global"])

    def test_lan_discovery_and_router_dnat(self):
        fake_arp = (
            "livingroom-tv.lan (192.168.1.50) at 38:1f:8d:aa:bb:cc on en0 ifscope [ethernet]\n"
            "? (192.168.1.60) at 64:1c:b0:11:22:33 on en0 ifscope [ethernet]\n"
            "? (192.168.1.99) at aa:bb:cc:dd:ee:ff on en0 ifscope [ethernet]\n"
        )
        found = tv_intel.discover_tvs(arp_output=fake_arp, probe_ports=False)
        self.assertEqual(len(found), 2)
        vendors = {c["ip"]: c["vendor_guess"] for c in found}
        self.assertEqual(vendors["192.168.1.50"], "TCL")
        self.assertEqual(vendors["192.168.1.60"], "Samsung")

        with tempfile.TemporaryDirectory() as tmp:
            cfg = td.generate_dns_config(
                "tizen",
                "adguard",
                pathlib.Path(tmp),
                router="all",
                tv_ip="192.168.1.60",
                dns_ip="192.168.1.2",
            )
            self.assertEqual(len(cfg["router_dnat_files"]), 3)
            openwrt = (pathlib.Path(tmp) / "router-openwrt-dnat.sh").read_text()
            self.assertIn("192.168.1.60", openwrt)
            self.assertIn("853", openwrt)

    def test_brand_setup_guides_connect_launcher_and_verify_reboot(self):
        # 1. Setup guide embedded in detect & formatted per brand/OS
        det_tcl = td.detect_tv("TCL", "55C735", "Google TV")
        self.assertIn("setup_instructions", det_tcl)
        self.assertEqual(det_tcl["setup_instructions"]["matched_brand_profile"], "TCL (Google TV / Android TV)")
        md_tcl = td.format_setup_guide_markdown(det_tcl["setup_instructions"])
        self.assertIn("Android TV OS build", md_tcl)
        self.assertIn("com.tcl.suspension", md_tcl)

        guide_fire = td.get_setup_guide("Amazon", "Fire TV Stick 4K Max", "Fire TV")
        self.assertTrue(guide_fire["adb_supported"])
        self.assertTrue(any("My Fire TV" in s for s in guide_fire["steps"]))

        guide_samsung = td.get_setup_guide("Samsung", "S90C", "Tizen")
        self.assertFalse(guide_samsung["adb_supported"])
        self.assertTrue(any("Viewing Information Services" in s for s in guide_samsung["steps"]))

        # 2. Wireless debugging pairing + tcpip 5555
        mock = MockAdbTransport(target="192.168.1.50:37891")
        conn_res = td.connect_tv("192.168.1.50", port=37891, pair_port=41234, pair_code="123456", transport=mock)
        self.assertTrue(conn_res["connected"])
        self.assertEqual([s["step"] for s in conn_res["steps"]], ["pair", "connect", "tcpip_5555"])

        # 3. Launcher check & safe switch (refuses without --approve, verifies mFocusedApp)
        mock.installed.append("me.efesser.flauncher")
        mock.installed.append("com.google.android.tungsten.setupwraith")
        lcheck = td.launcher_check(mock, self.db)
        self.assertTrue(lcheck["supports_modern_custom_launcher"])
        self.assertTrue(lcheck["setupwraith_present"])
        self.assertEqual(lcheck["installed_replacements"][0]["package"], "me.efesser.flauncher")

        with self.assertRaises(PermissionError):
            td.launcher_switch(mock, "me.efesser.flauncher", approved=False)
        sw = td.launcher_switch(mock, "me.efesser.flauncher", approved=True)
        self.assertTrue(sw["verified"])
        self.assertTrue(sw["safe_to_disable_stock_launcher"])

        # 4. Post-reboot drift detection (firmware re-enables a package & setupwraith reclaims Home)
        apply_res = {
            "disabled_packages": [
                {"package": "com.tcl.bi"},
                {"package": "com.sambatv.acr"},
            ]
        }
        mock.disabled.add("com.sambatv.acr")
        # Simulate firmware re-enabling com.tcl.bi on reboot & setupwraith reclaiming Home
        mock.disabled.discard("com.tcl.bi")
        mock.active_home = "com.google.android.tungsten.setupwraith"
        vr = td.verify_reboot(mock, apply_res, kept_apps=["com.netflix.ninja"], expected_home="me.efesser.flauncher")
        self.assertEqual(vr["firmware_reenabled_packages"], ["com.tcl.bi"])
        self.assertTrue(vr["setupwraith_took_over"])
        self.assertTrue(vr["kept_apps_all_ok"])
        self.assertEqual(len(vr["honest_notes"]), 2)

    def test_friendly_app_names_and_one_shot_run_pipeline(self):
        mock = MockAdbTransport()
        mock.installed.append("me.efesser.flauncher")
        # User passes plain English names — no package IDs required!
        plan = td.build_plan(
            mock,
            self.db,
            keep_apps=["Netflix", "YouTube"],
            launcher_choice="flauncher",
            animation_profile="animation_snappy",
        )
        self.assertEqual(plan["keep_apps"], ["com.netflix.ninja", "com.google.android.youtube.tv"])

        tv_info = td.detect_tv("TCL", "55C735", "Google TV", host="192.168.1.50", transport=mock)
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = pathlib.Path(tmp) / "oneshot"
            with self.assertRaises(PermissionError):
                td.run_approved_pipeline(mock, plan, tv_info, self.db, run_dir, approved=False, sync_wait_sec=0)

            summary = td.run_approved_pipeline(
                mock,
                plan,
                tv_info,
                self.db,
                run_dir,
                approved=True,
                batch_size=5,
                sync_wait_sec=0,
                verify_undo_roundtrip=True,
            )
            self.assertTrue(pathlib.Path(summary["report_path"]).exists())
            self.assertTrue(summary["undo_verified"])
            self.assertTrue(summary["launcher_switch"]["verified"])
            self.assertGreater(summary["disabled_count"], 0)
            report_text = pathlib.Path(summary["report_path"]).read_text(encoding="utf-8")
            self.assertIn("PASS — 100% exact snapshot match", report_text)
            self.assertIn("com.netflix.ninja", report_text)

    def test_dns_config_and_100x_log_measurement(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            cfg = td.generate_dns_config("tizen", "all", tmp_path / "dns")
            self.assertEqual(cfg["platform"], "tizen")
            self.assertGreaterEqual(cfg["blocked_domain_count"], 15)
            self.assertEqual(len(cfg["files_written"]), 4)

            # Create before/after AdGuard JSONL logs for TV IP 192.168.1.77
            before_log = tmp_path / "before.jsonl"
            after_log = tmp_path / "after.jsonl"
            before_lines = [
                json.dumps({"client": "192.168.1.77", "question": {"name": "ads.samsungads.com"}, "reason": "NotFilteredNotFound"})
                for _ in range(120)
            ] + [
                json.dumps({"client": "192.168.1.77", "question": {"name": "netflix.com"}, "reason": "NotFilteredNotFound"})
            ]
            after_lines = [
                json.dumps({"client": "192.168.1.77", "question": {"name": "ads.samsungads.com"}, "reason": "FilteredBlackList"})
                for _ in range(120)
            ] + [
                json.dumps({"client": "192.168.1.77", "question": {"name": "netflix.com"}, "reason": "NotFilteredNotFound"})
            ]
            before_log.write_text("\n".join(before_lines) + "\n", encoding="utf-8")
            after_log.write_text("\n".join(after_lines) + "\n", encoding="utf-8")

            b_stats = td.analyze_dns_log(before_log, tv_ip="192.168.1.77", window_hours=1.0, platform="tizen")
            a_stats = td.analyze_dns_log(after_log, tv_ip="192.168.1.77", window_hours=1.0, platform="tizen")
            self.assertEqual(b_stats["tracker_requests_per_hour"], 120.0)
            self.assertEqual(a_stats["tracker_requests_per_hour"], 0.0)
            self.assertEqual(a_stats["blocked_tracker_queries"], 120)

    def test_undo_ignores_os_drifted_settings(self):
        mock = MockAdbTransport()
        plan = td.build_plan(
            mock,
            self.db,
            keep_apps=["com.netflix.ninja"],
            animation_profile="animation_snappy",
        )
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = pathlib.Path(tmp) / "drift"
            td.apply_plan(mock, plan, self.db, run_dir, approved=True, sync_wait_sec=0)
            # Simulate Android OS drifting unrelated settings in the background
            mock.settings["global"]["os_background_sync_ts"] = "1700000000"
            mock.settings["system"]["screen_off_timeout"] = "300000"

            undo_res = td.undo_snapshot(mock, run_dir / "snapshot", sync_wait_sec=0)
            self.assertTrue(undo_res["verification"]["exact_match"], undo_res)
            # OS-drifted settings must NOT be clobbered
            self.assertEqual(mock.settings["global"]["os_background_sync_ts"], "1700000000")
            self.assertEqual(mock.settings["system"]["screen_off_timeout"], "300000")
            # Modified settings must be restored
            self.assertEqual(mock.settings["global"]["window_animation_scale"], "1.0")

    def test_apply_plan_checks_new_state_disabled_stdout(self):
        class SilentFailDisableMock(MockAdbTransport):
            def shell(self, cmd: str, timeout=None) -> td.CommandResult:
                if cmd == "pm disable-user --user 0 com.tcl.bi":
                    # Exits 0 without "new state: disabled"
                    return td.CommandResult(0, "Error: SecurityException: cannot disable protected package\n", "")
                return super().shell(cmd, timeout=timeout)

        mock = SilentFailDisableMock()
        plan = td.build_plan(mock, self.db, keep_apps=["com.netflix.ninja"], turbo_runtime=False)
        with tempfile.TemporaryDirectory() as tmp:
            res = td.apply_plan(mock, plan, self.db, pathlib.Path(tmp) / "run", approved=True, sync_wait_sec=0)
            disabled_pkgs = {p["package"] for p in res["disabled_packages"]}
            self.assertNotIn("com.tcl.bi", disabled_pkgs)
            all_errors = [e["package"] for b in res["batches"] for e in b["errors"]]
            self.assertIn("com.tcl.bi", all_errors)

    def test_launcher_switch_requires_focused_activity_not_backstack(self):
        class BackstackOnlyMock(MockAdbTransport):
            def shell(self, cmd: str, timeout=None) -> td.CommandResult:
                if cmd == "dumpsys activity activities":
                    return td.CommandResult(
                        0,
                        "  Hist #1: ActivityRecord{xyz u0 me.efesser.flauncher/.MainActivity}\n"
                        "  mFocusedApp=ActivityRecord{abc u0 com.google.android.apps.tv.launcherx/.MainActivity}\n",
                        "",
                    )
                return super().shell(cmd, timeout=timeout)

        mock = BackstackOnlyMock()
        sw = td.launcher_switch(mock, "me.efesser.flauncher", approved=True)
        self.assertFalse(sw["focused_in_dumpsys"])
        self.assertFalse(sw["verified"])

        # topResumedActivity should be accepted as focused
        self.assertTrue(
            td.is_package_focused(
                "  topResumedActivity=ActivityRecord{123 u0 me.efesser.flauncher/.MainActivity}",
                "me.efesser.flauncher",
            )
        )
        self.assertFalse(
            td.is_package_focused(
                "  mFocusedApp=ActivityRecord{123 u0 me.efesser.flauncher.extra/.MainActivity}",
                "me.efesser.flauncher",
            )
        )

    def test_detect_out_and_verify_undo_preserves_custom_launcher(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = pathlib.Path(tmp) / "run"
            rc = td.main(["detect", "--brand", "Samsung", "--model", "S90C", "--os", "Tizen", "--out", str(out_dir)])
            self.assertEqual(rc, 0)
            tv_info_file = out_dir / "tv-info.json"
            self.assertTrue(tv_info_file.exists())
            self.assertEqual(json.loads(tv_info_file.read_text(encoding="utf-8"))["platform"], "tizen")

        # Verify custom launcher is preserved across --verify-undo
        mock = MockAdbTransport()
        mock.installed.append("me.efesser.flauncher")
        plan = td.build_plan(mock, self.db, keep_apps=["Netflix"], launcher_choice="flauncher")
        tv_info = td.detect_tv("TCL", "55C735", "Google TV", host="192.168.1.50", transport=mock)
        with tempfile.TemporaryDirectory() as tmp:
            summary = td.run_approved_pipeline(
                mock,
                plan,
                tv_info,
                self.db,
                pathlib.Path(tmp) / "run_undo",
                approved=True,
                sync_wait_sec=0,
                verify_undo_roundtrip=True,
            )
            self.assertTrue(summary["undo_verified"])
            self.assertEqual(mock.active_home, "me.efesser.flauncher")

    def test_measure_tv_force_stops_before_launch(self):
        mock = MockAdbTransport()
        td.measure_tv(mock, kept_apps=["com.netflix.ninja"])
        fs_idx = mock.commands_run.index("am force-stop com.netflix.ninja")
        start_indices = [i for i, c in enumerate(mock.commands_run) if c.startswith("am start -W -n com.netflix.ninja/")]
        self.assertTrue(start_indices)
        self.assertLess(fs_idx, start_indices[0])

    def test_analyze_dns_log_domain_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = pathlib.Path(tmp) / "q.jsonl"
            lines = [
                json.dumps({"client": "192.168.1.77", "question": {"name": "fakesamsungads.com"}, "reason": "NotFilteredNotFound"}),
                json.dumps({"client": "192.168.1.77", "question": {"name": "not-doubleclick.net"}, "reason": "NotFilteredNotFound"}),
                json.dumps({"client": "192.168.1.77", "question": {"name": "ads.samsungads.com"}, "reason": "NotFilteredNotFound"}),
                json.dumps({"client": "192.168.1.77", "question": {"name": "samsungads.com"}, "reason": "NotFilteredNotFound"}),
            ]
            log.write_text("\n".join(lines) + "\n", encoding="utf-8")
            stats = td.analyze_dns_log(log, tv_ip="192.168.1.77", window_hours=1.0, platform="tizen")
            self.assertEqual(stats["total_queries"], 4)
            self.assertEqual(stats["allowed_tracker_queries"], 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
