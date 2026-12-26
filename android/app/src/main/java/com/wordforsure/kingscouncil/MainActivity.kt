package com.wordforsure.kingscouncil

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.os.Bundle
import android.speech.RecognizerIntent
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
import kotlinx.coroutines.*
import com.wordforsure.kingscouncil.audio.KokoroPlaybackManager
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

@Composable
fun CouncilScreen() {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val defaultUrl = "http://" + "10.0.2.2" + ":8080"
    var serverUrl by remember { mutableStateOf(defaultUrl) }
    var roster by remember { mutableStateOf<List<Counselor>>(emptyList()) }
    var selectedSeats by remember { mutableStateOf(setOf("lincoln", "aurelius", "machiavelli")) }
    var chiefId by remember { mutableStateOf("christ") }
    var showChiefDialog by remember { mutableStateOf(false) }
    var bridgeMode by remember { mutableStateOf(false) }
    var useWeb by remember { mutableStateOf(false) }
    var autoSpeak by remember { mutableStateOf(false) }
    var plea by remember { mutableStateOf("") }
    var loading by remember { mutableStateOf(false) }
    var statusMsg by remember { mutableStateOf("Tap Sync to connect") }
    val transcript = remember { mutableStateListOf<CouncilTurn>() }

    val player = remember { KokoroPlaybackManager(context.applicationContext.cacheDir) }
    var playbackJob by remember { mutableStateOf<Job?>(null) }
    fun stopPlayback() { playbackJob?.cancel(); playbackJob = null }
    fun playTurns(turns: List<CouncilTurn>) {
        val playable = turns.filter { !it.speakerId.isNullOrBlank() }
        if (playable.isEmpty()) return
        stopPlayback()
        val url = serverUrl.trim()
        playbackJob = scope.launch {
            try {
                for (turn in playable) {
                    statusMsg = "Speaking: ${turn.speaker}"
                    player.speak(url, turn.reply, turn.speakerId)
                }
                statusMsg = "Playback complete"
            } catch (e: CancellationException) { throw e }
            catch (e: Exception) { statusMsg = "Audio error: ${e.message}" }
        }
    }
    DisposableEffect(player) { onDispose { playbackJob?.cancel() } }

    val voiceLauncher = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { res ->
        if (res.resultCode == Activity.RESULT_OK) {
            val spoken = res.data?.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)?.firstOrNull()
            if (!spoken.isNullOrBlank()) plea = spoken
        }
    }

    val permLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) {
            val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                putExtra(RecognizerIntent.EXTRA_LANGUAGE, Locale.getDefault())
                putExtra(RecognizerIntent.EXTRA_PROMPT, "Speak to your council")
            }
            runCatching { voiceLauncher.launch(intent) }.onFailure { statusMsg = "Speech recognizer unavailable on emulator" }
        } else {
            statusMsg = "Mic permission denied"
        }
    }

    if (showChiefDialog) {
        ChiefPickerDialog(
            roster = roster,
            onSelect = { chiefId = it; showChiefDialog = false },
            onDismiss = { showChiefDialog = false }
        )
    }

    Column(Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding().imePadding().padding(14.dp)) {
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

        LazyRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            if (selectedSeats.isNotEmpty()) {
                item {
                    AssistChip(
                        onClick = { selectedSeats = emptySet() },
                        label = { Text("Clear (${selectedSeats.size})") }
                    )
                }
            }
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
                    if (!autoSpeak) stopPlayback()
                    else transcript.lastOrNull()?.let { playTurns(listOf(it)) }
                },
                label = { Text(if (autoSpeak) "Voice: On" else "Voice: Off") }
            )
            AssistChip(onClick = { stopPlayback() }, label = { Text("Stop") })
            val chiefLabel = roster.find { it.id == chiefId }?.name ?: chiefId.ifEmpty { "None" }
            FilterChip(selected = chiefId.isNotEmpty(), onClick = { showChiefDialog = true }, label = { Text("Chief: $chiefLabel") })
        }

        LazyColumn(Modifier.weight(1f).fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            items(transcript) { turn ->
                Card(
                    modifier = Modifier.fillMaxWidth().clickable(enabled = !turn.speakerId.isNullOrBlank()) { playTurns(listOf(turn)) },
                    colors = CardDefaults.cardColors(containerColor = if (turn.isChief) MaterialTheme.colorScheme.primaryContainer else MaterialTheme.colorScheme.surfaceVariant)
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
            OutlinedTextField(value = plea, onValueChange = { plea = it }, placeholder = { Text("Plead your case...") }, modifier = Modifier.weight(1f))
            OutlinedButton(onClick = { permLauncher.launch(Manifest.permission.RECORD_AUDIO) }) { Text("Mic") }
            Button(
                enabled = !loading && plea.isNotBlank() && selectedSeats.isNotEmpty(),
                onClick = {
                    val q = plea.trim(); plea = ""; loading = true; stopPlayback()
                    transcript.add(CouncilTurn("Scotty", q))
                    scope.launch {
                        runCatching { CouncilApi.askCouncil(serverUrl.trim(), q, selectedSeats.toList(), chiefId, useWeb, "android-1") }
                            .onSuccess { turns ->
                                transcript.addAll(turns)
                                if (autoSpeak) playTurns(turns)
                            }
                            .onFailure { err -> transcript.add(CouncilTurn("System Error", err.message ?: "Failed")) }
                        loading = false
                    }
                }
            ) { Text(if (loading) "..." else "Ask") }
        }
    }
}
