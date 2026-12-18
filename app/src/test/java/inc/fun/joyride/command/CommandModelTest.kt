package inc.`fun`.joyride.command

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import kotlin.math.abs

/**
 * The model ships as weights, so these tests are the only place the shipped
 * file is exercised: they check that the Kotlin pipeline reproduces the Python
 * one exactly, and that a handful of commands route the way a user expects.
 *
 * Runs on the JVM. It does not prove anything about the app on a phone.
 */
class CommandModelTest {

    private val model: CommandModel by lazy {
        CommandModel.load(asset().readText())
    }

    private fun asset(): File {
        val candidates = listOf(
            File("src/main/assets/command_model.txt"),
            File("app/src/main/assets/command_model.txt"),
        )
        return candidates.firstOrNull { it.isFile }
            ?: error("command_model.txt not found from " + File(".").absolutePath)
    }

    private fun fixture(): List<String> {
        val stream = javaClass.classLoader!!.getResourceAsStream("command_fixture.txt")
            ?: error("command_fixture.txt missing from test resources")
        return stream.bufferedReader().readLines().filter { it.isNotBlank() }
    }

    /** Kotlin and Python must produce the same scores from the same weights. */
    @Test
    fun matchesTheTrainedModel() {
        val lines = fixture()
        assertTrue("fixture is empty", lines.isNotEmpty())
        for (line in lines) {
            val parts = line.split("\t")
            val text = parts[0]
            val label = parts[1]
            val guarded = parts[2] == "1"
            val routed = parts[3]
            val expected = parts[4].split(" ").map { it.toDouble() }

            val prediction = model.predict(text)
            assertEquals("label for «$text»", label, prediction.label)
            assertEquals("class count for «$text»", expected.size, prediction.probabilities.size)
            for (i in expected.indices) {
                assertTrue(
                    "probability $i for «$text»: ${prediction.probabilities[i]} vs ${expected[i]}",
                    abs(prediction.probabilities[i] - expected[i]) < 1e-4,
                )
            }
            assertEquals("guard for «$text»", guarded, CommandRouter.allows(text, model.aliases))
            val outcome = CommandRouter(model) { true }.route(text)
            val routedLabel = when (outcome) {
                is CommandOutcome.Launch -> outcome.app.label
                is CommandOutcome.NotInstalled -> outcome.app.label
                is CommandOutcome.NotUnderstood -> CommandModel.UNKNOWN
            }
            assertEquals("routed label for «$text»", routed, routedLabel)
        }
    }

    @Test
    fun opensTheAppsPeopleAskFor() {
        assertEquals("whatsapp", model.predict("افتح واتساب").label)
        assertEquals("telegram", model.predict("open telegram please").label)
        assertEquals("youtube", model.predict("شغل يوتيوب").label)
        assertEquals("chrome", model.predict("فتح جوجل كروم").label)
        assertTrue("confidence on a plain command", model.predict("افتح واتساب").confidence > model.threshold)
    }

    @Test
    fun refusesCommandsThatAreNotOpening() {
        for (text in listOf("امسح يوتيوب", "اقفل واتساب", "ابعت رسالة على واتساب", "الجو عامل ايه", "")) {
            assertTrue("«$text» must not pass the guard", !CommandRouter.allows(text, model.aliases))
        }
    }

    @Test
    fun rejectsAppsOutsideTheAllowlist() {
        // The model has an "unknown" class for everything that is not an allowlisted app.
        assertEquals(CommandModel.UNKNOWN, model.predict("افتح الحاسبة").label)
    }
}
