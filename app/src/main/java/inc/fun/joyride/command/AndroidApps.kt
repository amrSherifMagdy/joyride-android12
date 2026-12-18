package inc.`fun`.joyride.command

import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent

/**
 * The only place in this feature that touches the system: check whether an
 * allowlisted app is installed and start it with its normal launcher intent.
 * No accessibility service, no screen reading, no root, no shell.
 */
class AndroidApps(private val context: Context) {

    fun isInstalled(app: CommandApp): Boolean = intentFor(app)?.resolveActivity(context.packageManager) != null

    fun open(app: CommandApp): Boolean {
        val intent = intentFor(app) ?: return false
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        return try {
            context.startActivity(intent)
            true
        } catch (_: ActivityNotFoundException) {
            false
        }
    }

    private fun intentFor(app: CommandApp): Intent? = when {
        app.action != null -> Intent(app.action)
        app.packageName != null -> context.packageManager.getLaunchIntentForPackage(app.packageName)
        else -> null
    }
}
