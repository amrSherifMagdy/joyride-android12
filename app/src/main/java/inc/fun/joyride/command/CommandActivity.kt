package inc.`fun`.joyride.command

import android.graphics.Color
import android.graphics.Typeface
import android.os.Bundle
import android.text.InputType
import android.view.Gravity
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.view.ViewGroup.LayoutParams.WRAP_CONTENT
import android.view.inputmethod.EditorInfo
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import androidx.activity.ComponentActivity
import inc.`fun`.joyride.R

/**
 * Prototype screen for the offline command model: type a command, Joyride opens
 * the app. It is deliberately separate from the ChatGPT sign-in flow and works
 * with no account and no network.
 *
 * What it can do: open one of the allowlisted apps in [CommandApp] after an
 * explicit typed command. What it cannot do: read the screen, use
 * accessibility, sign in anywhere, run a workflow, or send anything off the
 * phone.
 */
class CommandActivity : ComponentActivity() {
    private lateinit var apps: AndroidApps
    private lateinit var router: CommandRouter
    private lateinit var input: EditText
    private lateinit var result: TextView

    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        val model = CommandModel.load(assets.open("command_model.txt").bufferedReader().use { it.readText() })
        apps = AndroidApps(this)
        router = CommandRouter(model) { apps.isInstalled(it) }

        val pad = (16 * resources.displayMetrics.density).toInt()
        val column = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(pad, pad * 2, pad, pad * 2)
        }

        column.addView(title(getString(R.string.command_title)))
        column.addView(body(getString(R.string.command_note)))

        input = EditText(this).apply {
            hint = getString(R.string.command_hint)
            setTextColor(Color.WHITE)
            setHintTextColor(Color.parseColor("#8A8A8A"))
            inputType = InputType.TYPE_CLASS_TEXT
            imeOptions = EditorInfo.IME_ACTION_GO
            maxLines = 1
            setSingleLine(true)
            setOnEditorActionListener { _, action, _ ->
                if (action == EditorInfo.IME_ACTION_GO) {
                    submit()
                    true
                } else false
            }
        }
        column.addView(input, MATCH_PARENT, WRAP_CONTENT)

        val send = Button(this).apply {
            text = getString(R.string.command_send)
            isAllCaps = false
            setOnClickListener { submit() }
        }
        column.addView(send, MATCH_PARENT, WRAP_CONTENT)

        result = body("").apply { accessibilityLiveRegion = TextView.ACCESSIBILITY_LIVE_REGION_POLITE }
        column.addView(result)

        column.addView(body(getString(R.string.command_examples)))
        column.addView(body(CommandApp.entries.joinToString(" · ") { it.displayName }))

        setContentView(ScrollView(this).apply { addView(column, MATCH_PARENT, WRAP_CONTENT) })
    }

    private fun submit() {
        val text = input.text.toString()
        when (val outcome = router.route(text)) {
            is CommandOutcome.Launch -> {
                result.text = if (apps.open(outcome.app))
                    getString(R.string.command_opening, outcome.app.displayName)
                else getString(R.string.command_missing, outcome.app.displayName)
            }
            is CommandOutcome.NotInstalled ->
                result.text = getString(R.string.command_missing, outcome.app.displayName)
            is CommandOutcome.NotUnderstood ->
                result.text = getString(R.string.command_not_understood)
        }
    }

    private fun title(text: String) = TextView(this).apply {
        this.text = text
        setTextColor(Color.WHITE)
        textSize = 24f
        typeface = Typeface.create(Typeface.DEFAULT, 600, false)
        setPadding(0, 0, 0, (8 * resources.displayMetrics.density).toInt())
    }

    private fun body(text: String) = TextView(this).apply {
        this.text = text
        setTextColor(Color.parseColor("#C8C8C8"))
        textSize = 15f
        gravity = Gravity.START
        setPadding(0, (6 * resources.displayMetrics.density).toInt(), 0, (6 * resources.displayMetrics.density).toInt())
    }
}
