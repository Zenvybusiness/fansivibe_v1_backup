"""AS03 — Photo Question Correctness & Grounded Honesty Tests."""

from __future__ import annotations

from io import BytesIO

from fastapi import UploadFile
from PIL import Image
from starlette.datastructures import Headers

from app.application.assistant import ChatWithImage
from app.domain.value_objects import GarmentProfile
from app.models.schemas import UserContext, WardrobeItem


class _StubGarmentPort:
    adapter_id = "stub"

    def analyze(self, *, media_ref, user_id, image_bytes: bytes):
        return GarmentProfile(
            category="tops",
            subcategory="oxford shirt",
            color="navy",
            pattern="solid",
            material="cotton",
            style="smart casual",
            fit="relaxed",
            confidence=0.85,
            needs_review=False,
            sourceRunId="",
        )


def _make_upload() -> UploadFile:
    buf = BytesIO()
    Image.new("RGB", (16, 16), color=(32, 71, 53)).save(buf, format="PNG")
    buf.seek(0)
    return UploadFile(
        filename="outfit.png",
        file=buf,
        headers=Headers({"content-type": "image/png"}),
    )


def test_distinct_photo_questions_produce_distinct_grounded_answers():
    use_case = ChatWithImage(garment_port=_StubGarmentPort())
    user = UserContext(
        wardrobe=[
            WardrobeItem(
                id="w-1",
                name="White Leather Sneakers",
                category="footwear",
                color="white",
                material="leather",
            ),
            WardrobeItem(
                id="w-2",
                name="Navy Linen Shirt",
                category="tops",
                color="navy",
                material="linen",
            ),
        ]
    )

    shoes_reply = use_case(
        image=_make_upload(),
        message="What shoes would work with this?",
        user=user,
    )
    casual_reply = use_case(
        image=_make_upload(),
        message="How can I make this more casual?",
        user=user,
    )
    wardrobe_reply = use_case(
        image=_make_upload(),
        message="Which item in my wardrobe is the closest match?",
        user=user,
    )
    detail_reply = use_case(
        image=_make_upload(),
        message="What is the brand and price?",
        user=user,
    )

    texts = {
        shoes_reply.text,
        casual_reply.text,
        wardrobe_reply.text,
        detail_reply.text,
    }
    assert len(texts) == 4
    assert "footwear" in shoes_reply.text.lower()
    assert "casual" in casual_reply.text.lower()
    assert "Navy Linen Shirt" in wardrobe_reply.text
    assert "color: navy" in detail_reply.text.lower()
    for reply in (shoes_reply, casual_reply, wardrobe_reply, detail_reply):
        assert "brand, price" in reply.text.lower()
