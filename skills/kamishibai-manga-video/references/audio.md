# 音声（ElevenLabs）と確認

## 生成
- ElevenLabs はプロキシ経由の REST を直接叩く（ヘッダ `xi-api-key: dummy`、実キーはプロキシが付与）。
  - TTS: `POST https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128`、`{"text":..., "model_id":"eleven_v4"}`
  - 音楽: `POST /v1/music`（`prompt`, `music_length_ms`, `force_instrumental`）。**同時2本まで**（3本目は429）。
  - 効果音: `POST /v1/sound-generation`
- 声は `creative_list_voices` などで選ぶ（ID を記憶から書かない）。実例の割り当て：
  - 中年男性ナレーション＆セリフ（疲れ・低め）／高齢女性（温かい・方言が自然）／若い女性（感情の振れ幅）／ラジオDJ（明るい男性）
- `scripts/tts_gen.py script.tsv voices.json` で `lines/NNN.mp3` を並列生成。番号を引数に渡すとその行だけ作り直す。

## 読み間違いの確認（必須）
- `scripts/whisper_words.py` で全行を文字起こしし、台本と突き合わせる。faster-whisper は av のバージョン不一致で落ちることがあるので、ffmpeg で 16kHz mono の numpy にしてから渡す（スクリプト内で対応済み）。
- 実際にあった誤読と対処：
  - 「〜わこと」「破壊犯行」のような変な読み → 文を言い換える、漢字をかなにする
  - 同音異義語で意味が変わる語 → 前後を足して文脈を明確に
  - 固有名詞・数字 → 「800万」「12万円」などは読ませたい形で書く
- 直した行だけ再生成 → 再チェック。

## つなぎと尺表
- `scripts/build_narration.py`：各行の前後無音をトリム、行ごとに −18 LUFS、行間 0.7 秒、コマ間 1.2 秒、`—` 行は指定秒の無音。
- 出力：`narration_full.mp3`、`subtitles.srt`、`shakuhyou.tsv`（コマ・開始・秒数）。
- Gemini には尺表と「コマごとに何枚・何秒」を渡す。1コマ8秒超なら2枚（a/b）に分けてもらう。
