package com.wordforsure.kingscouncil

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

data class Counselor(
    val id: String,
    val name: String,
    val era: String,
    val unlocked: Boolean
)

data class CouncilTurn(
    val speaker: String,
    val reply: String,
    val isChief: Boolean = false,
    val speakerId: String? = null
)

object CouncilApi {
    suspend fun fetchCounselors(baseUrl: String): List<Counselor> = withContext(Dispatchers.IO) {
        val conn = URL("$baseUrl/counselors").openConnection() as HttpURLConnection
        conn.connectTimeout = 8000
        val text = conn.inputStream.bufferedReader().readText()
        val arr = JSONArray(text)
        (0 until arr.length()).map { i ->
            val o = arr.getJSONObject(i)
            Counselor(o.getString("id"), o.getString("name"), o.optString("era", ""), o.optBoolean("unlocked", true))
        }
    }

    suspend fun unlock(baseUrl: String, id: String) = withContext(Dispatchers.IO) {
        postJson("$baseUrl/unlock", JSONObject().put("id", id))
    }

    suspend fun askCouncil(
        baseUrl: String,
        question: String,
        seats: List<String>,
        chiefId: String,
        useWeb: Boolean,
        sessionId: String
    ): List<CouncilTurn> = withContext(Dispatchers.IO) {
        val body = JSONObject()
            .put("question", question)
            .put("seats", JSONArray(seats))
            .put("chief_id", chiefId)
            .put("include_chief", chiefId.isNotBlank())
            .put("web_search", useWeb)
            .put("session_id", sessionId)
        val res = JSONObject(postJson("$baseUrl/council/ask", body))
        val out = mutableListOf<CouncilTurn>()
        val arr = res.getJSONArray("responses")
        for (i in 0 until arr.length()) {
            val item = arr.getJSONObject(i)
            out.add(CouncilTurn(item.getString("name"), item.getString("reply"), speakerId = item.getString("id")))
        }
        if (!res.isNull("chief_of_staff")) {
            val chief = res.getJSONObject("chief_of_staff")
            out.add(CouncilTurn(chief.getString("name"), chief.getString("reply"), isChief = true, speakerId = chief.getString("id")))
        }
        out
    }

    private fun postJson(urlStr: String, payload: JSONObject): String {
        val conn = (URL(urlStr).openConnection() as HttpURLConnection).apply {
            requestMethod = "POST"
            doOutput = true
            connectTimeout = 10000
            readTimeout = 180000
            setRequestProperty("Content-Type", "application/json")
        }
        conn.outputStream.use { it.write(payload.toString().toByteArray(Charsets.UTF_8)) }
        return conn.inputStream.bufferedReader().readText()
    }
}
