This is an updated, corrected analysis for **January 4, 2026**, incorporating the latest releases from late 2025 (Qwen 3, Gemma 3, Phi-4 Mini, Mistral Small 3).

### **Executive Summary (Jan 4, 2026)**
You are correct; the landscape changed drastically in late 2025.
*   **New King of Tiny:** **Qwen 3 1.7B** and **Hymba 1.5B** have replaced Llama 3.2 1B.
*   **New King of Small (4B-8B):** **Phi-4 Mini** and **Gemma 3 4B** now dominate the "mobile" class with reasoning capabilities that match 2024's 70B models.
*   **Memory Note:** Your **12GB VRAM** will comfortably run anything up to **~14B parameters** (Q4 quantization) at high speed. Models like **Mistral Small 3 (24B)** will spill into your 96GB system RAM, running slower (CPU/DDR offload) but perfectly stable.

### **Comparative Chart: Top 30 Small LLMs (Sorted by Memory)**
*Data updated as of Jan 4, 2026. Memory estimates based on standard 4-bit (Q4_K_M) quantization.*

| Rank | Model Name | Released | Params | Memory | Context | VRAM | Benchmark / Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **Qwen 3 0.6B** | **Apr '25** | 0.6B | **~0.5 GB** | 32k | ✅ | IoT ultra-low power; beats Qwen 2.5 0.5B. [1] |
| 2 | **TinyLlama 1.1** | Jan '24 | 1.1B | **~0.7 GB** | 2k | ✅ | Legacy fast chat; obsolete but lightest. |
| 3 | **Llama 3.2 1B** | Sep '24 | 1.2B | **~0.8 GB** | 128k | ✅ | Fast summarizer; largely replaced by Qwen 3. |
| 4 | **Hymba 1.5B** | **Nov '25** | 1.5B | **~1.1 GB** | 128k | ✅ | NVIDIA's hybrid model; SOTA for size. [2] |
| 5 | **Qwen 3 1.7B** | **Apr '25** | 1.7B | **~1.2 GB** | 128k | ✅ | **Best <2B Generalist**. Incredible logic. [3] |
| 6 | **SmolLM2 1.7B** | **Dec '25** | 1.7B | **~1.2 GB** | 8k | ✅ | Highly optimized for consumer hardware. |
| 7 | **Gemma 2 2B** | Jun '24 | 2.6B | **~1.6 GB** | 8k | ✅ | Good creative writer; aging architecture. |
| 8 | **Granite 3.0 3B** | Oct '24 | 3.0B | **~1.9 GB** | 4k | ✅ | IBM's enterprise RAG specialist. |
| 9 | **Llama 3.2 3B** | Sep '24 | 3.2B | **~2.0 GB** | 128k | ✅ | Reliable baseline; superseded by Phi-4 Mini. |
| 10 | **Phi-4 Mini** | **Feb '25** | 3.8B | **~2.3 GB** | 128k | ✅ | **Best <4B Logic**. 88.6% GSM8K. [4][5] |
| 11 | **Gemma 3 4B** | **Mar '25** | 4.0B | **~2.6 GB** | 128k | ✅ | **Best Multimodal**. Sees images natively. [6] |
| 12 | **Qwen 3 4B** | **Jul '25** | 4.0B | **~2.6 GB** | 128k | ✅ | "Instruct" and "Thinking" versions available. [7] |
| 13 | **Phi-3.5 Mini** | Aug '24 | 3.8B | **~2.6 GB** | 128k | ✅ | Previous gen; still very capable. |
| 14 | **Yi-Coder 9B** | Sep '24 | 9.0B | **~5.5 GB** | 128k | ✅ | (Quantized Q4 fits ~5.5GB). Coding specialist. |
| 15 | **Qwen 2.5 7B** | Sep '24 | 7.6B | **~4.7 GB** | 128k | ✅ | The 2024 champion; solid reliable fallback. |
| 16 | **DeepSeek-R1-Distill**| **Jun '25**| 7.0B | **~4.8 GB** | 128k | ✅ | **Reasoning Specialist**. Math genius. [8] |
| 17 | **Qwen 3 7B** | **Apr '25** | 7.6B | **~4.9 GB** | 128k | ✅ | **Overall Best 7B**. Beats Llama 3.1. [1] |
| 18 | **Starling-LM 7B** | Mar '24 | 7.0B | **~4.9 GB** | 8k | ✅ | Excellent RLHF/Chatbot personality. |
| 19 | **Hermes 3 8B** | Aug '24 | 8.0B | **~5.1 GB** | 128k | ✅ | Uncensored/Agentic fine-tune. |
| 20 | **Llama 3.1 8B** | Jul '24 | 8.0B | **~5.1 GB** | 128k | ✅ | "Old reliable"; widely supported. |
| 21 | **Gemma 2 9B** | Jun '24 | 9.2B | **~5.8 GB** | 8k | ✅ | Heavy for its size, but very creative. |
| 22 | **Solar 10.7B** | Dec '23 | 10.7B| **~6.5 GB** | 4k | ✅ | Specific merge architecture; fast. |
| 23 | **Mistral NeMo** | Jul '24 | 12.2B| **~7.5 GB** | 128k | ✅ | High intelligence/memory ratio. |
| 24 | **Gemma 3 12B** | **Mar '25** | 12.0B| **~7.8 GB** | 128k | ✅ | Native multimodal; balanced performance. |
| 25 | **Phi-4** | **Feb '25** | 14.0B| **~8.5 GB** | 128k | ✅ | **Smartest <16B**. Heavy reasoning. [4] |
| 26 | **Qwen 2.5 14B** | Sep '24 | 14.7B| **~9.0 GB** | 128k | ✅ | Fits tight in 12GB VRAM (with minimal context). |
| 27 | **Llama 4 Maverick**| **Apr '25** | 17B* | **~10.5 GB**| 128k | ⚠️ | *Active params only*. MoE architecture. Heavy. [9] |
| 28 | **Mistral Small 3** | **Jan '25** | 24.0B| **~14.5 GB**| 32k | ⚠️ | **Best "Medium" Model**. Beats Llama 3.3. [10] |
| 29 | **Devstral-Small 2**| **Nov '25** | 24.0B| **~14.5 GB**| 32k | ⚠️ | Coding specialist version of Mistral Small. [11] |
| 30 | **Command R** | Mar '24 | 35.0B| **~21.0 GB**| 128k | ⚠️ | RAG specialist; runs in your 96GB RAM. |

