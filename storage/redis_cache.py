"""Redis Cache (Disabled)"""


class CacheManager:
    def __init__(self, *args, **kwargs):
        self.enabled = False

    def set(self, *args, **kwargs):
        return False

    def get(self, *args, **kwargs):
        return None

    def delete(self, *args, **kwargs):
        return False