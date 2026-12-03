"""Run every test suite against a throwaway copy of the project.

Usage (from the project folder):  python3 tests/run_all.py [suite ...]
Never touches the real data/library.db, data/llm_settings.json, test logs or API keys:
each suite gets a fresh temporary copy of backend/, frontend/, admin/ and data/.
Exit code 0 = everything passed.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTS = os.path.join(ROOT, "tests")
SUITES = ["test_admstf.py", "test_base.py", "test_profiles.py", "test_llm.py", "test_json.py", "test_chat.py",
          "test_testlog.py", "test_keys.py", "test_admin_cards.py", "test_review.py",
          "test_import.py", "test_age.py", "test_structured.py", "test_eval_script.py", "test_fallback.py", "test_codex.py", "test_origin.py", "test_model_options.py", "test_ollama_cloud.py", "test_auth.py", "test_wording.py", "test_covers.py", "test_insights.py", "test_sections.py", "test_english.py", "test_trial.py", "test_rewaa_cards.py", "test_relations.py", "test_reference.py", "test_lookup_sources.py", "test_authors.py", "test_admin_library.py", "test_deleted_books.py", "test_visitor_notes.py", "test_staff_notes.py", "test_honors.py", "test_audit_fixes.py", "test_confirmations.py", "test_topics.py", "test_events.py", "test_more.py", "test_age_edition.py", "test_qa2_fixes.py", "test_author_spelling.py", "test_auditfix.py", "test_update.py", "test_original_year.py", "test_qad_fixes.py", "test_qad2_fixes.py", "test_qad3_fixes.py", "test_qad4_fixes.py", "test_qad5_fixes.py", "test_cover_choices.py", "test_inbox_resolutions.py", "test_library_sheet.py", "test_integrity.py", "test_outside_books.py", "test_topic_narrow.py", "test_audfix_chat.py", "test_picks.py", "test_qadfix4.py", "test_channel.py", "test_audfix_1016.py", "test_audfix_1016_origin.py", "test_novel_origin.py", "test_inbox_fixes_1017.py", "test_open_questions_1017.py", "test_qadfix5.py", "test_qadfix6.py", "test_qmgr9.py", "test_qadfix7.py", "test_qadfix8.py", "test_qadfix9.py", "test_qadfix10.py", "test_qadfix11.py", "test_qadfix12.py", "test_qadfix13.py", "test_qadfix14.py", "test_inbox_send.py", "test_slogan.py", "test_qadfix15.py", "test_qadfix16.py", "test_qadfix17.py", "test_requested_books.py", "test_qadfix18.py", "test_qadfix19.py", "test_qadfix20.py", "test_audfix_kind_exclusion.py", "test_qadfix21.py", "test_visitor_reviews.py", "test_qadfix22.py", "test_chanfix.py", "test_qadfix23.py", "test_inboxfix.py", "test_devsearch.py", "test_bkrev.py", "test_devfetch.py", "test_codexwin.py", "test_audfix_redirect.py", "test_agy_e2.py", "test_corrections.py", "test_chatfix30.py", "test_inboxcovers.py", "test_grlink.py", "test_qadfix24.py", "test_qadfix25.py", "test_grurl.py", "test_chatfix30b.py", "test_chatfix30c.py", "test_dnspin.py", "test_chatfix31.py", "test_starttap.py", "test_pickalert.py", "test_fallbacksim.py", "test_backupfix.py", "test_qadfix26.py", "test_qadfix27.py", "test_qadfix28.py", "test_genderfield.py", "test_audfix_1105.py", "test_qadfix29.py", "test_audfix_1106.py", "test_qadfix30.py", "test_qadfix31.py", "test_audfix_1108.py", "test_syncstatus.py", "test_noconfirm.py", "test_qadfix32.py", "test_qadfix33.py", "test_qadfix34.py", "test_qadfix33q3.py", "test_qadfix35.py", "test_inbox1112.py", "test_qadfix36.py", "test_qadfix37.py", "test_adminwish.py", "test_sets.py", "test_qadfix38.py", "test_qadfix39.py", "test_qadkwfix.py", "test_qadkwfix2.py", "test_decide1115.py", "test_qadfix40.py", "test_inbox1115.py", "test_qadfix41.py", "test_qadfix42.py", "test_qadfix43.py", "test_decide1118.py", "test_inbox1118.py", "test_qadfix44.py", "test_qadfix45.py", "test_qadfix46.py", "test_qadfix47.py", "test_qadfix48.py", "test_qadfix49.py", "test_qadfix50.py", "test_qadfix51.py", "test_qadfix52.py", "test_qadfix53.py", "test_qadfix54.py", "test_qadfix55.py", "test_qadfix56.py", "test_qadfix57.py", "test_decide1203.py", "test_catsync.py", "test_mini.py"]
KEY_VARS = ["ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY",
            "CUSTOM_LLM_API_KEY", "OLLAMA_BASE_URL", "LIBRARY_KEEPER_PRODUCTION", "LIBRARY_KEEPER_LLM"]
IGNORE = shutil.ignore_patterns("venv", "__pycache__", "*.pyc", "test_logs", "llm_settings.json",
                                "*.db-journal", "*.db-wal", "*.db-shm")


def fresh_copy(dest):
    for part in ("backend", "frontend", "admin", "scripts"):
        shutil.copytree(os.path.join(ROOT, part), os.path.join(dest, part), ignore=IGNORE)
    shutil.copytree(os.path.join(ROOT, "tests", "eval"), os.path.join(dest, "tests", "eval"))
    shutil.copy2(os.path.join(ROOT, "tests", "fallback_cases.json"), os.path.join(dest, "tests"))
    shutil.copytree(os.path.join(ROOT, "tests", "fake_codex"), os.path.join(dest, "tests", "fake_codex"))
    shutil.copy2(os.path.join(ROOT, "VERSION"), dest)
    os.makedirs(os.path.join(dest, "data"))
    shutil.copy2(os.path.join(ROOT, "data", "seed_books.json"), os.path.join(dest, "data"))
    # Tests run on the frozen prototype catalog (500 books, saved 2026-09-28 before the real Rewaa
    # catalog replaced it), so they keep working whatever is in the live database.
    db = os.path.join(TESTS, "fixtures", "prototype_catalog.db")
    if not os.path.exists(db):
        db = os.path.join(ROOT, "data", "library.db")
    if os.path.exists(db):  # a read-only copy (sqlite backup API = consistent copy)
        import sqlite3
        src = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        dst = sqlite3.connect(os.path.join(dest, "data", "library.db"))
        src.backup(dst)
        # tests start without the real staff accounts (never carrying their password hashes) and without visitor activity
        for table in ("staff_users", "audit_log", "usage_daily", "feedback", "book_choices", "book_daily", "visitor_notes",
                      "visitor_reviews", "candidate_books", "start_taps"):
            try:
                dst.execute(f"DELETE FROM {table}")
            except sqlite3.OperationalError:
                pass
        dst.commit()
        dst.close()
        src.close()


def main(names):
    names = names or SUITES
    total_p = total_f = 0
    failed = []
    for name in names:
        tmp = tempfile.mkdtemp(prefix="lk-test-")
        try:
            fresh_copy(tmp)
            env = {k: v for k, v in os.environ.items() if k not in KEY_VARS}
            env["LIBRARY_KEEPER_SECRETS"] = os.path.join(tmp, "no-keys", "keys.json")
            env["LIBRARY_KEEPER_SECRET_FILE"] = os.path.join(tmp, "no-keys", "secret_key")
            env["PYTHONPATH"] = TESTS
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            env["LIBRARY_KEEPER_OUTSIDE"] = "0"   # no outside book lookups from the suites (test_outside_books fakes them)
            t0 = time.time()
            proc = subprocess.run([sys.executable, os.path.join(TESTS, name)], cwd=os.path.join(tmp, "backend"),
                                  env=env, capture_output=True, text=True, timeout=600)
            out = proc.stdout + proc.stderr
            p = len(re.findall(r"^PASS\b", out, re.M))
            f = len(re.findall(r"^FAIL\b", out, re.M))
            crashed = proc.returncode != 0
            status = "OK " if (f == 0 and not crashed and p > 0) else "BAD"
            print(f"{status} {name:22s} pass={p:3d} fail={f:3d}  ({time.time() - t0:.1f}s)" + ("  [crashed]" if crashed else ""))
            if status == "BAD":
                failed.append(name)
                for line in out.splitlines():
                    if line.startswith("FAIL") or "Error" in line or "Traceback" in line:
                        print("      " + line[:200])
            total_p += p
            total_f += f
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print(f"\nTOTAL pass={total_p} fail={total_f} suites_failed={len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