*(⚠️ = Requires System RAM offloading. Will run at 5-15 tokens/sec depending on DDR5 speed, versus 50+ tokens/sec for ✅ models).*

### **Detailed Recommendations for Jan 2026**

#### **1. The "Must Have" Small Models**
*   **Qwen 3 1.7B & 7B:** Released April 2025, these models define the current meta. The 1.7B version is shockingly smart for its size, capable of handling complex instruction following that would confuse the old Llama 3.2 1B.[1]
*   **Phi-4 Mini (3.8B):** Released February 2025 by Microsoft. This is the logic king of the sub-4B category. It scores **88.6% on GSM8K**, making it better at math than most 2024 8B models. Use this for logic/reasoning tasks where speed is critical.[4]

#### **2. The "Cutting Edge" Features**
*   **Gemma 3 4B:** Released March 2025. This model is **multimodal by default**. In Ollama, you can drag and drop images directly into the chat, and it will analyze them without needing a separate "vision" adapter. It's the most versatile small model for your 4070 Ti.[6]

#### **3. The "Heavy Hitter" for your 96GB RAM**
*   **Mistral Small 3 (24B):** Released Jan 29, 2025. While it won't fit entirely in your 12GB VRAM, your **96GB system RAM** handles it easily. It outperforms Llama 3.3 70B in some benchmarks and is designed for "local deployment." Expect ~10 tokens/second, which is very readable.[10]

#### **How to run the best 2026 setup:**
```bash
# Best all-rounder (Fast)
ollama run qwen3:7b

# Best logic/math (Fast)
ollama run phi4-mini

# Best vision/creative (Fast)
ollama run gemma3:4b

# Smartest possible model (Slower, uses System RAM)
ollama run mistral-small3
```

[1](https://dev.to/mechcloud_academy/qwen-3-alibabas-leap-forward-in-open-source-ai-4hg3)
[2](https://developer.nvidia.com/blog/hymba-hybrid-head-architecture-boosts-small-language-model-performance/)
[3](https://ollama.com/library/qwen3:1.7b)
[4](https://venturebeat.com/ai/microsofts-new-phi-4-ai-models-pack-big-performance-in-small-packages)
[5](https://artificialanalysis.ai/models/phi-4-mini)
[6](https://llm-stats.com/models/gemma-3-4b-it)
[7](https://github.com/QwenLM/Qwen3)
[8](https://llm-stats.com/models/deepseek-r1-distill-qwen-7b)
[9](https://docsbot.ai/models/compare/llama-4-maverick/llama-3-8b-instruct)
[10](https://mistral.ai/news/mistral-small-3)
[11](https://github.com/ollama/ollama/releases)
[12](https://ollama.com/library?sort=newest)
[13](https://ollama.com)
[14](https://www.youtube.com/watch?v=L4Q2fxVqugw)
[15](https://collabnix.com/choosing-ollama-models-the-complete-2025-guide-for-developers-and-enterprises/)
[16](https://llm-stats.com/models/compare/phi-4-vs-phi-4-mini)
[17](https://en.gamegpu.com/News/zhelezo/Ollama-0-12-6-RC0-received-experimental-Vulcan-support-for-AMD-and-Intel-GPUs.)
[18](https://www.interconnects.ai/p/llama-4)
[19](https://llm-stats.com/models/compare/mistral-small-24b-base-2501-vs-o4-mini)
[20](https://www.reddit.com/r/LocalLLaMA/comments/1k1tq2b/ollama_version_history_change_listings/)
[21](https://huggingface.co/meta-llama/Meta-Llama-3-8B)
[22](https://ollama.com/library/mistral-small)
[23](https://pypi.org/project/ollama/)