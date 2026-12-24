package com.wordforsure.kingscouncil

import android.app.Activity
import android.content.Intent
import android.os.Bundle
import android.speech.RecognizerIntent
import android.speech.tts.TextToSpeech
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.launch
import java.util.Locale

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            MaterialTheme(colorScheme = darkColorScheme()) {
                Surface(modifier = Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
                    CouncilScreen()
                }
            }
        }
    }
}

private fun speakTurn(tts: TextToSpeech?, speaker: String, text: String, flush: Boolean = false) {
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
    engine.speak("$speaker says: $text", mode, null, speaker + System.nanoTime())
}

@Composable
fun CouncilScreen() {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val defaultUrl = "http://" + "10.0.2.2" + ":8080"
    var serverUrl by remember { mutableStateOf(defaultUrl) }
    var roster by remember { mutableStateOf<List<Counselor>>(emptyList()) }
    var selectedSeats by remember { mutableStateOf(setOf("lincoln", "aurelius", "machiavelli")) }
    var chiefId by remember { mutableStateOf("christ") }
    var chiefMenuOpen by remember { mutableStateOf(false) }
    var bridgeMode by remember { mutableStateOf(false) }
    var useWeb by remember { mutableStateOf(false) }
    var autoSpeak by remember { mutableStateOf(false) }
    var plea by remember { mutableStateOf("") }
    var loading by remember { mutableStateOf(false) }
    var statusMsg by remember { mutableStateOf("Tap Sync to connect") }
    val transcript = remember { mutableStateListOf<CouncilTurn>() }

    var tts by remember { mutableStateOf<TextToSpeech?>(null) }
    DisposableEffect(context) {
        var engine: TextToSpeech? = null
        engine = TextToSpeech(context) { status ->
            if (status == TextToSpeech.SUCCESS) {
                engine?.language = Locale.US
                tts = engine
            }
        }
        onDispose { engine?.stop(); engine?.shutdown() }
    }

    val voiceLauncher = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { res ->
        if (res.resultCode == Activity.RESULT_OK) {
            val spoken = res.data?.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)?.firstOrNull()
            if (!spoken.isNullOrBlank()) plea = spoken
        }
    }

    Column(
        Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding().imePadding().padding(14.dp)
    ) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
            Text(if (bridgeMode) "Starship Bridge" else "King's Council", style = MaterialTheme.typography.headlineSmall)
            FilterChip(selected = bridgeMode, onClick = { bridgeMode = !bridgeMode }, label = { Text(if (bridgeMode) "Bridge" else "Council") })
        }
        Spacer(Modifier.height(6.dp))
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
            OutlinedTextField(value = serverUrl, onValueChange = { serverUrl = it }, label = { Text("Server URL") }, modifier = Modifier.weight(1f), singleLine = true)
            Button(onClick = {
                scope.launch {
                    statusMsg = "Connecting..."
                    runCatching { CouncilApi.fetchCounselors(serverUrl.trim()) }
                        .onSuccess { roster = it; statusMsg = "Connected (${it.size} counselors)" }
                        .onFailure { statusMsg = "Error: ${it.message}" }
                }
            }) { Text("Sync") }
        }
        Text(statusMsg, style = MaterialTheme.typography.labelSmall)
        Spacer(Modifier.height(6.dp))

        Text(if (bridgeMode) "Senior Staff Seats:" else "Council Seats (Tap to toggle / unlock):", style = MaterialTheme.typography.labelMedium)
        LazyRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            items(roster) { c ->
                val active = c.id in selectedSeats
                FilterChip(
                    selected = active && c.unlocked,
                    onClick = {
                        if (!c.unlocked) {
                            scope.launch {
                                CouncilApi.unlock(serverUrl.trim(), c.id)
                                roster = CouncilApi.fetchCounselors(serverUrl.trim())
                            }
                        } else {
                            selectedSeats = if (active) selectedSeats - c.id else selectedSeats + c.id
                        }
                    },
                    label = { Text(if (c.unlocked) c.name else "Unlock: ${c.name}") }
                )
            }
        }

        Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
            FilterChip(selected = useWeb, onClick = { useWeb = !useWeb }, label = { Text("Web") })
            FilterChip(
                selected = autoSpeak,
                onClick = {
                    autoSpeak = !autoSpeak
                    if (!autoSpeak) tts?.stop()
                },
                label = { Text(if (autoSpeak) "Voice: Auto" else "Voice: Off") }
            )
            Box {
                val chiefLabel = roster.find { it.id == chiefId }?.name ?: chiefId.ifEmpty { "None" }
                FilterChip(selected = chiefId.isNotEmpty(), onClick = { chiefMenuOpen = true }, label = { Text("Chief: $chiefLabel") })
                DropdownMenu(expanded = chiefMenuOpen, onDismissRequest = { chiefMenuOpen = false }) {
                    DropdownMenuItem(text = { Text("None (No Chief)") }, onClick = { chiefId = ""; chiefMenuOpen = false })
                    roster.filter { it.unlocked }.forEach { c ->
                        DropdownMenuItem(text = { Text(c.name) }, onClick = { chiefId = c.id; chiefMenuOpen = false })
                    }
                }
            }
        }

        LazyColumn(Modifier.weight(1f).fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            items(transcript) { turn ->
                Card(
                    modifier = Modifier.fillMaxWidth().clickable { speakTurn(tts, turn.speaker, turn.reply, flush = true) },
                    colors = CardDefaults.cardColors(
                        containerColor = if (turn.isChief) MaterialTheme.colorScheme.primaryContainer else MaterialTheme.colorScheme.surfaceVariant
                    )
                ) {
                    Column(Modifier.padding(12.dp)) {
                        Text(turn.speaker, style = MaterialTheme.typography.titleSmall)
                        Spacer(Modifier.height(4.dp))
                        Text(turn.reply, style = MaterialTheme.typography.bodyMedium)
                    }
                }
            }
        }

        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
            OutlinedTextField(
                value = plea,
                onValueChange = { plea = it },
                placeholder = { Text(if (bridgeMode) "Captain's orders or dilemma..." else "Plead your case...") },
                modifier = Modifier.weight(1f)
            )
            OutlinedButton(onClick = {
                val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                    putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                    putExtra(RecognizerIntent.EXTRA_LANGUAGE, Locale.getDefault())
                    putExtra(RecognizerIntent.EXTRA_PROMPT, "Speak to your council")
                }
                runCatching { voiceLauncher.launch(intent) }
            }) { Text("Mic") }
            Button(
                enabled = !loading && plea.isNotBlank() && selectedSeats.isNotEmpty(),
                onClick = {
                    val q = plea.trim()
                    plea = ""
                    loading = true
                    tts?.stop()
                    transcript.add(CouncilTurn("Scotty", q))
                    scope.launch {
                        runCatching {
                            CouncilApi.askCouncil(serverUrl.trim(), q, selectedSeats.toList(), chiefId, useWeb, "android-1")
                        }.onSuccess { turns ->
Use code with caution.
transcript.addAll(turns)
if (autoSpeak) {
turns.forEachIndexed { idx, t -> speakTurn(tts, t.speaker, t.reply, flush = idx == 0) }
}
}.onFailure { err ->
transcript.add(CouncilTurn("System Error", err.message ?: "Failed"))
}
loading = false
}
}
) { Text(if (loading) "..." else "Ask") }
}
}
}
