package com.hepietou.kataid

import android.content.Context
import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioTrack
import androidx.compose.runtime.mutableStateOf
import com.k2fsa.sherpa.onnx.OfflineTts
import com.k2fsa.sherpa.onnx.OfflineTtsConfig
import com.k2fsa.sherpa.onnx.OfflineTtsModelConfig
import com.k2fsa.sherpa.onnx.OfflineTtsVitsModelConfig
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import java.io.File

/** Offline Indonesian speech from the Piper voice bundled in assets/tts. */
class Speaker(context: Context) {

    private val appContext = context.applicationContext
    private val assets = appContext.assets
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    private var tts: OfflineTts? = null
    private var track: AudioTrack? = null

    var ready = mutableStateOf(false)
        private set

    var failed = mutableStateOf(false)
        private set

    init {
        scope.launch {
            try {
                val vits = OfflineTtsVitsModelConfig(
                    model = "tts/model.onnx",
                    tokens = "tts/tokens.txt",
                    dataDir = prepareDataDir(),
                    lexicon = "",
                    dictDir = ""
                )
                val model = OfflineTtsModelConfig(
                    vits = vits,
                    numThreads = 2,
                    debug = false,
                    provider = "cpu"
                )
                tts = OfflineTts(
                    assetManager = assets,
                    config = OfflineTtsConfig(model = model, maxNumSentences = 1)
                )
                ready.value = true
            } catch (_: Exception) {
                failed.value = true
            }
        }
    }

    // espeak-ng opens its data directory with plain file I/O, so the assets copy
    // has to be unpacked onto the file system first.
    private fun prepareDataDir(): String {
        val dir = File(appContext.filesDir, "tts/espeak-ng-data")
        if (!File(dir, "phontab").exists()) copyAssets("tts/espeak-ng-data", dir)
        return dir.absolutePath
    }

    private fun copyAssets(assetPath: String, dest: File) {
        val children = assets.list(assetPath)
        if (children.isNullOrEmpty()) {
            dest.parentFile?.mkdirs()
            assets.open(assetPath).use { input ->
                dest.outputStream().use { output -> input.copyTo(output) }
            }
            return
        }
        dest.mkdirs()
        for (child in children) copyAssets("$assetPath/$child", File(dest, child))
    }

    fun speak(text: String) {
        if (!ready.value || text.isBlank()) return
        scope.launch {
            try {
                val audio = tts?.generate(text, 0, 1.0f) ?: return@launch
                if (audio.samples.isEmpty()) return@launch
                play(audio.samples, audio.sampleRate)
            } catch (_: Exception) {
                failed.value = true
            }
        }
    }

    private fun play(samples: FloatArray, sampleRate: Int) {
        track?.let {
            it.stop()
            it.release()
        }
        val t = AudioTrack.Builder()
            .setAudioAttributes(
                AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                    .build()
            )
            .setAudioFormat(
                AudioFormat.Builder()
                    .setEncoding(AudioFormat.ENCODING_PCM_FLOAT)
                    .setSampleRate(sampleRate)
                    .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                    .build()
            )
            .setBufferSizeInBytes(samples.size * 4)
            .setTransferMode(AudioTrack.MODE_STATIC)
            .build()
        t.write(samples, 0, samples.size, AudioTrack.WRITE_BLOCKING)
        t.play()
        track = t
    }

    fun shutdown() {
        track?.let {
            it.stop()
            it.release()
        }
        track = null
        tts?.free()
        tts = null
        ready.value = false
    }
}
