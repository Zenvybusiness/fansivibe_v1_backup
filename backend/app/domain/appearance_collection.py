"""Persistent appearance uploads remain unavailable until deletion is supported."""
from app.api.errors import ApiError


def require_persistent_appearance_collection():
    raise ApiError(status_code=503, code='APPEARANCE_PHOTO_UNAVAILABLE',
                   message='Appearance photo collection is temporarily unavailable. Enter characteristics manually.')
