# Integrasi pola DeepCode ke Acenvers-AI

Ringkasan perubahan pada repo ini, hasil adaptasi lima pola dari DeepCode
(HKU, MIT license) ke arsitektur Acenvers-AI yang sudah ada. Semua perubahan
bersifat **aditif dan backward-compatible** — jika env var baru tidak diisi,
perilaku lama tetap berjalan persis seperti sebelumnya.

## Ronde 2 — modul algoritmik non-LLM tambahan

Tiga modul tambahan, diadaptasi dari bagian DeepCode yang murni deterministik
(bukan LLM-powered): `core/agent_runtime/pruner.py`,
`core/agent_runtime/repeat_guard.py`, `core/agent_runtime/token_meter.py`.

| File baru | Untuk apa |
|---|---|
| `app/context/pruner.py` | Model-free middle-pruning: memotong bagian tengah item evidence/catalog yang kepanjangan (simpan head+tail), dijalankan otomatis di `ContextEngine.build()` |
| `app/agent/repeat_guard.py` | Deteksi loop advisory di investigation loop orchestrator — kalau 2 iterasi berturut-turut gagal verifikasi dengan alasan persis sama, suntik `loop_guidance` ke payload berikutnya |
| `app/observability/token_meter.py` | Estimasi token heuristik (4 char/token) untuk seluruh payload `base_context`, publish event `model.context_size` ke bus tiap iterasi |

**File yang diedit (ronde 2):**
- `app/context/engine.py` — `ContextBundle.build()` sekarang prune evidence/graph/research/methods/acenvers items sebelum dikembalikan.
- `app/orchestration/engine.py` — loop iterasi sekarang: (1) cek token budget tiap iterasi lewat `check_budget()`, (2) jalankan `RepeatGuard` setelah retry gagal, suntik `loop_guidance` ke `base_context` untuk iterasi berikutnya.
- `app/gateway/openai_compatible.py`, `app/gateway/anthropic_provider.py` — tambah field `loop_guidance` ke payload user yang dikirim ke model (sebelumnya di-set di context tapi tidak pernah dibaca provider).
- `app/core/settings.py` — 1 field baru: `context_token_budget: int = 24000` (bisa diubah lewat `NUSEC_AI_CONTEXT_TOKEN_BUDGET`).

Semua tetap aditif — kalau tidak ada yang over-budget atau tidak ada repeat, perilaku sama seperti sebelumnya (cuma tambahan trace event).

## File baru (ronde 1)

| File | Untuk apa |
|---|---|
| `app/observability/bus.py` | Event bus in-process (publish/subscribe) untuk audit trail |
| `app/security/approval_gate.py` | Workflow approval stateful (pending → approved/denied) di atas `app/tools/policy.py` yang sudah ada |
| `app/gateway/anthropic_provider.py` | Provider native Anthropic Messages API (implementasi kedua dari protokol `ModelProvider`) |
| `app/gateway/provider_registry.py` | Registry multi-provider dengan fallback otomatis antar provider |
| `app/tools/mcp_client.py` | Klien MCP read-only, **tier PUBLIC only**, untuk sumber riset tambahan (masih scaffold — transport belum diimplementasi) |
| `app/execution/sandbox.py` | Sandbox tervalidasi-approval untuk `prepare_change`/`verify_change` (masih scaffold — runner isolasi belum diimplementasi) |

## File yang diedit

- `app/traces/models.py` — dijadikan skema kanonik (sebelumnya ada duplikasi
  `AITrace`/`TraceEvent` yang berbeda field antara `models.py` dan
  `replay.py`, dan `store.py` ternyata mengimpor dari `replay.py`, bukan
  `models.py`). `AITrace.add()` sekarang otomatis publish ke observability
  bus.
- `app/traces/replay.py` — sebelumnya cuma berisi model duplikat (tidak ada
  logika replay sama sekali walau namanya `replay.py`). Sekarang berisi
  fungsi `replay()` sungguhan yang merekonstruksi timeline trace yang bisa
  dibaca manusia. `AITrace`/`TraceEvent` di-re-export dari sini demi
  backward compatibility.
- `app/traces/store.py` — impor `AITrace` diperbaiki ke `app.traces.models`.
- `app/orchestration/engine.py` — 1 baris impor diperbaiki (`app.traces.replay`
  → `app.traces.models`); tidak ada perubahan logika lain.
- `app/core/settings.py` — 3 field baru: `anthropic_api_key`,
  `anthropic_model`, `anthropic_base_url` (default kosong, tidak memengaruhi
  `validate_runtime()` yang sudah ada).
- `app/gateway/router.py` — `ModelRouter` sekarang juga membangun
  `ProviderRegistry`; jika registry kosong (tidak ada provider baru
  dikonfigurasi), perilaku persis sama seperti sebelumnya.

## Env var baru (opsional)

```
NUSEC_AI_ANTHROPIC_API_KEY=
NUSEC_AI_ANTHROPIC_MODEL=        # contoh: claude-sonnet-5
NUSEC_AI_ANTHROPIC_BASE_URL=     # opsional, default https://api.anthropic.com
```

## Yang TIDAK diambil dari DeepCode

`agent_runtime/goal_runtime`, `workflow_service`, `skill_service`, `desktop/`,
`website/` — itu infrastruktur IDE/session-management generik untuk coding
agent, tidak relevan untuk Acenvers-AI dan hanya akan membengkakkan codebase.

## Batasan jujur / yang masih perlu dikerjakan

1. **Belum dites jalan.** Environment saya tidak punya akses jaringan untuk
   `pip install`, jadi validasi yang saya lakukan cuma `ast.parse` (cek
   sintaks) di 12 file yang disentuh — semua lolos. Jalankan test suite
   (`pytest`) dan smoke-test `/health` + `/v1/chat` sebelum deploy.
2. **`mcp_client.py`**: `MCPTransport` sengaja dibiarkan sebagai `Protocol`
   kosong. Belum ada implementasi HTTP/stdio nyata ke server MCP manapun.
   Tidak ada server yang ter-allowlist secara default (`mcp_research_client
   = MCPResearchClient(servers={})`).
3. **`sandbox.py`**: `SandboxRunner` juga `Protocol` kosong — belum ada
   backend isolasi (container/subprocess jail) nyata. `sandbox =
   BoundedSandbox(runner=None)` akan raise `SandboxNotConfigured` sampai
   diisi backend sungguhan.
4. **`approval_gate.py`** dan **`traces/store.py`** masih in-memory
   (hilang saat restart proses) — sama seperti `TraceStore` yang sudah ada
   sebelumnya. Perlu adapter persistence (Core-backed atau tabel database)
   sebelum diandalkan lintas restart.
5. Belum ada endpoint FastAPI baru untuk approval gate (misal
   `POST /v1/approvals/{id}/decide`) atau replay (`GET /v1/traces/{id}/replay`)
   — modul-modulnya siap dipakai, tapi belum di-expose lewat `app/main.py`.
   Sengaja tidak saya tambahkan tanpa diminta karena itu mengubah permukaan
   API publik.
