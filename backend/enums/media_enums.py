from enum import Enum


class MediaKind(str, Enum):
    PHOTO = "photo"
    AUDITION_VIDEO = "audition_video"


class MediaStatus(str, Enum):
    PENDING_UPLOAD = "pending_upload"
    UPLOADED = "uploaded"
    QUARANTINED = "quarantined"
    READY = "ready"
    DELETED = "deleted"
