package com.wordforsure.kingscouncil

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.launch

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { MaterialTheme(colorScheme = darkColorScheme()) { CouncilScreen() } }
    }
}

@Composable
fun CouncilScreen() {
    val scope = rememberCoroutineScope()
    var serverUrl by remember { mutableStateOf("http://10.0.2.2" + ":8080") }
    var roster by remember { mutableStateOf<List<Counselor>>(emptyList()) }
    var selectedSeats by remember { mutableStateOf(setOf("lincoln", "aurelius", "machiavelli")) }
    var chiefId by remember { mutableStateOf("christ") }
    var useWeb by remember { mutableStateOf(false) }
    var plea by remember { mutableStateOf("") }
    var loading by remember { mutableStateOf(false) }
    var statusMsg by remember { mutableStateOf("Tap Sync Roster to connect") }
    val transcript = remember { mutableStateListOf<CouncilTurn>() }

    Column(Modifier.fillMaxSize().padding(14.dp)) {
        Text("King's Council", style = MaterialTheme.typography.headlineSmall)
        Spacer(Modifier.height(6.dp))
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedTextField(
                value = serverUrl,
                onValueChange = { serverUrl = it },
                label = { Text("Server URL (10.0.2.2 = Emulator, or Tailscale IP)") },
                modifier = Modifier.weight(1f),
                singleLine = true
            )
            Button(onClick = {
                scope.launch {
                    runCatching { CouncilApi.fetchCounselors(serverUrl) }
                        .onSuccess { roster = it; statusMsg = "Connected (${it.size} counselors)" }
                        .onFailure { statusMsg = "Error: ${it.message}" }
                }
            }) { Text("Sync") }
        }
        Text(statusMsg, style = MaterialTheme.typography.labelSmall)
        Spacer(Modifier.height(8.dp))

        Text("Council Seats (Tap to toggle / unlock):", style = MaterialTheme.typography.labelMedium)
        LazyRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            items(roster.filter { it.id != "christ" }) { c ->
                val active = c.id in selectedSeats
                FilterChip(
                    selected = active && c.unlocked,
                    onClick = {
                        if (!c.unlocked) {
                            scope.launch {
                                CouncilApi.unlock(serverUrl, c.id)
                                roster = CouncilApi.fetchCounselors(serverUrl)
                            }
                        } else {
                            selectedSeats = if (active) selectedSeats - c.id else selectedSeats + c.id
                        }
                    },
                    label = { Text(if (c.unlocked) c.name else "Unlock: ${c.name}") }
                )
            }
        }

        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            FilterChip(selected = useWeb, onClick = { useWeb = !useWeb }, label = { Text("Live Web Search") })
            FilterChip(
                selected = chiefId == "christ",
                onClick = { chiefId = if (chiefId == "christ") "" else "christ" },
                label = { Text("Chief: ${chiefId.ifEmpty { "None" }}") }
            )
        }

        LazyColumn(Modifier.weight(1f).fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            items(transcript) { turn ->
                Card(colors = CardDefaults.cardColors(
                    containerColor = if (turn.isChief) MaterialTheme.colorScheme.primaryContainer else MaterialTheme.colorScheme.surfaceVariant
                )) {
                    Column(Modifier.padding(12.dp)) {
                        Text(turn.speaker, style = MaterialTheme.typography.titleSmall)
                        Spacer(Modifier.height(4.dp))
                        Text(turn.reply, style = MaterialTheme.typography.bodyMedium)
                    }
                }
            }
        }

        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedTextField(
                value = plea,
                onValueChange = { plea = it },
                placeholder = { Text("Plead your case to the council...") },
                modifier = Modifier.weight(1f)
            )
            Button(
                enabled = !loading && plea.isNotBlank() && selectedSeats.isNotEmpty(),
                onClick = {
                    val q = plea.trim()
                    plea = ""
                    loading = true
                    transcript.add(CouncilTurn("Scotty", q))
                    scope.launch {
                        runCatching {
                            CouncilApi.askCouncil(serverUrl, q, selectedSeats.toList(), chiefId, useWeb, "android-1")
                        }.onSuccess { turns ->
                            transcript.addAll(turns)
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
