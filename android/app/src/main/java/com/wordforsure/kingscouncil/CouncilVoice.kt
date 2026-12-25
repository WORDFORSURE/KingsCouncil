package com.wordforsure.kingscouncil

import android.speech.tts.TextToSpeech
import android.speech.tts.Voice
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import java.util.Locale

fun speakTurn(tts: TextToSpeech?, speaker: String, text: String, flush: Boolean = false) {
    val engine = tts ?: return
    val lower = speaker.lowercase()
    val isFemale = "curie" in lower || "lovelace" in lower || "malala" in lower

    val enVoices = engine.voices?.filter { it.locale.language == "en" && !it.isNetworkConnectionRequired }.orEmpty()
    val maleCandidates = enVoices.filter { v ->
        val n = v.name.lowercase()
        "iom" in n || "tpd" in n || "iol" in n || "male" in n || "#male" in n
    }
    val femaleCandidates = enVoices.filter { v ->
        val n = v.name.lowercase()
        "sfg" in n || "tpf" in n || "iog" in n || "female" in n || "#female" in n
    }

    val chosen: Voice? = if (isFemale) {
        femaleCandidates.firstOrNull()
    } else {
        val pool = maleCandidates.ifEmpty { enVoices }
        if (pool.isNotEmpty()) pool[Math.abs(speaker.hashCode()) % pool.size] else null
    }
    if (chosen != null) engine.voice = chosen else engine.language = Locale.US

    val (pitch, rate) = when {
        isFemale -> 1.08f to 1.0f
        "gandalf" in lower || "moses" in lower || "noah" in lower -> 0.72f to 0.88f
        "lincoln" in lower || "aurelius" in lower || "churchill" in lower -> 0.78f to 0.92f
        "elon" in lower || "napoleon" in lower -> 0.92f to 1.08f
        else -> 0.82f to 0.95f
    }
    engine.setPitch(pitch)
    engine.setSpeechRate(rate)
    val mode = if (flush) TextToSpeech.QUEUE_FLUSH else TextToSpeech.QUEUE_ADD
    engine.speak("$speaker: $text", mode, null, speaker + System.nanoTime())
}

@Composable
fun ChiefPickerDialog(roster: List<Counselor>, onSelect: (String) -> Unit, onDismiss: () -> Unit) {
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Select Chief of Staff") },
        text = {
            LazyColumn(modifier = Modifier.heightIn(max = 360.dp)) {
                item {
                    TextButton(onClick = { onSelect("") }, modifier = Modifier.fillMaxWidth()) {
                        Text("None (No Chief of Staff)", modifier = Modifier.fillMaxWidth())
                    }
                }
                items(roster.filter { it.unlocked }) { c ->
                    TextButton(onClick = { onSelect(c.id) }, modifier = Modifier.fillMaxWidth()) {
                        Text("${c.name} (${c.era})", modifier = Modifier.fillMaxWidth())
                    }
                }
            }
        },
        confirmButton = { TextButton(onClick = onDismiss) { Text("Close") } }
    )
}
