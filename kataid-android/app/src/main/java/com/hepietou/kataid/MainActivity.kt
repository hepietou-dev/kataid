package com.hepietou.kataid

import android.content.Context
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.platform.LocalContext

enum class Screen { Home, Learn, Review, Wordbook, Stats, Settings }

class AppState(context: Context) {
    val progress = ProgressStore(context)
    val settings = Settings(context)
    val speaker = Speaker(context)
    val sfx = SfxPlayer()

    var tick by mutableStateOf(0)
        private set

    fun changed() {
        progress.save()
        tick++
    }
}

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        WordDb.load(applicationContext)
        enableEdgeToEdge()
        setContent {
            KataTheme {
                KataApp()
            }
        }
    }
}

@Composable
fun KataApp() {
    val context = LocalContext.current
    val state = remember { AppState(context.applicationContext) }
    DisposableEffect(state) {
        onDispose {
            state.speaker.shutdown()
            state.sfx.shutdown()
        }
    }
    var screen by remember { mutableStateOf(Screen.Home) }
    when (screen) {
        Screen.Home -> HomeScreen(state) { screen = it }
        Screen.Learn -> QuizScreen(state, QuizMode.LEARN) { screen = Screen.Home }
        Screen.Review -> QuizScreen(state, QuizMode.REVIEW) { screen = Screen.Home }
        Screen.Wordbook -> WordbookScreen(state) { screen = Screen.Home }
        Screen.Stats -> StatsScreen(state) { screen = Screen.Home }
        Screen.Settings -> SettingsScreen(state) { screen = Screen.Home }
    }
}
