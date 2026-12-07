package com.hepietou.kataid

import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioTrack
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlin.math.PI
import kotlin.math.exp
import kotlin.math.sin

enum class Sfx { CLICK, CORRECT, WRONG, DONE }

/** Short synthesized cues so the app needs no extra audio assets. */
class SfxPlayer {

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private val pcm = HashMap<Sfx, ShortArray>()
    private var current: AudioTrack? = null

    fun play(kind: Sfx) {
        val data = pcm.getOrPut(kind) { synthesize(kind) }
        scope.launch {
            try {
                current?.let {
                    it.stop()
                    it.release()
                }
                val track = AudioTrack.Builder()
                    .setAudioAttributes(
                        AudioAttributes.Builder()
                            .setUsage(AudioAttributes.USAGE_ASSISTANCE_SONIFICATION)
                            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                            .build()
                    )
                    .setAudioFormat(
                        AudioFormat.Builder()
                            .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                            .setSampleRate(SAMPLE_RATE)
                            .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                            .build()
                    )
                    .setBufferSizeInBytes(data.size * 2)
                    .setTransferMode(AudioTrack.MODE_STATIC)
                    .build()
                track.write(data, 0, data.size)
                track.play()
                current = track
                delay(700)
                if (current === track) current = null
                track.stop()
                track.release()
            } catch (_: Exception) {
                // 音效失败不应影响答题
            }
        }
    }

    fun shutdown() {
        current?.let {
            runCatching { it.stop() }
            runCatching { it.release() }
        }
        current = null
    }

    private fun synthesize(kind: Sfx): ShortArray {
        val tones = when (kind) {
            Sfx.CLICK -> listOf(Tone(1500.0, 35))
            Sfx.CORRECT -> listOf(Tone(880.0, 90), Tone(1320.0, 170))
            Sfx.WRONG -> listOf(Tone(196.0, 120), Tone(155.0, 200))
            Sfx.DONE -> listOf(Tone(660.0, 90), Tone(880.0, 90), Tone(1320.0, 220))
        }
        val total = tones.sumOf { it.ms }
        val out = ShortArray(total * SAMPLE_RATE / 1000)
        var offset = 0
        for (tone in tones) {
            val n = tone.ms * SAMPLE_RATE / 1000
            for (i in 0 until n) {
                val t = i.toDouble() / SAMPLE_RATE
                val env = exp(-5.0 * i / n) * minOf(1.0, i / (SAMPLE_RATE * 0.004))
                val wave = if (kind == Sfx.WRONG) {
                    sin(2 * PI * tone.hz * t) + 0.5 * sin(2 * PI * tone.hz * 2 * t)
                } else {
                    sin(2 * PI * tone.hz * t)
                }
                val v = (wave * env * 0.32 * Short.MAX_VALUE).toInt()
                out[offset + i] = v.coerceIn(Short.MIN_VALUE.toInt(), Short.MAX_VALUE.toInt()).toShort()
            }
            offset += n
        }
        return out
    }

    private data class Tone(val hz: Double, val ms: Int)

    private companion object {
        const val SAMPLE_RATE = 22050
    }
}
