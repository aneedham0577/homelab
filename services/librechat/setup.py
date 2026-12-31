"""LibreChat AI agent UI service."""
from __future__ import annotations

from setup.service import Service, VolumeDir


class LibreChatService(Service):
    name = "librechat"
    volume_dirs = [
        VolumeDir("./services/librechat/volumes/mongo", mode=0o755),
        VolumeDir("./services/librechat/volumes/images", mode=0o755, uid=1000, gid=1000),
        VolumeDir("./services/librechat/volumes/uploads", mode=0o755, uid=1000, gid=1000),
        VolumeDir("./services/librechat/volumes/logs", mode=0o755, uid=1000, gid=1000),
    ]


service = LibreChatService()
