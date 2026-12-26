package com.wordforsure.kingscouncil.audio

import android.media.MediaPlayer
import android.media.AudioAttributes
import kotlinx.coroutines.*
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException

class KokoroPlaybackManager(private val cacheDir: File) {
    suspend fun speak(baseUrl: String, text: String, counselorId: String? = null) {
        if (text.isBlank()) return
        val file = File.createTempFile("kokoro-", ".wav", cacheDir)
        try {
            withContext(Dispatchers.IO) {
                val conn = URL(baseUrl.trimEnd('/') + "/tts").openConnection() as HttpURLConnection
                try {
                    conn.requestMethod = "POST"
                    conn.doOutput = true
                    conn.connectTimeout = 10000
                    conn.readTimeout = 180000
                    conn.setRequestProperty("Content-Type", "application/json")
                    val payload = JSONObject().put("text", text)
                    if (counselorId != null) payload.put("counselor_id", counselorId)
                    val body = payload.toString().toByteArray(Charsets.UTF_8)
                    conn.outputStream.use { it.write(body) }
                    check(conn.responseCode == 200) { "TTS HTTP ${conn.responseCode}" }
                    conn.inputStream.use { input -> file.outputStream().use { input.copyTo(it) } }
                } finally { conn.disconnect() }
            }
            withContext(Dispatchers.Main) {
                val mp = MediaPlayer()
                try {
                    mp.setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
                    mp.setDataSource(file.absolutePath)
                    suspendCancellableCoroutine<Unit> { continuation ->
                        mp.setOnCompletionListener { if (continuation.isActive) continuation.resume(Unit) }
                        mp.setOnErrorListener { _, what, extra ->
                            if (continuation.isActive) continuation.resumeWithException(IllegalStateException("Playback error $what/$extra"))
                            true
                        }
                        mp.setOnPreparedListener { if (continuation.isActive) it.start() }
                        mp.prepareAsync()
                    }
                } finally { mp.release() }
            }
        } finally { file.delete() }
    }
}
