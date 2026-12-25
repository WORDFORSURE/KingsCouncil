# KingsCouncil Project Roadmap

## Vision

KingsCouncil is an AI-assisted decision-making platform that simulates historical figures providing counsel on diverse topics. The system features:

- Historical counselors with distinct personas (Aurelius, Machiavelli, Churchill, etc.)
- Council debates where multiple advisors deliberate before responding
- Persistent memory across sessions
- Voice synthesis and character portraits
- Web search capability for fact-based deliberation
- Local-first architecture enabling offline use

## Milestones & Objectives

### Phase 1: Foundation (COMPLETED)
- [x] Backend server with SQLite database
- [x] Counselor management and unlocking system
- [x] Corpus ingestion from Gutenberg projects
- [x] Android app shell with Jetpack Compose UI

### Phase 2: Core AI Capabilities
- [x] Kokoro backend integration - 11/11 acceptance tests passed
- [ ] LLM counseling engine (Qwen3.5)
- [ ] Contextual retrieval and goal system
- [ ] Multi-counselor debate orchestration

### Phase 3: User Experience
- [ ] Kokoro voice playback with character-specific timbre
- [ ] Static character portraits for each counselor
- [ ] Active-speaker camera transitions (Android-only)
- [ ] Basic mouth animation layer
- [ ] Integrated audio/graphical Android experience

### Phase 4: Advanced Features
- [ ] Persistent memory across sessions
- [ ] Enhanced multi-counselor debates with turn-taking
- [ ] Real-time goal setting and tracking

## Dependencies & Constraints

**Local First:** No mandatory paid APIs; all data stored locally  
**Platform:** Android (Kotlin/Compose) + Python backend  
**AI Stack:** Kokoro-onnx v0.6.1, Qwen3.5 via Ollama  
**Database:** SQLite for sessions, embeddings; JSON for counselor state  

## Risk Assessment

- **Socket Access:** urllib WinError 10013 in gutenberg.py (network permissions)
- **Network Reliance:** External research optional; core functionality remains local
- **Platform Limitations:** Virtual framing and mouth animation implemented in Android UI; no physical camera required

**Next Decision Point:** Git checkpoint followed by Android Kokoro audio integration

