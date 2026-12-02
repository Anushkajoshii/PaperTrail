# ADR-021: Speech to text with Whisper on Groq, because the AWS Free plan blocks Transcribe

- **Status:** Accepted
- **Date:** 2026-12-02

## Context

Audio and video uploads were meant to use Amazon Transcribe (hi-IN and en-IN). A live test
showed two problems. The worker never created a transcriber, so audio uploads failed with
"transcription needs AWS". After fixing that, Amazon Transcribe itself returned
AccessDenied, because of an explicit deny in the service control policy of the AWS Free plan
account. That is the same kind of block that stops Bedrock's Anthropic models (ADR-016).

## Decision

- Use **Whisper (`whisper-large-v3`) on Groq's free tier**, with the same Groq key the AI
  already uses. The worker reads the upload from S3 and sends it to Groq's transcription API.
- `get_transcriber` picks Groq Whisper when a Groq key is set, and Amazon Transcribe when only a
  media bucket is set, so an account that allows Transcribe can still use it.
- Uploads stay limited to 4 MB (Lambda's request limit).

## Consequences

- ✅ Audio and video work on the live site at $0.
- ➖ Whisper often writes Hinglish in Devanagari and can mishear words, so quote grounding may
  drop a real claim. Subtitles or pasted text avoid this.
- ➖ The audio is sent to Groq, as the text already is.
