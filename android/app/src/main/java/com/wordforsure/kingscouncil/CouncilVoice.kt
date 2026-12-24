package com.wordforsure.kingscouncil

import android.speech.tts.TextToSpeech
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

fun speakTurn(tts: TextToSpeech?, speaker: String, text: String, flush: Boolean = false) {
    val engine = tts ?: return
    val lower = speaker.lowercase()
    val (pitch, rate) = when {
        "curie" in lower || "lovelace" in lower || "malala" in lower -> 1.22f to 1.0f
        "gandalf" in lower || "moses" in lower || "noah" in lower -> 0.80f to 0.90f
        "lincoln" in lower || "aurelius" in lower || "churchill" in lower -> 0.86f to 0.94f
        "elon" in lower || "napoleon" in lower -> 1.05f to 1.12f
        else -> 0.96f to 0.98f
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
