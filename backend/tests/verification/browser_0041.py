"""Guarded deterministic browser fixture. Run prepare, serve, then cleanup.

The private state directory survives backend shutdown. Stop the backend before
cleanup and keep the directory until the original database audit matches.
"""

import argparse
from dataclasses import replace
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from secrets import token_hex
import socket
from uuid import UUID, uuid4

from sqlalchemy import delete, select

from tests.verification.run_0041 import verification_environment


def write_private(path, data):
    with os.fdopen(
        os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
    ) as file:
        json.dump(data, file)
        file.flush()
        os.fsync(file.fileno())


def audit(check_target):
    return {
        name: [count, str(checksum)]
        for name, (count, checksum) in check_target(audit=True).items()
    }


def prepare(directory, check_target):
    from app.application.facial_profile import FacialProfileService
    from app.domain.facial_profile import FacialAttributeEvidence, SharedFacialProfile
    from app.infrastructure.auth import hash_password
    from app.infrastructure.db.models import Product, Users, UserState
    from app.infrastructure.db.session import SessionLocal
    from tests.test_shared_facial_intelligence import _png_bytes

    directory.mkdir(mode=0o700)
    baseline = audit(check_target)
    accounts = {
        key: {"email": f"fv61-{uuid4().hex}@example.com", "password": token_hex(16)}
        for key in ("a", "b")
    }
    owners = {key: {"id": str(uuid4()), "email": value["email"]} for key, value in accounts.items()}
    products = {str(uuid4()): f"FV61 {color} jacket {index}"
                for color in ("navy", "brown") for index in range(1, 4)}
    write_private(directory / "state.json", {
        "baseline": baseline, "owners": owners, "products": products,
    })
    write_private(directory / "accounts.json", accounts)
    write_private(directory / "server.json", {"auth_secret": os.environ["FANSIVIBE_AUTH_SECRET"]})
    def evidence(value):
        return FacialAttributeEvidence(
            value=value, status="estimated", source="synthetic-fixture",
            analysis_timestamp=datetime.now(timezone.utc).isoformat(),
        )

    facial_profile = SharedFacialProfile(
        face_shape=evidence("oval"),
        face_proportions=evidence({"classification": "balanced"}),
        face_width_length=evidence({"width_to_height_ratio": 0.75}),
        facial_landmarks=evidence({"image_quality": "good"}),
    )
    if not FacialProfileService().assess(facial_profile, journey="hairstyle").can_reuse_facial_profile:
        raise RuntimeError("Synthetic facial geometry is ineligible for the browser fixture.")
    with SessionLocal.begin() as session:
        for key, owner in owners.items():
            user_id = UUID(owner["id"])
            session.add(Users(
                id=user_id, auth_provider="email", auth_subject=owner["email"],
                password_hash=hash_password(accounts[key]["password"]),
                display_name="Browser verification synthetic",
            ))
            session.flush()
            style_profile = ({"face_shape": "oval", "facial_profile": facial_profile.to_dict()}
                             if key == "a" else {"face_shape": "square"})
            session.add(UserState(user_id=user_id, style_profile=style_profile))
        for product_id, title in products.items():
            session.add(Product(
                id=UUID(product_id), title=title, category="outerwear",
                availability=True, attributes={"color": title.split()[1]},
                price=400, currency="INR",
            ))
    (directory / "synthetic.png").write_bytes(_png_bytes())
    print(f"Guard passed and baseline saved for {len(baseline)} public tables.", flush=True)


def serve(directory, port, web_port):
    import uvicorn
    from app.api.routers import analysis
    from app.domain.hair_beard_observations import HairBeardObservations
    from app.domain.skin_body_observations import SkinBodyObservations
    from tests.test_shared_facial_intelligence import _StubAppearancePort, _StubGarmentPort

    class AppearanceFixture(_StubAppearancePort):
        def analyze(self, **kwargs):
            return replace(super().analyze(**kwargs), hair_beard_observations=HairBeardObservations(
                (("hairType", "wavy"), ("hairDensity", "medium"), ("beardPresent", True)),
                "ollama-vision-v1", "synthetic-browser-fixture", datetime.now(timezone.utc),
            ))

        def analyze_body(self, *, image_bytes):
            return SkinBodyObservations(
                (("bodyType", "slim"), ("bodyShape", "rectangle")),
                "ollama-vision-v1", "synthetic-browser-fixture", datetime.now(timezone.utc),
            )

    os.environ["FANSIVIBE_AUTH_SECRET"] = json.loads((directory / "server.json").read_text())["auth_secret"]
    os.environ["FANSIVIBE_CORS_ORIGINS"] = json.dumps([f"http://127.0.0.1:{web_port}"])
    analysis.OllamaVisionAppearanceAdapter = AppearanceFixture
    analysis.OllamaVisionGarmentAdapter = _StubGarmentPort
    from app.main import app

    uvicorn.run(app, host="127.0.0.1", port=port, access_log=False)


def cleanup(directory, check_target):
    from app.infrastructure.db.models import Product, Users
    from app.infrastructure.db.session import SessionLocal

    state = json.loads((directory / "state.json").read_text())
    with SessionLocal.begin() as session:
        for owner in state["owners"].values():
            user_id = UUID(owner["id"])
            identity = session.execute(select(Users.auth_provider, Users.auth_subject).where(
                Users.id == user_id,
            )).one_or_none()
            if identity is None:
                continue
            if identity != ("email", owner["email"]):
                raise RuntimeError("Verification owner identity changed; cleanup refused.")
            session.execute(delete(Users).where(
                Users.id == user_id, Users.auth_provider == "email", Users.auth_subject == owner["email"],
            ))
        for product_id, title in state.get("products", {}).items():
            item = session.get(Product, UUID(product_id))
            if item is None:
                continue
            if item.title != title:
                raise RuntimeError("Verification product identity changed; cleanup refused.")
            session.delete(item)
    final = audit(check_target)
    baseline = state["baseline"]
    changed = sorted(name for name in final.keys() | baseline.keys() if final.get(name) != baseline.get(name))
    if changed:
        raise RuntimeError(f"Cleanup baseline mismatch in: {', '.join(changed)}")
    for name in ("accounts.json", "server.json"):
        (directory / name).unlink(missing_ok=True)
    print(f"Original counts and checksums matched across {len(final)} tables; 0041, no history table.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "serve", "cleanup"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("--port", type=int, default=18061)
    parser.add_argument("--web-port", type=int, default=15161)
    args = parser.parse_args()
    directory = args.directory
    if args.action != "prepare" and (
        directory.is_symlink() or directory.stat().st_mode & 0o077
        or directory.stat().st_uid != os.getuid()
    ):
        raise RuntimeError("Expected a private verification directory owned by the current user.")
    env = verification_environment()
    os.environ.clear()
    os.environ.update(env)

    from tests.verification.guard_0041 import check_target, command, reject_migration
    command.upgrade = command.downgrade = command.stamp = reject_migration
    connect = socket.socket.connect

    def guarded_connect(sock, address):
        if not isinstance(address, tuple) or address[0] != "127.0.0.1" or address[1] == 11434:
            raise RuntimeError("External provider connections are disabled.")
        return connect(sock, address)

    socket.socket.connect = guarded_connect
    check_target()
    if args.action == "prepare":
        prepare(directory, check_target)
    elif args.action == "serve":
        serve(directory, args.port, args.web_port)
    else:
        cleanup(directory, check_target)


if __name__ == "__main__":
    main()
