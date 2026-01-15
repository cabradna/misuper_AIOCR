# Spanish Language Benchmark Research

**Date:** 2026-01-05
**Status:** Initial research complete; specific extraction benchmarks not found

## Executive Summary

Research confirms all candidate models support Spanish, but **no publicly available Spanish document extraction benchmarks exist**. Translation and math reasoning (MGSM) benchmarks are available. Recommendation: create internal benchmark using sample LOI documents.

---

## Model-by-Model Findings

### Qwen 3

**Spanish Support:** ✅ Confirmed (119 languages including Spanish)

**Key Findings:**
- Pre-trained on 36 trillion tokens covering 119 languages
- Qwen3-MT (translation model) was human-evaluated on Spanish with high acceptance rates
- Top performer on MGSM multilingual math benchmark (overall)
- Described as having "multilingual mastery" with leading translation performance

**Spanish-Specific Scores:** Not found in public benchmarks

**Recommendation for MiSuper:** Strong candidate. Qwen 3 7B recommended for standard tier.

**Sources:**
- [Qwen 3 Official Blog](https://qwenlm.github.io/blog/qwen3/)
- [Qwen3 Technical Report](https://arxiv.org/abs/2505.09388)
- [Qwen-MT Translation Evaluation](https://qwenlm.github.io/blog/qwen-mt/)

---

### Gemma 3

**Spanish Support:** ✅ Confirmed (140+ languages including Spanish)

**Key Findings:**
- Doubled multilingual training data compared to Gemma 2
- Out-of-the-box support for 35+ languages; pre-trained on 140+
- Described as "superb at Italian and Spanish" for translation
- Multimodal capability (can process images/PDFs directly)
- 4B model competitive with Gemma 2 27B

**Spanish-Specific Scores:** Not found in public benchmarks (official evals used English-only prompts)

**Recommendation for MiSuper:** Strong candidate especially for multimodal. Gemma 3 4B is interesting for entry tier with direct PDF understanding.

**Sources:**
- [Gemma 3 Hugging Face Blog](https://huggingface.co/blog/gemma3)
- [Gemma 3 Technical Report](https://arxiv.org/abs/2503.19786)
- [Translation Performance Analysis](https://nuenki.app/blog/is_gemma3_any_good)

---

### Llama 3.1 / 3.2

**Spanish Support:** ✅ Confirmed (explicit support for 8 languages including Spanish)

**Key Findings:**
- Llama 3.1 405B achieves 91.6% on MGSM (multilingual math)
- Explicitly lists Spanish as one of 8 supported languages
- MGSM evaluated across Spanish with native prompts
- Llama 3.1 405B "excels specifically in Spanish translations"

**Spanish-Specific Scores:**
- MGSM overall: ~92 (competitive with GPT-4)
- Spanish-specific breakdown not found

**Recommendation for MiSuper:** Solid choice. Llama 3.1 8B good for standard tier with broad ecosystem support.

**Sources:**
- [Llama 3.1 Model Card](https://github.com/meta-llama/llama-models/blob/main/models/llama3_1/MODEL_CARD.md)
- [Meta Llama 3.1 Research](https://research.aimultiple.com/meta-llama/)

---

### Mistral Small 3

**Spanish Support:** ✅ Confirmed (40+ languages including Spanish)

**Key Findings:**
- 24B parameters; competes with Llama 3.3 70B
- Explicit Spanish support listed
- Strong performance on language understanding tasks
- 3x faster than comparable models
- Mistral 3 family supports 40+ native languages

**Spanish-Specific Scores:** Not found in public benchmarks

**Recommendation for MiSuper:** Best quality for local deployment. Professional tier recommendation.

**Sources:**
- [Mistral Small 3 Announcement](https://mistral.ai/news/mistral-small-3)
- [Mistral Small on Ollama](https://ollama.com/library/mistral-small)
- [Mistral 3 Overview](https://www.datacamp.com/blog/mistral-3)

---

## Comparative Recommendation

Based on research from [SiliconFlow's Guide](https://www.siliconflow.com/articles/en/best-open-source-llm-for-spanish):

| Rank | Model | Why |
|------|-------|-----|
| 1 | **Qwen3-235B-A22B** | State-of-the-art Spanish; native-level fluency across 100+ languages |
| 2 | **Meta-Llama-3.1-8B-Instruct** | Outperforms many models; exceptional efficiency |
| 3 | **Qwen3-14B** | Optimal balance of reasoning and fluency |

**For our hardware tiers:**

| Tier | Recommended Model | Reasoning |
|------|-------------------|-----------|
| Entry | Gemma 3 4B | Multimodal, 140+ languages, superb Spanish |
| Standard | Qwen 3 7B | Best 7B overall, 119 languages |
| Professional | Mistral Small 3 | Best quality, beats 70B models |

---

## Gap: Extraction-Specific Benchmarks

**Problem:** All benchmarks found are for:
- Math reasoning (MGSM)
- Translation
- General knowledge (MMLU)

**Not found:** Spanish document extraction benchmarks.

**Recommendation:** Create internal benchmark:
1. Use sample LOI documents (5-10 docs)
2. Extract with each candidate model
3. Compare field-by-field accuracy vs Gemini 3 Pro baseline
4. Score: precision, recall, F1 per field
5. Document methodology for reproducibility

---

## Next Steps

- [ ] Create internal Spanish extraction benchmark
- [ ] Test Qwen 3 7B, Gemma 3 4B, Mistral Small 3 on sample LOIs
- [ ] Compare accuracy vs Gemini 3 Pro baseline
- [ ] Document acceptable quality threshold
- [ ] Update hardware recommendations based on results
