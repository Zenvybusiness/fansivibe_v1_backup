"""Run only the two approved 0041 selections in a clean environment."""

import os
import subprocess
import sys
from secrets import token_hex

from sqlalchemy.engine import make_url

from app.config.settings import Settings

DATABASE = "fansivibe_module2_verify_0041"
ROLE = "fansivibe"
SETTINGS = {
    "FANSIVIBE_ENV": "test",
    "FANSIVIBE_DISABLE_DOTENV": "1",
    "FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED": "false",
    "FANSIVIBE_DISABLE_REASONING": "1",
    "FANSIVIBE_DISABLE_LLM": "1",
    "FANSIVIBE_DISABLE_VISION": "1",
    "FANSIVIBE_MEDIAPIPE_ENABLED": "false",
    "FANSIVIBE_TRYON_PROVIDER": "off",
    "WEATHER_PROVIDER": "off",
    "MEDIA_STORAGE_PROVIDER": "fake",
    "FANSIVIBE_ALLOW_DEV_TOKEN": "false",
    "FANSIVIBE_RATE_LIMIT_ENABLED": "false",
}

def verification_environment():
    source = Settings()
    original = make_url(source.database_url)
    if (
        source.environment != "development"
        or original.drivername != "postgresql+psycopg"
        or original.username != ROLE
        or original.host not in {"localhost", "127.0.0.1", "::1"}
        or original.port not in {None, 5432}
    ):
        raise SystemExit("Expected the approved local development credential source.")
    url = original.set(host="127.0.0.1", port=5432, database=DATABASE, query={})
    return {
        **SETTINGS, "PATH": os.defpath, "LANG": "C.UTF-8",
        "PYTHONDONTWRITEBYTECODE": "1", "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
        "DATABASE_URL": url.render_as_string(hide_password=False),
        "FANSIVIBE_TEST_DATABASE_URL": url.render_as_string(hide_password=False),
        "FANSIVIBE_AUTH_SECRET": token_hex(32),
    }


def main():
    if sys.argv[1:] not in (["preflight"], ["suite"], ["journeys"], ["final-defects"]):
        raise SystemExit("Choose preflight, suite, journeys, or final-defects.")
    env = verification_environment()
    selection = (
        ["tests/test_update_preferences.py::test_patch_noop_version_and_missing_state_postgresql"]
        if sys.argv[1] == "preflight"
        else ["tests/verification/test_user_model_0041.py"]
    )
    if sys.argv[1] == "journeys":
        selection = [f"{selection[0]}::test_cross_journey_and_saved_run_persistence",
                     f"{selection[0]}::test_facial_geometry_persists_and_redacts_raw_coordinates"]
    if sys.argv[1] == "final-defects":
        selection = [
            f"{selection[0]}::test_explicit_style_preferences_lifecycle",
            f"{selection[0]}::test_e6c_stylist_reads_fresh_owner_context",
        ]
    args = [sys.executable, "-m", "pytest", "-q", "--tb=short", "-o", "faulthandler_timeout=12", "-p", "no:cacheprovider",
            "-p", "tests.verification.guard_0041", *selection]
    return subprocess.call(args, env=env)

if __name__ == "__main__":
    raise SystemExit(main())
