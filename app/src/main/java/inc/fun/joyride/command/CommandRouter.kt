package inc.`fun`.joyride.command

/**
 * Turns a typed command into one decision, and nothing else.
 *
 * Two independent checks stand between the text and an app:
 *
 * 1. [allows] looks at the shape of the sentence. A command has to be an
 *    opening request ("افتح واتساب", "open chrome", "يلا بينا على يوتيوب") or
 *    just the app name. A bag-of-features model that learns "whatsapp" also
 *    fires on "delete whatsapp", so the verb is checked outside the model.
 * 2. The model then picks the app and its confidence has to clear the
 *    threshold baked into the weights.
 *
 * The result is only ever one allowlisted app, a "not installed" notice, or
 * "didn't understand". There is no other action available.
 */
sealed interface CommandOutcome {
    data class Launch(val app: CommandApp) : CommandOutcome
    data class NotInstalled(val app: CommandApp) : CommandOutcome
    data class NotUnderstood(val text: String, val confidence: Double) : CommandOutcome
}

class CommandRouter(
    private val model: CommandModel,
    private val installed: (CommandApp) -> Boolean,
) {
    fun route(text: String): CommandOutcome {
        if (text.isBlank()) return CommandOutcome.NotUnderstood(text, 0.0)
        if (!allows(text, model.aliases)) return CommandOutcome.NotUnderstood(text, 0.0)
        val prediction = model.predict(text)
        if (prediction.label == CommandModel.UNKNOWN || prediction.confidence < model.threshold) {
            return CommandOutcome.NotUnderstood(text, prediction.confidence)
        }
        val app = CommandApp.fromLabel(prediction.label)
            ?: return CommandOutcome.NotUnderstood(text, prediction.confidence)
        return if (installed(app)) CommandOutcome.Launch(app) else CommandOutcome.NotInstalled(app)
    }

    companion object {
        // Mirrors guard() in tools/train_command_model.py; the two must agree.
        private val OPEN_VERBS = setOf(
            "open", "launch", "start", "run", "goto", "go", "يلا", "بينا", "ودي",
        )
        private val OPEN_STEMS = listOf("شغل", "جيب", "هات", "وريني")
        private val POLITE = setOf("لو", "سمحت", "من", "فضلك", "please", "بليز", "بسرعه")
        private val LEAD = setOf("ممكن", "can", "could", "you", "would")

        fun allows(text: String, aliases: Map<String, List<String>>): Boolean {
            val tokens = CommandModel.normalize(text).split(" ").filter { it.isNotEmpty() }
            if (tokens.isEmpty()) return false
            for (t in tokens) {
                if (t.contains("فتح")) return true
                if (OPEN_STEMS.any { t.startsWith(it) }) return true
                if (t in OPEN_VERBS) return true
            }
            // "ممكن واتساب" with nothing else: the whole sentence is the app name.
            val rest = tokens.filter { it !in POLITE }.dropWhile { it in LEAD }
            if (rest.isEmpty()) return false
            val joined = rest.joinToString(" ")
            return aliases.values.any { list -> list.any { it == joined } }
        }
    }
}
