package inc.`fun`.joyride.command

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/** Routing decisions, with the device replaced by a fake "is it installed". */
class CommandRouterTest {

    private val model: CommandModel by lazy {
        val candidates = listOf(
            File("src/main/assets/command_model.txt"),
            File("app/src/main/assets/command_model.txt"),
        )
        CommandModel.load((candidates.firstOrNull { it.isFile } ?: error("no model asset")).readText())
    }

    @Test
    fun launchesAnInstalledApp() {
        val router = CommandRouter(model) { true }
        val outcome = router.route("افتح واتساب")
        assertEquals(CommandOutcome.Launch(CommandApp.WHATSAPP), outcome)
    }

    @Test
    fun reportsAnAppThatIsNotInstalled() {
        val router = CommandRouter(model) { it == CommandApp.WHATSAPP }
        val outcome = router.route("open youtube")
        assertEquals(CommandOutcome.NotInstalled(CommandApp.YOUTUBE), outcome)
    }

    @Test
    fun doesNotUnderstandAnythingElse() {
        val router = CommandRouter(model) { true }
        for (text in listOf("الجو عامل ايه", "امسح يوتيوب", "take a screenshot", "")) {
            val outcome = router.route(text)
            assertTrue("«$text» routed to $outcome", outcome is CommandOutcome.NotUnderstood)
        }
    }

    @Test
    fun onlyEverReturnsAnAllowlistedApp() {
        val router = CommandRouter(model) { true }
        for (app in CommandApp.entries) {
            val outcome = router.route("افتح " + app.displayName.lowercase())
            assertTrue(
                "«${app.displayName}» routed to $outcome",
                outcome is CommandOutcome.Launch || outcome is CommandOutcome.NotInstalled ||
                    outcome is CommandOutcome.NotUnderstood,
            )
        }
    }
}
