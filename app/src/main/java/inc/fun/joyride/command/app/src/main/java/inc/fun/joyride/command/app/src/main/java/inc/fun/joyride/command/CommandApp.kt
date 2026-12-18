package inc.`fun`.joyride.command

/**
 * The only apps a typed command may open. Nothing outside this list is
 * reachable from a command, whatever the model predicts.
 *
 * Entries either name a package (opened with its normal launcher intent) or a
 * standard Android action for apps that are not addressable by package name.
 */
enum class CommandApp(
    val label: String,
    val displayName: String,
    val packageName: String?,
    val action: String?,
) {
    WHATSAPP("whatsapp", "WhatsApp", "com.whatsapp", null),
    TELEGRAM("telegram", "Telegram", "org.telegram.messenger", null),
    INSTAGRAM("instagram", "Instagram", "com.instagram.android", null),
    FACEBOOK("facebook", "Facebook", "com.facebook.katana", null),
    MESSENGER("messenger", "Messenger", "com.facebook.orca", null),
    YOUTUBE("youtube", "YouTube", "com.google.android.youtube", null),
    CHROME("chrome", "Chrome", "com.android.chrome", null),
    GMAIL("gmail", "Gmail", "com.google.android.gm", null),
    MAPS("maps", "Maps", "com.google.android.apps.maps", null),
    SPOTIFY("spotify", "Spotify", "com.spotify.music", null),
    TIKTOK("tiktok", "TikTok", "com.zhiliaoapp.musically", null),
    CAMERA("camera", "Camera", null, "android.media.action.STILL_IMAGE_CAMERA"),
    CLOCK("clock", "Clock", null, "android.provider.AlarmClock.ACTION_SHOW_ALARMS"),
    SETTINGS("settings", "Settings", null, "android.provider.Settings.ACTION_SETTINGS"),
    ;

    companion object {
        fun fromLabel(label: String): CommandApp? = entries.firstOrNull { it.label == label }
    }
}
