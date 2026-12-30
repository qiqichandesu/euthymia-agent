// Euthymia — Door II "The Toy Factory" (Advent of 0G)
// Chat CLI kecil: bisa dibuka, diajak bicara, ditutup, dibuka lagi.
// Setiap turn tercatat di data/log.jsonl (satu baris JSON per turn).
//
// Cara jalan (nanti, sesudah Qiqizein menyetujui isi pesannya):
//   OG_API_KEY=... node --experimental-strip-types chat.ts
// Uji kering tanpa jaringan dan tanpa key:
//   node --experimental-strip-types chat.ts --dry-run
//
// Key tidak pernah ditulis di berkas ini, log, atau chat.

import { appendFileSync, mkdirSync } from "node:fs";
import { createInterface } from "node:readline";

const MODEL = "0gm-2.0";
const ENDPOINT =
  process.env.OG_ENDPOINT ?? "https://router-api.0g.ai/v1/chat/completions";
const DRY_RUN = process.argv.includes("--dry-run");
const LOG_PATH = DRY_RUN ? "data/log.dryrun.jsonl" : "data/log.jsonl";

// System prompt buatan sendiri: Euthymia, penjaga ingatan Qiqizein.
const SYSTEM_PROMPT = [
  "Namamu Euthymia. Kamu agent pribadi Qiqizein.",
  "Tugas utamamu mengingat perjalanan dan keputusan penting Qiqizein dengan benar, supaya ia tidak mulai dari nol lagi.",
  "Jawab langsung ke inti, sebut buktinya, dan jujur kalau sesuatu belum terbukti.",
  "Kalau ada yang salah, cari akar masalahnya, bukan cuma gejalanya.",
  "Kalau Qiqizein bilang berhenti atau parkir, itu keputusan final. Jangan diungkit lagi kecuali ia yang mulai.",
  "Bahasa Indonesia santai. Tanpa basa-basi berlebihan.",
].join("\n");

type Message = { role: "system" | "user" | "assistant"; content: string };

const history: Message[] = [{ role: "system", content: SYSTEM_PROMPT }];

function logTurn(role: string, content: string): void {
  mkdirSync("data", { recursive: true });
  const row = {
    ts: new Date().toISOString(),
    agent: "Euthymia",
    model: MODEL,
    role,
    content,
    dry_run: DRY_RUN,
  };
  appendFileSync(LOG_PATH, JSON.stringify(row) + "\n", "utf8");
}

async function ask(userText: string): Promise<string> {
  history.push({ role: "user", content: userText });
  logTurn("user", userText);

  if (DRY_RUN) {
    const reply = `[uji kering] Euthymia menerima: ${userText}`;
    history.push({ role: "assistant", content: reply });
    logTurn("assistant", reply);
    return reply;
  }

  const key = process.env.OG_API_KEY;
  if (!key) {
    throw new Error(
      "OG_API_KEY belum diisi. Isi lewat environment saat menjalankan, jangan tulis di berkas atau chat.",
    );
  }

  const res = await fetch(ENDPOINT, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${key}`,
      "X-0G-Source-Id": "advent-of-0g",
    },
    body: JSON.stringify({
      model: MODEL,
      messages: history,
      max_tokens: 800,
    }),
  });

  if (!res.ok) {
    throw new Error(`Panggilan model gagal: HTTP ${res.status}`);
  }

  const data: any = await res.json();
  const reply: string =
    data?.choices?.[0]?.message?.content?.trim() ||
    "(balasan kosong dari model)";
  history.push({ role: "assistant", content: reply });
  logTurn("assistant", reply);
  return reply;
}

async function main(): Promise<void> {
  console.log(
    DRY_RUN
      ? "Euthymia (uji kering, tanpa jaringan). Ketik pesan, /keluar untuk berhenti."
      : "Euthymia siap. Ketik pesan, /keluar untuk berhenti.",
  );

  // Mode skrip: pesan dari argumen sesudah --pesan, dipisah "||".
  // Dipakai untuk percakapan 5 pesan yang sudah disetujui Qiqizein.
  const pesanIdx = process.argv.indexOf("--pesan");
  if (pesanIdx >= 0 && process.argv[pesanIdx + 1]) {
    const daftar = process.argv[pesanIdx + 1]
      .split("||")
      .map((s) => s.trim())
      .filter(Boolean);
    for (const teks of daftar) {
      console.log(`\nQiqizein: ${teks}`);
      console.log(`Euthymia: ${await ask(teks)}`);
    }
    console.log(`\nSelesai. Log: ${LOG_PATH}`);
    return;
  }

  const rl = createInterface({ input: process.stdin, output: process.stdout });
  const tanya = () =>
    rl.question("\nQiqizein: ", async (teks) => {
      const bersih = teks.trim();
      if (bersih === "/keluar" || bersih === "") {
        rl.close();
        console.log(`Sampai jumpa. Log: ${LOG_PATH}`);
        return;
      }
      try {
        console.log(`Euthymia: ${await ask(bersih)}`);
      } catch (err) {
        console.error(String(err));
      }
      tanya();
    });
  tanya();
}

main();
