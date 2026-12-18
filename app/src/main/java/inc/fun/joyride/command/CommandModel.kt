package inc.`fun`.joyride.command

/**
 * The bundled offline command model.
 *
 * A multinomial logistic regression over word, bigram and character n-gram
 * features, trained by `tools/train_command_model.py` and shipped in
 * `assets/command_model.txt`. It reads the text the user typed and nothing
 * else: no network, no screen content, no device or account data.
 */
class CommandModel private constructor(
    val classes: List<String>,
    val threshold: Double,
    /** label -> the ways a user may type that app, already normalised. */
    val aliases: Map<String, List<String>>,
    private val weights: Map<String, DoubleArray>,
) {
    class Prediction(val label: String, val confidence: Double, val probabilities: DoubleArray)

    fun predict(text: String): Prediction {
        val scores = DoubleArray(classes.size)
        for (feature in features(text)) {
            val row = weights[feature] ?: continue
            for (i in scores.indices) scores[i] += row[i]
        }
        var best = 0
        for (i in scores.indices) if (scores[i] > scores[best]) best = i
        val probabilities = softmax(scores)
        return Prediction(classes[best], probabilities[best], probabilities)
    }

    companion object {
        const val UNKNOWN = "unknown"

        fun load(text: String): CommandModel {
            var classes = emptyList<String>()
            var threshold = 1.0
            val aliases = HashMap<String, MutableList<String>>()
            val weights = HashMap<String, DoubleArray>()
            for (line in text.lineSequence()) {
                if (line.isBlank()) continue
                when {
                    line.startsWith("joyride-command-model") -> Unit
                    line.startsWith("classes ") ->
                        classes = line.removePrefix("classes ").trim().split(" ")
                    line.startsWith("threshold ") ->
                        threshold = line.removePrefix("threshold ").trim().toDouble()
                    line.startsWith("alias ") -> {
                        val rest = line.removePrefix("alias ").trim()
                        val cut = rest.indexOf(' ')
                        if (cut > 0) aliases.getOrPut(rest.substring(0, cut)) { ArrayList() }
                            .add(rest.substring(cut + 1))
                    }
                    else -> {
                        val parts = line.trim().split(" ")
                        if (parts.size != classes.size + 1) continue
                        val row = DoubleArray(classes.size)
                        for (i in classes.indices) row[i] = parts[i + 1].toDouble()
                        weights[parts[0]] = row
                    }
                }
            }
            require(classes.isNotEmpty()) { "command model has no classes" }
            return CommandModel(classes, threshold, aliases, weights)
        }

        /** Lowercase, strip Arabic diacritics, fold letter variants, drop punctuation. */
        fun normalize(text: String): String {
            val out = StringBuilder(text.length)
            var pendingSpace = false
            for (raw in text) {
                if (raw in '\u064B'..'\u065F' || raw == '\u0670') continue
                val ch = when (raw) {
                    '\u0623', '\u0625', '\u0622', '\u0671' -> '\u0627' // أ إ آ ٱ -> ا
                    '\u0649', '\u0626' -> '\u064A'                     // ى ئ -> ي
                    '\u0624' -> '\u0648'                               // ؤ -> و
                    '\u0629' -> '\u0647'                               // ة -> ه
                    '\u0640' -> continue                               // tatweel
                    else -> raw
                }
                if (ch.isLetterOrDigit()) {
                    if (pendingSpace && out.isNotEmpty()) out.append(' ')
                    pendingSpace = false
                    out.append(ch.lowercaseChar())
                } else {
                    pendingSpace = true
                }
            }
            return out.toString()
        }

        /** The feature set must match `features()` in tools/train_command_model.py. */
        fun features(text: String): Set<String> {
            val tokens = normalize(text).split(" ").filter { it.isNotEmpty() }
            val out = HashSet<String>(tokens.size * 8)
            for (t in tokens) out.add("w:$t")
            for (i in 1 until tokens.size) out.add("b:" + tokens[i - 1] + "_" + tokens[i])
            for (t in tokens) {
                val padded = "^" + t + "$"
                for (i in 0..padded.length - 3) out.add("c:" + padded.substring(i, i + 3))
            }
            return out
        }

        private fun softmax(scores: DoubleArray): DoubleArray {
            var max = scores[0]
            for (s in scores) if (s > max) max = s
            val out = DoubleArray(scores.size)
            var total = 0.0
            for (i in scores.indices) {
                out[i] = Math.exp(scores[i] - max)
                total += out[i]
            }
            for (i in out.indices) out[i] /= total
            return out
        }
    }
}
