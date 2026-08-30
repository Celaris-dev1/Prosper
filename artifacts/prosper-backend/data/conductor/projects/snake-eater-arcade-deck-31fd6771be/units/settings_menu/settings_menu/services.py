from .models import Settings, SettingsUpdate


class SettingsService:
    def __init__(self) -> None:
        self._settings = Settings()

    def get_settings(self) -> Settings:
        return self._settings

    def update_settings(self, update: SettingsUpdate) -> Settings:
        data = update.model_dump(exclude_unset=True)
        self._settings = self._settings.model_copy(update=data)
        return self._settings

    def reset_settings(self) -> Settings:
        self._settings = Settings()
        return self._settings