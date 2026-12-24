# KingsCouncil

A 100% open-source, self-hosted AI advisory council powered by local **Ollama** LLMs, **SQLite vector RAG**, multi-turn war-room debates, live on-demand web search, and a Kotlin/Jetpack Compose Android client.

Convene individual advisors, mix-and-match historical and literary figures, plead your case across multi-turn conversations, and receive a final synthesis from your chosen Chief of Staff—all running locally on your own hardware with zero recurring API fees.

## Mission Statement
**KingsCouncil** exists to make thoughtful, multi-perspective AI counsel **100% open-source, self-hosted, and free of recurring subscriptions**. Instead of relying on a single corporate model locked behind monthly paywalls, users own their hardware, their data, and their advisory table?convening voices from history, scripture, and literature grounded in their actual writings.

### Where Contributors Can Help
- **Voice & Audio:** Local Text-to-Speech integration (Piper / Kokoro) for distinct counselor voices and hands-free Android voice input.
- **Avatars & Animation:** Open-source Blender + lip-sync pipelines for animated counselor portraits on Android.
- **Expanded Corpora:** Public-domain book parsers, historical speeches, and custom counselor packs.
- **Android Polish:** Runtime permissions, Google Play Billing / unlock flows, and Tailscale remote connectivity.

## Features
- **Mix-and-Match Council Roster:** Consult counselors 1-on-1 or assemble a multi-seat war room (Abraham Lincoln, Niccolò Machiavelli, Marcus Aurelius, Winston Churchill, Moses, Paul the Apostle, Noah, Gandalf, Aragorn, Tom Bombadil, Elon Musk, plus custom user-imported figures).
- **Configurable Chief of Staff (`chief_id`):** Conclude council deliberations with a final synthesis from Jesus Christ (default) or choose any unlocked counselor from your roster as your Chief of Staff.
- **Grounded in Primary Writings (Local Vector RAG):** Uses local `nomic-embed-text` embeddings and SQLite cosine similarity so every counselor cites and reasons from their actual speeches, letters, scriptures, or texts.
- **Multi-Turn Memory & Personal Goals:** Persists session history (`sessions.db`) and active user goals/constraints (`goals.db`) locally so counselors remember ongoing context across follow-ups.
- **On-Demand Live Web Search:** Optional DuckDuckGo lookup grounds advice in current real-world facts without cloud API keys.
- **Dynamic Corpus & Project Gutenberg Importer:** Add new characters or ingest full public-domain books into SQLite vector databases with one command.
- **Android Companion App:** Native Kotlin + Jetpack Compose client with seat selection, counselor unlocking, live web toggle, and Chief of Staff synthesis cards.

## Architecture
- `backend/server.py` — Zero-dependency Python HTTP API (`GET /counselors`, `GET/POST /goals`, `POST /unlock`, `POST /corpus/import`, `POST /council/ask`).
- `backend/importer.py` — Chunking and `nomic-embed-text` SQLite vector indexing engine.
- `backend/gutenberg.py` — Public-domain Project Gutenberg downloader and cleaner.
- `backend/sessions.py` & `backend/tools.py` — Local SQLite conversation memory, goals store, and on-demand DuckDuckGo search.
- `corpus/` — Source texts for indexing.
- `android/` — Native Kotlin + Jetpack Compose Android client.

## Quick Start (Windows / Local Ollama)
1. **Install & start Ollama** with your preferred local models:
   ```powershell
   ollama pull qwen3.5:4b
   ollama pull nomic-embed-text
   ```
2. **Start the KingsCouncil backend server:**
   ```powershell
   python backend/server.py
   ```
3. **Optional — Bulk import public-domain books from Project Gutenberg:**
   ```powershell
   python backend/gutenberg.py
   ```
4. **Launch the Android app:** Open `android/` in Android Studio and run on an emulator (`http://10.0.2.2:8080`) or physical device over Wi-Fi/Tailscale.

## License
MIT
